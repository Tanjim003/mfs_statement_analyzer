"""Check the parsed rows against the statement's own running balance.

Every row should satisfy:  previous balance + amount - fee == this balance
(amount is signed: positive = money in). A row that doesn't was probably
misread. Pure functions, no I/O, and nothing here is logged.
"""

from decimal import Decimal

from app.models.transaction import BalanceCheck, TransactionResponse


def check_balances(transactions: list[TransactionResponse]) -> list[BalanceCheck]:
    """One result per transaction, in the same order as the input.

    Statements list either oldest or newest first, and dates can't settle it
    when everything happened on one day. So try both directions and keep the
    one where fewer rows fail.
    """
    as_listed = _check_oldest_first(transactions)
    flipped = _check_oldest_first(transactions[::-1])[::-1]
    return min(as_listed, flipped, key=lambda results: results.count("mismatch"))


def _check_oldest_first(transactions: list[TransactionResponse]) -> list[BalanceCheck]:
    results: list[BalanceCheck] = ["unchecked"] * len(transactions)
    known = [i for i, t in enumerate(transactions) if t.balance is not None]

    # Walk from one printed balance to the next. Rows without a balance are
    # covered by the next row that has one, because their amounts are added up.
    position = 0
    while position + 1 < len(known):
        start, end = known[position], known[position + 1]
        if _adds_up(transactions, start, end):
            _mark(results, start, end, "ok")
        elif position + 2 < len(known) and _adds_up(transactions, start, known[position + 2]):
            # Skipping this balance makes the sums work again: the amounts are
            # right and only this row's balance was misread. Without this
            # case the innocent row after it would be flagged too.
            _mark(results, start, known[position + 2], "ok")
            results[end] = "mismatch"
            position += 1
        else:
            _mark(results, start, end, "mismatch")
        position += 1

    return results


def _adds_up(transactions: list[TransactionResponse], start: int, end: int) -> bool:
    moved = sum((t.amount - t.fee for t in transactions[start + 1 : end + 1]), Decimal("0"))
    return transactions[start].balance + moved == transactions[end].balance


def _mark(results: list[BalanceCheck], start: int, end: int, value: BalanceCheck) -> None:
    for i in range(start + 1, end + 1):
        results[i] = value
