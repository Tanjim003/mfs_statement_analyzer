from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class Transaction(BaseModel):
    """Internal model: everything the parser extracts.

    Never returned by the API (like a JPA entity). It lives only for the
    duration of one request. See TransactionResponse for what leaves the server.
    """

    date: str
    time: str
    transaction_type: str
    details: str
    transaction_id: str

    amount_out: Decimal
    amount_in: Decimal
    charge: Decimal
    balance: Decimal | None  # None = not found on the statement (never a fake 0)
    category: str = "Uncategorized"


# "unchecked" = there was no earlier balance to compare with (e.g. the first row).
BalanceCheck = Literal["ok", "mismatch", "unchecked"]


class TransactionResponse(BaseModel):
    """Public, minimized view of one transaction (like a response DTO)."""

    date: str = Field(description="Date as printed on the statement, e.g. 05-May-24")
    time: str = Field(description="Time as printed on the statement")
    transaction_type: str = Field(description="e.g. Send Money, Make Payment, Cash Out")
    description: str = Field(
        description="Merchant/agent text with phone numbers, emails, IDs and "
        "long numbers removed. Empty for person-to-person transfers."
    )
    category: str
    amount: Decimal = Field(description="Signed: positive = money in, negative = money out")
    fee: Decimal = Field(description="Charge/fee for this transaction (0 if none)")
    balance: Decimal | None = Field(
        description="Account balance after this transaction; null if the statement row had none"
    )
    balance_check: BalanceCheck = Field(
        default="unchecked",
        description="Whether this row adds up with the statement's running balance; "
        "mismatch = it may have been misread",
    )


# ---------- Insights (aggregates only: no identifiers) ----------

class CategoryTotal(BaseModel):
    category: str
    amount: Decimal
    share: float = Field(description="Percent of total money out, 0-100")
    count: int


class MerchantTotal(BaseModel):
    name: str = Field(description="Sanitized merchant name (payments only; transfers and cash-outs excluded)")
    amount: Decimal
    count: int


class Expense(BaseModel):
    date: str
    title: str
    category: str
    amount: Decimal = Field(description="Positive amount spent")


class DailyTotal(BaseModel):
    date: date
    money_in: Decimal
    money_out: Decimal


class MonthlyTotal(BaseModel):
    month: str = Field(description="YYYY-MM")
    money_in: Decimal
    money_out: Decimal


class WeekdayTotal(BaseModel):
    weekday: str = Field(description="Mon..Sun")
    money_out: Decimal


class StatementSummary(BaseModel):
    period_start: date | None
    period_end: date | None
    days: int
    total_in: Decimal
    total_out: Decimal = Field(description="Money spent plus fees")
    total_fees: Decimal
    net: Decimal
    closing_balance: Decimal | None = Field(description="Balance after the latest transaction")
    average_daily_spend: Decimal
    biggest_spending_day: DailyTotal | None
    spending_by_category: list[CategoryTotal]
    top_merchants: list[MerchantTotal]
    top_expenses: list[Expense]
    daily: list[DailyTotal] = Field(description="Every day in the period, including zero days")
    monthly: list[MonthlyTotal]
    by_weekday: list[WeekdayTotal]


class AnalyzeResponse(BaseModel):
    transactions: list[TransactionResponse]
    summary: StatementSummary
