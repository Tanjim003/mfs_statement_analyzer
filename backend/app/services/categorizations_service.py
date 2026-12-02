from app.models.transaction import Transaction


CATEGORY_KEYWORDS = {
    "Food": [
        "restaurant",
        "cafe",
        "pizza",
        "burger",
        "food",
        "kitchen",
    ],

    "Groceries": [
        "grocery",
        "mart",
        "bazar",
        "supermarket",
    ],

    "Transport": [
        "uber",
        "pathao",
        "bus",
        "transport",
        "cng",
    ],

    "Healthcare": [
        "pharmacy",
        "hospital",
        "clinic",
        "medicine",
    ],

    "Shopping": [
        "store",
        "fashion",
        "clothing",
        "electronics",
    ],
}


def categorize_transaction(
    transaction: Transaction
) -> str:

    transaction_type = transaction.transaction_type
    details = transaction.details.lower()

    # Strong transaction-type rules

    if transaction_type == "Cash In":
        return "Income"

    if transaction_type == "Cash Out":
        return "Cash Withdrawal"

    if transaction_type == "Mobile Recharge":
        return "Mobile"

    if transaction_type == "Send Money":
        return "Transfer"

    if transaction_type == "Cashback":
        return "Cashback"

    # Keyword rules

    for category, keywords in CATEGORY_KEYWORDS.items():

        for keyword in keywords:

            if keyword in details:
                return category

    return "Other"