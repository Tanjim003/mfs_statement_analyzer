from datetime import date
from decimal import Decimal

from app.models.transaction import TransactionResponse
from app.services.insights import build_summary, chronological, parse_date


def txn(day: str, amount: str, category: str = "Other", description: str = "",
        kind: str = "Make Payment", fee: str = "0", balance: str | None = None) -> TransactionResponse:
    return TransactionResponse(
        date=day, time="10:00 am", transaction_type=kind, description=description,
        category=category, amount=Decimal(amount), fee=Decimal(fee),
        balance=Decimal(balance) if balance is not None else None,
    )


SAMPLE = [
    txn("01-May-24", "5000.00", "Income", "Agent", "Cash In", balance="5000.00"),
    txn("01-May-24", "-300.00", "Food", "Pizza Hut", balance="4700.00"),
    txn("03-May-24", "-1200.00", "Groceries", "Shwapno", balance="3500.00"),
    txn("03-May-24", "-200.00", "Food", "Pizza Hut", balance="3300.00"),
    txn("06-May-24", "-1000.00", "Cash Withdrawal", "Agent X", "Cash Out", fee="18.50", balance="2281.50"),
]


def test_totals() -> None:
    s = build_summary(SAMPLE)
    assert s.total_in == Decimal("5000.00")
    assert s.total_fees == Decimal("18.50")
    assert s.total_out == Decimal("2718.50")
    assert s.net == Decimal("2281.50")
    assert s.closing_balance == Decimal("2281.50")


def test_spending_by_category_sorted_with_fees_and_shares() -> None:
    cats = build_summary(SAMPLE).spending_by_category
    assert [c.category for c in cats] == ["Groceries", "Cash Withdrawal", "Food", "Fees"]
    assert cats[2].amount == Decimal("500.00") and cats[2].count == 2
    assert abs(sum(c.share for c in cats) - 100) < 0.2


def test_top_merchants_group_by_name() -> None:
    merchants = build_summary(SAMPLE).top_merchants
    assert (merchants[0].name, merchants[0].amount) == ("Shwapno", Decimal("1200.00"))
    pizza = next(m for m in merchants if m.name == "Pizza Hut")
    assert "Agent X" not in [m.name for m in merchants]  # Cash Out agent
    assert (pizza.amount, pizza.count) == (Decimal("500.00"), 2)


def test_top_expenses_largest_first() -> None:
    assert [e.amount for e in build_summary(SAMPLE).top_expenses] == [
        Decimal("1200.00"), Decimal("1000.00"), Decimal("300.00"), Decimal("200.00")]


def test_daily_trend_fills_gaps_and_finds_biggest_day() -> None:
    s = build_summary(SAMPLE)
    assert (s.period_start, s.period_end, s.days) == (date(2024, 5, 1), date(2024, 5, 6), 6)
    assert len(s.daily) == 6
    assert s.daily[1].money_out == Decimal("0.00")  # 2 May: no activity, still present
    assert s.biggest_spending_day.date == date(2024, 5, 3)
    assert s.biggest_spending_day.money_out == Decimal("1400.00")
    assert s.average_daily_spend == Decimal("453.08")  # 2718.50 / 6


def test_weekday_and_monthly() -> None:
    s = build_summary(SAMPLE)
    friday = next(w for w in s.by_weekday if w.weekday == "Fri")  # 3 May 2024 was a Friday
    assert friday.money_out == Decimal("1400.00")
    assert [(m.month, m.money_out) for m in s.monthly] == [("2024-05", Decimal("2718.50"))]


def test_newest_first_statement_is_reversed() -> None:
    reversed_sample = list(reversed(SAMPLE))
    assert chronological(reversed_sample)[0].date == "01-May-24"
    assert build_summary(reversed_sample).closing_balance == Decimal("2281.50")


def test_transfers_and_cash_outs_are_not_places() -> None:
    s = build_summary([
        txn("01-May-24", "-500.00", "Transfer", "", "Send Money"),
        txn("01-May-24", "-900.00", "Cash Withdrawal", "Agent Store", "Cash Out"),
        txn("01-May-24", "-50.00", "Food", "Cafe"),
    ])
    assert [m.name for m in s.top_merchants] == ["Cafe"]
    # ...but they still count as money out and in the category breakdown.
    assert s.total_out == Decimal("1450.00")
    assert {c.category for c in s.spending_by_category} == {"Transfer", "Cash Withdrawal", "Food"}


def test_unknown_dates_and_missing_balance_are_tolerated() -> None:
    s = build_summary([txn("someday", "-50.00")])
    assert s.days == 0 and s.daily == [] and s.closing_balance is None
    assert s.total_out == Decimal("50.00") and s.average_daily_spend == Decimal("0.00")


def test_parse_date_formats() -> None:
    assert parse_date("05-May-24") == date(2024, 5, 5)
    assert parse_date("05-May-2024") == date(2024, 5, 5)
    assert parse_date("05/05/2024") is None
