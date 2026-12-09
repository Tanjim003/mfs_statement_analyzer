"""Production behaviour: serving the built frontend, API docs switch,
no-store caching and parsing off the event loop. All PDFs are synthetic."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.api.statements as statements
from app.config import _env_flag
from app.main import create_app
from pdf_factory import SYNTHETIC_STATEMENT_LINES, make_pdf

URL = "/api/v1/statements/analyze"


def _upload(client: TestClient, data: bytes):
    return client.post(URL, files={"file": ("statement.pdf", data, "application/pdf")})


@pytest.fixture
def static_dir(tmp_path: Path) -> Path:
    (tmp_path / "index.html").write_text("<!doctype html><title>SA test</title>")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("console.log('ok')")
    return tmp_path


@pytest.fixture
def prod_client(static_dir: Path) -> TestClient:
    return TestClient(create_app(docs_enabled=False, static_dir=str(static_dir)))


# --- Serving the frontend (same origin) ---------------------------------------

def test_root_serves_index_html(prod_client: TestClient) -> None:
    response = prod_client.get("/")
    assert response.status_code == 200
    assert "SA test" in response.text
    assert response.headers["content-type"].startswith("text/html")


def test_assets_are_served(prod_client: TestClient) -> None:
    response = prod_client.get("/assets/app.js")
    assert response.status_code == 200
    assert "console.log" in response.text


def test_api_routes_win_over_static_mount(prod_client: TestClient) -> None:
    assert prod_client.get("/health").json() == {"status": "up"}
    response = _upload(prod_client, b"not a pdf")
    assert response.status_code == 400
    assert response.headers["content-type"] == "application/json"


def test_unknown_path_is_404(prod_client: TestClient) -> None:
    assert prod_client.get("/no-such-page").status_code == 404


def test_static_dir_without_index_fails_at_startup(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError):
        create_app(docs_enabled=False, static_dir=str(tmp_path))


def test_no_static_mount_by_default(client: TestClient) -> None:
    # Local development: Vite serves the UI, the API serves nothing at "/".
    assert client.get("/").status_code == 404


# --- API docs switch -----------------------------------------------------------

@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_docs_disabled_in_production(prod_client: TestClient, path: str) -> None:
    assert prod_client.get(path).status_code == 404


def test_docs_enabled_for_local_development(client: TestClient) -> None:
    assert client.get("/docs").status_code == 200


@pytest.mark.parametrize(
    ("value", "expected"),
    [(None, True), ("", True), ("true", True), ("TRUE", True), ("1", True),
     ("false", False), ("0", False), (" no ", False)],
)
def test_env_flag_parsing(monkeypatch: pytest.MonkeyPatch, value, expected) -> None:
    if value is None:
        monkeypatch.delenv("SA_TEST_FLAG", raising=False)
    else:
        monkeypatch.setenv("SA_TEST_FLAG", value)
    assert _env_flag("SA_TEST_FLAG", default=True) is expected


def test_env_flag_rejects_typos(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SA_TEST_FLAG", "flase")
    with pytest.raises(ValueError):
        _env_flag("SA_TEST_FLAG", default=True)


# --- Response caching and event loop -----------------------------------------

def test_analysis_response_is_not_cacheable(client: TestClient) -> None:
    response = _upload(client, make_pdf(SYNTHETIC_STATEMENT_LINES))
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"


def test_parsing_runs_in_worker_thread(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []
    original = statements.run_in_threadpool

    async def spy(func, *args):
        calls.append(func.__name__)
        return await original(func, *args)

    monkeypatch.setattr(statements, "run_in_threadpool", spy)
    response = _upload(client, make_pdf(SYNTHETIC_STATEMENT_LINES))

    assert response.status_code == 200
    assert calls == ["_analyze_pdf"]
