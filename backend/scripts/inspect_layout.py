"""Show the *shape* of a statement's transaction blocks without revealing its contents.

Run from backend/:
    ../.venv/bin/python -m scripts.inspect_layout path/to/statement.pdf

The password is asked interactively. Never pass it as an argument: it would
be saved in your shell history.

Masking: digits -> 9, lowercase -> a, uppercase -> A. Column headers and known
transaction types are shown as-is, because they are not personal data.
Nothing is written to disk. The output is safe to paste into a chat or issue.
"""

import getpass
import re
import sys
from collections import Counter

from app.parser.pdf_parser import PdfPasswordRequiredError, PdfReadError, read_pdf
from app.parser.table_parser import find_header, parse_table
from app.parser.transaction_parser import (
    IGNORED_LINES,
    clean_transaction_block,
    extract_transaction_id,
    is_amount,
    map_amounts,
    split_details_and_amounts,
    split_transactions,
)

KNOWN_TYPES = {
    "Cash In", "Cash Out", "Cashback", "Send Money", "Make Payment",
    "Mobile Recharge", "Add Money", "Pay Bill", "Payment", "Received Money",
    "Receive Money", "Bank Transfer", "Transfer to Bank", "Remittance",
}
SHOW_BLOCKS = 6


def mask(line: object) -> str:
    line = str(line)
    if line in KNOWN_TYPES or line in IGNORED_LINES:
        return line
    line = re.sub(r"\d", "9", line)
    line = re.sub(r"[a-z]", "a", line)
    return re.sub(r"[A-Z]", "A", line)


def main(path: str) -> None:
    with open(path, "rb") as handle:
        data = handle.read()

    try:
        content = read_pdf(data)
    except PdfPasswordRequiredError:
        content = read_pdf(data, password=getpass.getpass("PDF password: "))
    text = content.text

    print("=== New parser (reads the table by position) ===")
    headers = [find_header(page) for page in content.pages]
    print("Pages:", len(content.pages), "  with table header:", sum(h is not None for h in headers))
    if headers and headers[0]:
        print("Columns left->right:", [name for name, _ in headers[0][0]])
    rows = parse_table(content.pages)
    if rows is None:
        print("No table header found -> the API falls back to the old line parser.\n")
    else:
        types = Counter(r.transaction_type if r.transaction_type in KNOWN_TYPES else mask(r.transaction_type) for r in rows)
        print("Rows:", len(rows))
        print("Rows with balance:", sum(r.balance is not None for r in rows), "/", len(rows))
        print("Rows with an amount (in or out):", sum(bool(r.amount_in or r.amount_out) for r in rows), "/", len(rows))
        print("Rows with a time:", sum(bool(r.time) for r in rows), "/", len(rows))
        print("Transaction types:", dict(types.most_common()))
        print("First rows (masked):")
        for r in rows[:4]:
            print("   ", mask(r.date), "|", mask(r.time), "|", r.transaction_type if r.transaction_type in KNOWN_TYPES else mask(r.transaction_type),
                  "| out", mask(r.amount_out), "in", mask(r.amount_in), "fee", mask(r.charge), "bal", mask(r.balance))
        print()
    print("=== Old line parser (for comparison) ===")

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    blocks = split_transactions(text)

    first_date = next((i for i, line in enumerate(lines) if re.match(r"^\d{2}-[A-Za-z]{3}-\d{2}$", line)), None)
    print(f"Lines: {len(lines)}   Blocks: {len(blocks)}   First date line at index: {first_date}\n")
    print("--- Header (up to 20 lines before the first block) ---")
    for line in lines[: min(first_date or 20, 20)]:
        print("   ", mask(line))

    amount_counts: Counter[int] = Counter()
    types: Counter[str] = Counter()
    zero_balance = 0

    for number, raw_block in enumerate(blocks):
        block = clean_transaction_block(raw_block)
        transaction_type = block[2] if len(block) > 2 else "<missing>"
        _, detail_lines = extract_transaction_id(block[3:])
        _, amounts = split_details_and_amounts(detail_lines)
        *_, balance = map_amounts(transaction_type, amounts)

        amount_counts[len(amounts)] += 1
        types[transaction_type if transaction_type in KNOWN_TYPES else mask(transaction_type)] += 1
        zero_balance += balance is None

        if number < SHOW_BLOCKS:
            print(f"\n--- Block {number + 1}: {len(amounts)} trailing amount(s), balance {'MISSING' if balance is None else 'set'} ---")
            for line in raw_block:
                tag = "  <- amount" if is_amount(line) else ""
                print(f"    {mask(line)}{tag}")

    print("\n--- Summary ---")
    print("Trailing amounts per block:", dict(sorted(amount_counts.items())))
    print("Transaction types:", dict(types.most_common()))
    print(f"Blocks with no balance found: {zero_balance} / {len(blocks)}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python -m scripts.inspect_layout <statement.pdf>")
    try:
        main(sys.argv[1])
    except PdfReadError as error:
        sys.exit(str(error))
