"""The real bKash app PDF stores its text in scrambled order with vertically
centred cells. make_table_pdf reproduces that layout with synthetic data."""

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.parser.pdf_parser import TextLine, read_pdf
from app.parser.table_parser import find_header, parse_table
from app.parser.transaction_parser import parse_transaction, split_transactions
from pdf_factory import TABLE_ROWS, make_pdf, make_table_pdf

URL = "/api/v1/statements/analyze"


def test_old_line_parser_cannot_read_this_layout() -> None:
    # Documents the original bug: every balance was lost.
    # Depending on the stored text order it either crashes or loses balances.
    text = read_pdf(make_table_pdf()).text
    try:
        parsed = [parse_transaction(block) for block in split_transactions(text)]
    except IndexError:
        return
    expected = [Decimal(row["balance"].replace(",", "")) for row in TABLE_ROWS]
    assert [t.balance for t in parsed] != expected


@pytest.mark.parametrize("seed", [1, 7, 42, 99])  # different scrambled text orders
def test_table_parser_reads_every_row_regardless_of_text_order(seed: int) -> None:
    rows = parse_table(read_pdf(make_table_pdf(seed=seed)).pages)

    assert [r.transaction_type for r in rows] == [
        "Cash In", "Send Money", "Make Payment", "Cash Out", "Mobile Recharge", "Payment"]
    assert [r.balance for r in rows] == [Decimal(v) for v in
        ["2500.00", "1995.00", "1745.00", "726.50", "676.50", "376.50"]]
    assert [r.time for r in rows][:2] == ["10:15:02 AM", "01:20:10 PM"]


def test_amounts_come_from_named_columns_and_fees_are_positive() -> None:
    cash_in, send, payment, cash_out, *_ = parse_table(read_pdf(make_table_pdf()).pages)

    assert (cash_in.amount_in, cash_in.amount_out) == (Decimal("2000.00"), Decimal("0"))
    assert (send.amount_out, send.charge) == (Decimal("500.00"), Decimal("5.00"))
    assert cash_out.charge == Decimal("18.50")  # printed as -18.50
    assert payment.transaction_id == "SYNTA0003"  # TRX ID wrapped onto a second line
    assert "TRX" not in payment.details


def test_received_send_money_is_money_in() -> None:
    rows = [{"date": ["05-May-24", "10:00:00 AM"], "details": ["01712345678 / TRX ID: SYNR1"],
             "type": ["Send Money"], "in": "700.00", "balance": "700.00"}]
    (row,) = parse_table(read_pdf(make_table_pdf(rows)).pages)
    assert (row.amount_in, row.amount_out) == (Decimal("700.00"), Decimal("0"))


def test_unknown_type_still_gets_amounts() -> None:
    rows = [{"date": ["05-May-24", "10:00:00 AM"], "details": ["Some Bank"],
             "type": ["Transfer to Bank"], "out": "1,200.00", "balance": "300.00"}]
    (row,) = parse_table(read_pdf(make_table_pdf(rows)).pages)
    assert (row.transaction_type, row.amount_out, row.balance) == (
        "Transfer to Bank", Decimal("1200.00"), Decimal("300.00"))


def test_title_and_footer_are_not_parsed_as_rows() -> None:
    rows = parse_table(read_pdf(make_table_pdf()).pages)
    assert len(rows) == len(TABLE_ROWS)
    assert all("system generated" not in r.details for r in rows)


def test_no_header_means_fallback() -> None:
    from pdf_factory import SYNTHETIC_STATEMENT_LINES
    assert parse_table(read_pdf(make_pdf(SYNTHETIC_STATEMENT_LINES)).pages) is None


def test_split_header_label_is_recognised() -> None:
    # The demo statement prints "Transaction" / "Type" on two lines.
    line = lambda text, x, y: TextLine(text, x - 10, y, x + 10, y + 8)
    header = find_header([
        line("Date & Time", 50, 100), line("Transaction", 300, 100), line("Type", 300, 109),
        line("Out", 360, 100), line("In", 420, 100), line("Balance", 530, 100),
    ])
    assert header is not None
    assert [name for name, _ in header[0]] == ["date", "type", "out", "in", "balance"]


def test_api_end_to_end_with_real_layout_and_password(client: TestClient) -> None:
    pdf = make_table_pdf(password="Syn-Pass-1")
    response = client.post(URL, files={"file": ("s.pdf", pdf, "application/pdf")}, data={"password": "Syn-Pass-1"})

    assert response.status_code == 200
    body = response.json()
    assert all(t["balance"] is not None for t in body["transactions"])
    assert body["transactions"][2]["description"] == "SHWAPNO SUPERMARKET"
    assert body["summary"]["closing_balance"] == "376.50"
    assert body["summary"]["total_fees"] == "23.50"
    for leaked in ["01712345678", "SYNTA000", "TRX"]:
        assert leaked not in response.text
