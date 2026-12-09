"""Turn the public transaction list into spending insights.

Works on TransactionResponse (already sanitized, signed amounts), so nothing
here can leak a phone number or TRX ID. Pure functions, no I/O: easy to test.
"""

from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal

from app.models.transaction import (
    CategoryTotal,
    DailyTotal,
    Expense,
    MerchantTotal,
    MonthlyTotal,
    StatementSummary,
    TransactionResponse,
    WeekdayTotal,
)

CENT = Decimal("0.01")
ZERO = Decimal("0")
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
FEES_CATEGORY = "Fees"
# Money moved, not spent at a place: excluded from "where you spend most".
NOT_A_PLACE = {"Transfer", "Cash Withdrawal", "Income", "Cashback"}
TOP_N = 5


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT)


def parse_date(value: str) -> date | None:
    for pattern in ("%d-%b-%y", "%d-%b-%Y"):
        try:
            return datetime.strptime(value, pattern).date()
        except ValueError:
            continue
    return None


def chronological(transactions: list[TransactionResponse]) -> list[TransactionResponse]:
    """Statements may list newest first. Detect that and flip to oldest first."""
    dates = [d for d in (parse_date(t.date) for t in transactions) if d]
    if len(dates) >= 2 and dates[0] > dates[-1]:
        return list(reversed(transactions))
    return list(transactions)


def title_of(transaction: TransactionResponse) -> str:
    return transaction.description or transaction.transaction_type


def build_summary(transactions: list[TransactionResponse]) -> StatementSummary:
    ordered = chronological(transactions)

    total_in = sum((t.amount for t in ordered if t.amount > 0), ZERO)
    spent = sum((-t.amount for t in ordered if t.amount < 0), ZERO)
    total_fees = sum((t.fee for t in ordered), ZERO)
    total_out = spent + total_fees

    # --- where the money went ---
    by_category: dict[str, list] = defaultdict(lambda: [ZERO, 0])
    by_merchant: dict[str, list] = defaultdict(lambda: [ZERO, 0])
    for t in ordered:
        if t.amount < 0:
            by_category[t.category][0] += -t.amount
            by_category[t.category][1] += 1
            if t.description and t.category not in NOT_A_PLACE:
                by_merchant[t.description][0] += -t.amount
                by_merchant[t.description][1] += 1
    if total_fees > 0:
        by_category[FEES_CATEGORY] = [total_fees, sum(1 for t in ordered if t.fee > 0)]

    spending_by_category = sorted(
        (
            CategoryTotal(
                category=name,
                amount=money(amount),
                share=round(float(amount / total_out * 100), 1) if total_out else 0.0,
                count=count,
            )
            for name, (amount, count) in by_category.items()
        ),
        key=lambda c: c.amount,
        reverse=True,
    )
    top_merchants = sorted(
        (MerchantTotal(name=name, amount=money(a), count=c) for name, (a, c) in by_merchant.items()),
        key=lambda m: m.amount,
        reverse=True,
    )[:TOP_N]
    top_expenses = [
        Expense(date=t.date, title=title_of(t), category=t.category, amount=money(-t.amount))
        for t in sorted((t for t in ordered if t.amount < 0), key=lambda t: t.amount)[:TOP_N]
    ]

    # --- trends over time ---
    daily_in: dict[date, Decimal] = defaultdict(lambda: ZERO)
    daily_out: dict[date, Decimal] = defaultdict(lambda: ZERO)
    for t in ordered:
        day = parse_date(t.date)
        if day is None:
            continue
        if t.amount > 0:
            daily_in[day] += t.amount
        else:
            daily_out[day] += -t.amount
        daily_out[day] += t.fee

    known_days = sorted(set(daily_in) | set(daily_out))
    period_start = known_days[0] if known_days else None
    period_end = known_days[-1] if known_days else None
    days = (period_end - period_start).days + 1 if known_days else 0

    daily = [
        DailyTotal(date=day, money_in=money(daily_in[day]), money_out=money(daily_out[day]))
        for day in (period_start + timedelta(n) for n in range(days))
    ] if known_days else []

    monthly_totals: dict[str, list[Decimal]] = defaultdict(lambda: [ZERO, ZERO])
    weekday_out = [ZERO] * 7
    for entry in daily:
        key = entry.date.strftime("%Y-%m")
        monthly_totals[key][0] += entry.money_in
        monthly_totals[key][1] += entry.money_out
        weekday_out[entry.date.weekday()] += entry.money_out

    spending_days = [d for d in daily if d.money_out > 0]
    biggest = max(spending_days, key=lambda d: d.money_out) if spending_days else None
    closing_balance = next((t.balance for t in reversed(ordered) if t.balance is not None), None)

    return StatementSummary(
        period_start=period_start,
        period_end=period_end,
        days=days,
        total_in=money(total_in),
        total_out=money(total_out),
        total_fees=money(total_fees),
        net=money(total_in - total_out),
        closing_balance=money(closing_balance) if closing_balance is not None else None,
        average_daily_spend=money(total_out / days) if days else money(ZERO),
        biggest_spending_day=biggest,
        spending_by_category=spending_by_category,
        top_merchants=top_merchants,
        top_expenses=top_expenses,
        daily=daily,
        monthly=[MonthlyTotal(month=k, money_in=money(v[0]), money_out=money(v[1])) for k, v in sorted(monthly_totals.items())],
        by_weekday=[WeekdayTotal(weekday=WEEKDAYS[i], money_out=money(v)) for i, v in enumerate(weekday_out)],
    )
