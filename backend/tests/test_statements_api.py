"""API tests for POST /api/v1/statements/analyze. All PDFs are synthetic."""

import logging
import tempfile

import pytest
from fastapi.testclient import TestClient
from starlette.formparsers import MultiPartParser

from app.config import MAX_REQUEST_BYTES, MAX_UPLOAD_BYTES
from pdf_factory import SYNTHETIC_STATEMENT_LINES, make_pdf

URL = "/api/v1/statements/analyze"
PASSWORD = "Syn-Pass-9431"
EXPECTED_FIELDS = {
    "date", "time", "transaction_type", "description",
    "category", "amount", "fee", "balance", "balance_check",
}


def upload(client: TestClient, data: bytes, password: str | None = None):
    form = {"password": password} if password is not None else {}
    return client.post(URL, files={"file": ("statement.pdf", data, "application/pdf")}, data=form)


# --- Happy path and response shape -----------------------------------------

def test_valid_statement_returns_minimized_transactions(client: TestClient) -> None:
    response = upload(client, make_pdf(SYNTHETIC_STATEMENT_LINES))

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"transactions", "summary"}
    assert len(body["transactions"]) == 4
    for transaction in body["transactions"]:
        assert set(transaction) == EXPECTED_FIELDS

    send, payment, cash_out, cash_in = body["transactions"]
    assert send == {
        "date": "05-May-24", "time": "10:15 am", "transaction_type": "Send Money",
        "description": "", "category": "Transfer",
        "amount": "-500.00", "fee": "0", "balance": "1500.00",
        "balance_check": "unchecked",  # first row: nothing before it to compare with
    }
    assert payment["description"] == "Shwapno Supermarket"
    assert payment["category"] == "Groceries"
    assert payment["amount"] == "-250.00"
    assert cash_out["description"] == "Agent Banani Telecom"
    assert (cash_out["amount"], cash_out["fee"], cash_out["balance"]) == ("-1000.00", "18.50", "231.50")
    assert cash_in["amount"] == "2000.00"
    assert cash_in["category"] == "Income"


def test_response_contains_no_identifiers(client: TestClient) -> None:
    text = upload(client, make_pdf(SYNTHETIC_STATEMENT_LINES)).text

    for leaked in ["statement.pdf", "filename", "transaction_id", "SYN000",
                   "TRX", "01712345678", "01812345678", "01998765432",
                   "01611111111", "Rahim"]:
        assert leaked not in text


def test_correct_password_opens_encrypted_statement(client: TestClient) -> None:
    response = upload(client, make_pdf(SYNTHETIC_STATEMENT_LINES, password=PASSWORD), PASSWORD)

    assert response.status_code == 200
    assert len(response.json()["transactions"]) == 4


# --- Oversized uploads -------------------------------------------------------

def test_file_just_over_limit_rejected_by_endpoint(client: TestClient) -> None:
    # Fits inside the request cap (file + multipart overhead) but the file
    # itself is 1 byte too big, so the endpoint's own check must catch it.
    response = upload(client, b"%PDF-" + b"0" * (MAX_UPLOAD_BYTES - 4))

    assert response.status_code == 413
    assert response.json() == {"detail": "The uploaded file is too large. The maximum size is 5 MB."}


def test_file_at_limit_is_not_rejected_for_size(client: TestClient) -> None:
    response = upload(client, b"%PDF-" + b"0" * (MAX_UPLOAD_BYTES - 5))

    assert response.status_code == 400  # reaches PDF validation instead
    assert response.json()["detail"] == "The uploaded file is not a valid PDF."


def test_large_request_rejected_by_content_length(client: TestClient) -> None:
    response = upload(client, b"%PDF-" + b"0" * (MAX_REQUEST_BYTES + 1))

    assert response.status_code == 413
    assert "too large" in response.json()["detail"]


