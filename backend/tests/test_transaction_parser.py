from decimal import Decimal

from app.parser.transaction_parser import map_amounts


def test_negative_printed_fee_is_stored_as_positive() -> None:
    # Seen in the demo statement: the Charge/Fee column is printed as "-9.99".
    out, inflow, charge, balance = map_amounts(
        "Cash Out", [Decimal("500.00"), Decimal("-9.25"), Decimal("1490.75")]
    )
    assert (out, inflow, charge, balance) == (
        Decimal("500.00"), Decimal("0"), Decimal("9.25"), Decimal("1490.75"))


def test_negative_printed_debit_is_stored_as_positive() -> None:
    out, _, _, balance = map_amounts("Send Money", [Decimal("-200.00"), Decimal("800.00")])
    assert (out, balance) == (Decimal("200.00"), Decimal("800.00"))


def test_single_amount_leaves_balance_unknown() -> None:
    *_, balance = map_amounts("Send Money", [Decimal("200.00")])
    assert balance is None
