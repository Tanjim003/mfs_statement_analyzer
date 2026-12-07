import re
from decimal import Decimal

from app.models.transaction import Transaction


DATE_PATTERN = re.compile(
    r"^\d{2}-[A-Za-z]{3}-\d{2}$"
)

AMOUNT_PATTERN = re.compile(
    r"^-?\d{1,3}(?:,\d{3})*(?:\.\d{2})$|^-?\d+(?:\.\d{2})$"
)


IGNORED_LINES = {
    "Date & Time",
    "Transaction",
    "Type",
    "Transaction Details",
    "Out",
    "In",
    "Charge/Fee",
    "Balance"
}


def is_amount(value: str) -> bool:
    return bool(AMOUNT_PATTERN.match(value))


def parse_amount(value: str) -> Decimal:
    return Decimal(value.replace(",", ""))


def clean_transaction_block(
    block: list[str]
) -> list[str]:

    cleaned = []

    for line in block:

        if line in IGNORED_LINES:
            continue

        if line.startswith("EasyCash Statement"):
            break

        if line.startswith("This is a synthetically generated"):
            break

        cleaned.append(line)

    return cleaned


def extract_transaction_id(
    details_lines: list[str]
) -> tuple[str, list[str]]:

    combined = " ".join(details_lines)

    match = re.search(
        r"TRX\s*ID:\s*([A-Za-z0-9]+)",
        combined
    )

    if not match:
        return "", details_lines

    transaction_id = match.group(1)

    cleaned_lines = []

    for line in details_lines:

        cleaned_line = re.sub(
            r"\bTRX\s*ID:\s*",
            "",
            line,
            flags=re.IGNORECASE
        )

        cleaned_line = re.sub(
            re.escape(transaction_id),
            "",
            cleaned_line
        )

        cleaned_line = cleaned_line.strip(" /")

        if cleaned_line:
            cleaned_lines.append(cleaned_line)

    return transaction_id, cleaned_lines


def split_transactions(text: str) -> list[list[str]]:
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    transactions = []
    current_transaction = []

    for line in lines:

        if DATE_PATTERN.match(line):

            if current_transaction:
                transactions.append(current_transaction)

            current_transaction = [line]

        elif current_transaction:
            current_transaction.append(line)

    if current_transaction:
        transactions.append(current_transaction)

    return transactions


def split_details_and_amounts(
    lines: list[str]
) -> tuple[list[str], list[Decimal]]:

    amounts = []

    index = len(lines) - 1

    while index >= 0 and is_amount(lines[index]):

        amounts.insert(
            0,
            parse_amount(lines[index])
        )

        index -= 1

    detail_lines = lines[:index + 1]

    return detail_lines, amounts


def parse_transaction(
    block: list[str]
) -> Transaction:

    block = clean_transaction_block(block)

    date = block[0]
    time = block[1]
    transaction_type = block[2]

    remaining = block[3:]

    transaction_id, detail_lines = extract_transaction_id(
        remaining
    )

    detail_lines, amounts = split_details_and_amounts(
        detail_lines
    )

    details = " ".join(detail_lines)

    (
    amount_out,
    amount_in,
    charge,
    balance
) = map_amounts(
    transaction_type,
    amounts
)

    return Transaction(
        date=date,
        time=time,
        transaction_type=transaction_type,
        details=details,
        transaction_id=transaction_id,
        amount_out=amount_out,
        amount_in=amount_in,
        charge=charge,
        balance=balance

    )

def map_amounts(
        transaction_type:str,
        amounts: list[Decimal]
) -> tuple[Decimal, Decimal, Decimal, Decimal | None]:
    amount_out = Decimal("0")
    amount_in = Decimal("0")
    charge = Decimal("0")
    balance: Decimal | None = None  # unknown until found; never a fake 0

    if not amounts:
        return amount_out, amount_in, charge, balance

    # Statements may print debits or fees with a minus sign (e.g. "-9.99").
    # Direction comes from the transaction type, so store magnitudes only.
    # The balance (last value) keeps its sign.
    amounts = [abs(value) for value in amounts[:-1]] + [amounts[-1]]

    if transaction_type in {
        "Cash In",
        "Cashback"
    }:
        amount_in = amounts[0]

        if len(amounts) >= 2:
            balance = amounts[-1]

    elif transaction_type == "Cash Out":
        amount_out = amounts[0]

        if len(amounts) == 3:
            charge = amounts[1]

        balance = amounts[-1]

    elif transaction_type in {
        "Send Money",
        "Make Payment",
        "Mobile Recharge"
    }:
        amount_out = amounts[0]

        if len(amounts) >= 2:
            balance = amounts[-1]

    return amount_out, amount_in, charge, balance