def test_large_chunked_request_rejected_while_streaming(client: TestClient) -> None:
    # A generator body makes httpx use chunked encoding: no Content-Length,
    # so only the byte counting in the middleware can stop it.
    def chunks():
        yield b"--b\r\nContent-Disposition: form-data; name=\"file\"; filename=\"x.pdf\"\r\n\r\n"
        for _ in range(MAX_REQUEST_BYTES // 65536 + 2):
            yield b"0" * 65536

    response = client.post(
        URL, content=chunks(), headers={"Content-Type": "multipart/form-data; boundary=b"}
    )

    assert response.status_code == 413
    assert "too large" in response.json()["detail"]


# --- Invalid / malformed PDFs -----------------------------------------------

@pytest.mark.parametrize(
    ("data", "detail"),
    [
        (b"", "The uploaded file is empty."),
        (b"hello, this is a text file", "The uploaded file is not a valid PDF."),
        (b"\x89PNG\r\n\x1a\n" + b"\x00" * 100, "The uploaded file is not a valid PDF."),
        (b"%PDF-1.7\n this is not really a pdf", "The uploaded file is not a valid PDF."),
    ],
)
def test_invalid_files_rejected(client: TestClient, data: bytes, detail: str) -> None:
    response = upload(client, data)

    assert response.status_code == 400
    assert response.json() == {"detail": detail}


def test_pdf_without_text_rejected(client: TestClient) -> None:
    response = upload(client, make_pdf([]))

    assert response.status_code == 400
    assert "No readable text" in response.json()["detail"]


def test_pdf_that_is_not_a_statement_rejected(client: TestClient) -> None:
    response = upload(client, make_pdf(["Hello", "This is a recipe for biryani"]))

    assert response.status_code == 422
    assert "No transactions were found" in response.json()["detail"]


def test_malformed_statement_returns_safe_422(client: TestClient) -> None:
    # A date line with nothing after it used to raise IndexError -> HTTP 500.
    response = upload(client, make_pdf(["05-May-24"]))

    assert response.status_code == 422
    assert response.json() == {
        "detail": "We couldn't read the transactions in this statement. "
        "The format may not be supported yet."
    }
    assert "Traceback" not in response.text


def test_missing_file_field_rejected(client: TestClient) -> None:
    assert client.post(URL, data={"password": "x"}).status_code == 422


# --- Passwords ---------------------------------------------------------------

def test_missing_password_rejected(client: TestClient) -> None:
    response = upload(client, make_pdf(SYNTHETIC_STATEMENT_LINES, password=PASSWORD))

    assert response.status_code == 400
    assert response.json() == {"detail": "This PDF is password-protected. Please enter its password."}


def test_wrong_password_rejected_without_echoing_it(client: TestClient) -> None:
    wrong = "Wrong-Guess-7781"
    response = upload(client, make_pdf(SYNTHETIC_STATEMENT_LINES, password=PASSWORD), wrong)

    assert response.status_code == 400
    assert response.json() == {"detail": "The PDF password is incorrect."}
    assert wrong not in response.text


# --- Privacy: nothing on disk, nothing in logs -------------------------------

def _record_rollovers(monkeypatch: pytest.MonkeyPatch) -> list[bool]:
    calls: list[bool] = []
    original = tempfile.SpooledTemporaryFile.rollover

    def spy(self):
        calls.append(True)
        return original(self)

    monkeypatch.setattr(tempfile.SpooledTemporaryFile, "rollover", spy)
    return calls


def test_upload_is_never_spooled_to_disk(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    rollovers = _record_rollovers(monkeypatch)

    upload(client, b"%PDF-" + b"0" * (MAX_UPLOAD_BYTES - 5))  # largest allowed file

    assert rollovers == []


def test_disk_spool_check_is_meaningful(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    # Control: with Starlette's 1 MB default, the same upload DOES hit disk.
    # Proves the test above would catch a regression.
    monkeypatch.setattr(MultiPartParser, "spool_max_size", 1024 * 1024)
    rollovers = _record_rollovers(monkeypatch)

    upload(client, b"%PDF-" + b"0" * (2 * 1024 * 1024))

    assert rollovers == [True]


def test_nothing_sensitive_logged_or_printed(
    client: TestClient, caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str]
) -> None:
    caplog.set_level(logging.DEBUG)
    encrypted = make_pdf(SYNTHETIC_STATEMENT_LINES, password=PASSWORD)

    upload(client, encrypted, PASSWORD)
    upload(client, encrypted, "Wrong-Guess-7781")
    upload(client, make_pdf(["05-May-24", "TRX ID: SECRET99"]))

    captured = capsys.readouterr()
    output = caplog.text + captured.out + captured.err
    for secret in [PASSWORD, "Wrong-Guess-7781", "01712345678", "Rahim", "SECRET99", "Shwapno"]:
        assert secret not in output


# --- CORS --------------------------------------------------------------------

def _preflight(client: TestClient, origin: str):
    return client.options(URL, headers={
        "Origin": origin,
        "Access-Control-Request-Method": "POST",
    })


def test_cors_allows_local_frontend(client: TestClient) -> None:
    response = _preflight(client, "http://localhost:5173")

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


@pytest.mark.parametrize("origin", ["https://evil.example", "http://localhost:3000", "null"])
def test_cors_rejects_other_origins(client: TestClient, origin: str) -> None:
    preflight = _preflight(client, origin)
    simple = client.get("/health", headers={"Origin": origin})

    assert preflight.status_code == 400
    assert "access-control-allow-origin" not in preflight.headers
    assert "access-control-allow-origin" not in simple.headers


# --- Contract ----------------------------------------------------------------

def test_openapi_response_schema_is_minimized(client: TestClient) -> None:
    schemas = client.get("/openapi.json").json()["components"]["schemas"]

    assert set(schemas["AnalyzeResponse"]["properties"]) == {"transactions", "summary"}
    assert set(schemas["TransactionResponse"]["properties"]) == EXPECTED_FIELDS


def test_summary_is_included_and_contains_no_identifiers(client: TestClient) -> None:
    body = upload(client, make_pdf(SYNTHETIC_STATEMENT_LINES)).json()
    summary = body["summary"]

    assert summary["total_in"] == "2000.00"
    assert summary["total_out"] == "1768.50"  # 500 + 250 + 1000 + 18.50 fee
    assert summary["closing_balance"] == "2231.50"
    assert summary["period_start"] == "2024-05-05"
    assert summary["period_end"] == "2024-05-08"
    text = str(summary)
    for leaked in ["01712345678", "01998765432", "Rahim", "SYN000", "TRX"]:
        assert leaked not in text


def test_missing_balance_is_null_not_zero(client: TestClient) -> None:
    # A Send Money row with only one amount line: the balance is unknown.
    lines = ["05-May-24", "10:15 am", "Send Money", "To someone", "500.00"]
    transaction = upload(client, make_pdf(lines)).json()["transactions"][0]

    assert transaction["amount"] == "-500.00"
    assert transaction["balance"] is None
