import pytest

from app.services.sanitizer import sanitize_description


@pytest.mark.parametrize(
    ("details", "expected"),
    [
        ("Shwapno Supermarket / 01812345678", "Shwapno Supermarket"),
        ("Agent 01998765432 Banani Telecom", "Agent Banani Telecom"),
        ("Agent +8801998765432 Banani", "Agent Banani"),
        ("Agent 8801998765432 Banani", "Agent Banani"),
        ("Agent 0199-876-54321 Banani", "Agent Banani"),
        ("Agent 017XXXXX678 Banani", "Agent Banani"),
        ("Agent 017*****678 Banani", "Agent Banani"),
        ("Pay to shop (01712345678)", "Pay to shop"),
        ("Daraz contact me@example.com", "Daraz contact"),
        ("Bill A/C 1234567890 DESCO", "Bill A/C DESCO"),
        ("Merchant TRX ID: ABC123 Foodpanda", "Merchant Foodpanda"),
        ("Pizza Hut Gulshan 2", "Pizza Hut Gulshan 2"),  # short numbers kept
        ("Shop 2024", "Shop 2024"),
        ("01712345678", ""),
    ],
)
def test_strips_identifiers(details: str, expected: str) -> None:
    assert sanitize_description("Make Payment", details) == expected


@pytest.mark.parametrize("transaction_type", ["Send Money", "Receive Money", "Received Money"])
def test_person_to_person_description_removed(transaction_type: str) -> None:
    assert sanitize_description(transaction_type, "To 01712345678 Rahim Uddin") == ""
