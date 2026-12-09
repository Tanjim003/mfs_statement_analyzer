"""Concurrent uploads: PDFs are parsed one at a time (PyMuPDF is not
thread-safe), off the event loop, with a bounded queue. Synthetic PDFs only."""

import asyncio
import threading
import time

import httpx
import pytest

import app.api.statements as statements
from app.main import create_app
from pdf_factory import SYNTHETIC_STATEMENT_LINES, make_pdf

URL = "/api/v1/statements/analyze"
PDF = make_pdf(SYNTHETIC_STATEMENT_LINES)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def slow_parser(monkeypatch: pytest.MonkeyPatch) -> dict:
    """Make read_pdf slow and record how many run at the same time, and
    whether they run on a thread that has an event loop."""
    stats = {"active": 0, "peak": 0, "on_event_loop": False}
    lock = threading.Lock()
    real_read_pdf = statements.read_pdf

    def slow_read_pdf(data: bytes, password: str | None = None):
        try:
            asyncio.get_running_loop()
            stats["on_event_loop"] = True
        except RuntimeError:
            pass  # expected: worker threads have no running event loop
        with lock:
            stats["active"] += 1
            stats["peak"] = max(stats["peak"], stats["active"])
        time.sleep(0.4)
        with lock:
            stats["active"] -= 1
        return real_read_pdf(data, password=password)

    monkeypatch.setattr(statements, "read_pdf", slow_read_pdf)
    return stats


async def _upload_many(count: int) -> list[httpx.Response]:
    app = create_app(docs_enabled=False, static_dir=None)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        async def one() -> httpx.Response:
            files = {"file": ("statement.pdf", PDF, "application/pdf")}
            return await client.post(URL, files=files)
        return await asyncio.gather(*(one() for _ in range(count)))


@pytest.mark.anyio
async def test_concurrent_uploads_are_parsed_one_at_a_time(slow_parser: dict) -> None:
    responses = await _upload_many(3)

    assert [r.status_code for r in responses] == [200, 200, 200]
    assert slow_parser["peak"] == 1
    assert slow_parser["on_event_loop"] is False


@pytest.mark.anyio
async def test_full_queue_answers_busy(slow_parser: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    # One parse running + one waiting fills a queue of 1; the rest get 503.
    monkeypatch.setattr(statements, "MAX_QUEUED_PARSES", 1)
    responses = await _upload_many(4)

    statuses = sorted(r.status_code for r in responses)
    assert statuses == [200, 200, 503, 503]
    busy = next(r for r in responses if r.status_code == 503)
    assert busy.json() == {"detail": statements.BUSY_MESSAGE}
    assert busy.headers["retry-after"] == "5"
    assert slow_parser["peak"] == 1


@pytest.mark.anyio
async def test_health_answers_while_a_statement_is_parsing(slow_parser: dict) -> None:
    app = create_app(docs_enabled=False, static_dir=None)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        files = {"file": ("statement.pdf", PDF, "application/pdf")}
        upload = asyncio.create_task(client.post(URL, files=files))
        await asyncio.sleep(0.1)  # the upload is now inside the slow parser

        started = time.perf_counter()
        health = await client.get("/health")
        elapsed = time.perf_counter() - started

        assert health.status_code == 200
        assert elapsed < 0.3  # not stuck behind the 0.4 s parse
        assert (await upload).status_code == 200
