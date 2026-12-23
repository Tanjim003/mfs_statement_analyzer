from decimal import Decimal

import pytest

from app.models.transaction import Transaction
from app.services.categorizations_service import (
    GENERAL_WORDS,
    KNOWN_BUSINESSES,
    _normalize,
    categorize_transaction,
)


def category(details: str, transaction_type: str = "Payment") -> str:
    return categorize_transaction(Transaction(
        date="05-May-24", time="10:00 AM", transaction_type=transaction_type, details=details,
        transaction_id="", amount_out=Decimal("1"), amount_in=Decimal("0"),
        charge=Decimal("0"), balance=None,
    ))


@pytest.mark.parametrize("details", ["Business Center", "Smart Telecom", "Workshop Tools", "Uberoi Traders"])
def test_keywords_inside_other_words_do_not_match(details: str) -> None:
    assert category(details) == "Other"


@pytest.mark.parametrize("details, expected", [
    ("DESCO Prepaid", "Bills"),
    ("DHAKA WASA", "Bills"),
    ("Shwapno-Banani", "Groceries"),
    ("Daraz Bangladesh", "Shopping"),
    ("Domino's Pizza", "Food"),
    ("Domino’s", "Food"),
    ("Pathao", "Transport"),
    ("Pathao Food", "Food"),
    ("Lazz Pharma / 01800000000", "Healthcare"),
    ("Netflix", "Entertainment"),
])
def test_known_businesses(details: str, expected: str) -> None:
    assert category(details) == expected


@pytest.mark.parametrize("details, expected", [
    ("Demo Hospital Cafe", "Food"),
    ("Demo Restaurant Supply Store", "Shopping"),
    ("Demo General Store", "Groceries"),
    ("Demo University", "Education"),
])
def test_general_words_last_one_wins(details: str, expected: str) -> None:
    assert category(details) == expected


@pytest.mark.parametrize("transaction_type, details, expected", [
    ("Cash Out", "Demo Pharmacy", "Cash Withdrawal"),
    ("Cash In", "Demo Store", "Income"),
    ("Add Money", "Demo Bank", "Income"),
    ("Received Money", "Demo Cafe", "Transfer"),
    ("send money", "Demo Cafe", "Transfer"),
    ("Pay Bill", "Something Unknown", "Bills"),
    ("Pay Bill", "Demo University", "Education"),
    ("Something New", "", "Other"),
])
def test_transaction_type_rules(transaction_type: str, details: str, expected: str) -> None:
    assert category(details, transaction_type) == expected


def test_every_keyword_is_reachable_and_listed_once() -> None:
    # A keyword with a capital letter or a hyphen could never match.
    for group in (KNOWN_BUSINESSES, GENERAL_WORDS):
        words = [word for names in group.values() for word in names]
        assert [w for w in words if _normalize(w) != w] == []
        assert len(words) == len(set(words))
    for expected, names in KNOWN_BUSINESSES.items():
        for name in names:
            assert category(name) == expected, name
