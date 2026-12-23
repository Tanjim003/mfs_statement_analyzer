from decimal import Decimal

from fastapi.testclient import TestClient

from app.models.transaction import TransactionResponse
from app.services.balance_check import check_balances
from tests.pdf_factory import TABLE_ROWS, make_table_pdf


def txn(amount: str, balance: str | None, fee: str = "0") -> TransactionResponse:
    # Same day for every row: the order can't be worked out from dates.
    return TransactionResponse(
        date="05-May-24", time="10:00 AM", transaction_type="Payment", description="",
        category="Other", amount=Decimal(amount), fee=Decimal(fee),
        balance=Decimal(balance) if balance is not None else None,
    )


GOOD = [
    txn("1000.00", "1000.00"),
    txn("-200.00", "800.00"),
    txn("-100.00", "695.00", fee="5.00"),
    txn("50.00", "745.00"),
    txn("-45.00", "700.00"),
]


def replaced(index: int, row: TransactionResponse) -> list[TransactionResponse]:
    return [*GOOD[:index], row, *GOOD[index + 1:]]


def test_correct_rows_add_up_including_fees() -> None:
    assert check_balances(GOOD) == ["unchecked", "ok", "ok", "ok", "ok"]


def test_newest_first_is_detected_without_dates() -> None:
    assert check_balances(GOOD[::-1]) == ["ok", "ok", "ok", "ok", "unchecked"]


def test_misread_amount_flags_only_that_row() -> None:
    rows = replaced(2, txn("-10.00", "695.00", fee="5.00"))
    assert check_balances(rows) == ["unchecked", "ok", "mismatch", "ok", "ok"]
    assert check_balances(rows[::-1]) == ["ok", "ok", "mismatch", "ok", "unchecked"]


def test_misread_balance_does_not_blame_the_next_row() -> None:
    rows = replaced(2, txn("-100.00", "69.50", fee="5.00"))
    assert check_balances(rows) == ["unchecked", "ok", "mismatch", "ok", "ok"]


def test_missing_row_is_noticed() -> None:
    assert check_balances([*GOOD[:2], *GOOD[3:]]) == ["unchecked", "ok", "mismatch", "ok"]


def test_row_without_balance_is_covered_by_the_next_one() -> None:
    assert check_balances(replaced(2, txn("-100.00", None, fee="5.00")))[2:4] == ["ok", "ok"]
    # Either of the two rows could be the wrong one, so both are flagged.
    assert check_balances(replaced(2, txn("-10.00", None, fee="5.00")))[2:4] == ["mismatch", "mismatch"]


def test_nothing_to_compare_is_unchecked_not_ok() -> None:
    assert check_balances([]) == []
    assert check_balances(GOOD[:1]) == ["unchecked"]
    assert check_balances([txn("-1.00", None), txn("-2.00", None)]) == ["unchecked", "unchecked"]


def analyze(client: TestClient, rows: list[dict]) -> list[str]:
    response = client.post(
        "/api/v1/statements/analyze",
        files={"file": ("statement.pdf", make_table_pdf(rows), "application/pdf")},
    )
    assert response.status_code == 200
    return [t["balance_check"] for t in response.json()["transactions"]]


def test_api_reports_the_check(client: TestClient) -> None:
    assert analyze(client, TABLE_ROWS) == ["unchecked"] + ["ok"] * (len(TABLE_ROWS) - 1)
    wrong = [dict(row) for row in TABLE_ROWS]
    wrong[2]["out"] = "25.00"  # printed balance says 250.00
    assert analyze(client, wrong)[2] == "mismatch"
