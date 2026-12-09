"""Read a statement table by *position* instead of by text order.

Why: the real bKash app PDF stores its text in an order that has nothing to do
with what you see (the header comes out as "Out, Transaction Details,
Transaction Type, In, ..."), so reading lines top-to-bottom mixes up columns
and rows. Here we:

1. find the column headers on the page and use their x positions as columns,
2. put every line of text into the column it sits under (by x),
3. start a new row at every date in the Date column, and give every other
   line to the row it is level with (by y).

Amounts then come from named columns (Out / In / Charge / Balance), so we no
longer guess what the 1st, 2nd or 3rd number means.
"""

import re
from decimal import Decimal

from app.models.transaction import Transaction
from app.parser.pdf_parser import TextLine
from app.parser.transaction_parser import extract_transaction_id, is_amount, parse_amount

HEADER_LABELS = {
    "date": {"date & time", "date and time", "date"},
    "details": {"transaction details", "details", "description"},
    "type": {"transaction type", "type"},
    "out": {"out", "debit", "withdrawal"},
    "in": {"in", "credit", "deposit"},
    "charge": {"charge/fee", "charge", "fee", "charges"},
    "balance": {"balance"},
}
AMOUNT_COLUMNS = ("out", "in", "charge", "balance")

DATE_RE = re.compile(r"^\d{1,2}[-/ ][A-Za-z]{3}[-/ ]\d{2,4}$")
TIME_RE = re.compile(r"^\d{1,2}:\d{2}(?::\d{2})?\s*([AaPp][Mm])?$")

# How far a header label may sit below the topmost one (e.g. a label split
# over two lines, "Transaction" / "Type").
HEADER_Y_TOLERANCE = 18.0


Columns = list[tuple[str, float]]  # (column name, x centre), sorted by x


def find_header(lines: list[TextLine]) -> tuple[Columns, float] | None:
    """Return the columns and the y where the header ends, or None if absent."""
    found: dict[str, TextLine] = {}
    for line in sorted(lines, key=lambda l: l.y0):
        label = line.text.strip().lower()
        for name, labels in HEADER_LABELS.items():
            if label in labels and name not in found:
                found[name] = line

    if not {"date", "type", "balance"} <= found.keys() or not {"out", "in"} & found.keys():
        return None

    top = min(line.y0 for line in found.values())
    header = {name: line for name, line in found.items() if line.y0 - top <= HEADER_Y_TOLERANCE}
    if not {"date", "type", "balance"} <= header.keys():
        return None

    columns = sorted(((name, line.x_center) for name, line in header.items()), key=lambda c: c[1])
    bottom = max(line.y1 for line in header.values())
    return columns, bottom


def column_of(line: TextLine, columns: Columns) -> str:
    """The column whose centre is nearest to the line's centre."""
    return min(columns, key=lambda c: abs(c[1] - line.x_center))[0]


def parse_table(pages: list[list[TextLine]]) -> list[Transaction] | None:
    """Parse every page. None if no table header is found (caller falls back)."""
    columns: Columns | None = None
    transactions: list[Transaction] = []

    for lines in pages:
        header = find_header(lines)
        if header:
            columns, body_top = header
        elif columns is None:
            continue
        else:
            body_top = 0.0  # continuation page without its own header

        body = [line for line in lines if line.y0 >= body_top - 1]
        transactions.extend(_parse_page(body, columns))

    return transactions if columns is not None else None


def _parse_page(lines: list[TextLine], columns: Columns) -> list[Transaction]:
    cells = [(column_of(line, columns), line) for line in lines]
    date_column = sorted((line for column, line in cells if column == "date"), key=lambda l: l.y0)
    anchors = [line for line in date_column if DATE_RE.match(line.text)]
    if not anchors:
        return []

    # Each row is anchored on its Date & Time cell: the date line plus the
    # time line right under it.
    rows: list[dict[str, list[TextLine]]] = []
    centres: list[float] = []
    for i, date_line in enumerate(anchors):
        next_y = anchors[i + 1].y0 if i + 1 < len(anchors) else float("inf")
        time_line = next(
            (l for l in date_column if TIME_RE.match(l.text) and date_line.y0 < l.y0 < next_y),
            None,
        )
        rows.append({"date": [date_line] + ([time_line] if time_line else [])})
        centres.append((date_line.y0 + (time_line or date_line).y1) / 2)

    # Every other line goes to the row whose Date & Time centre is nearest.
    # This works whether the PDF centres cells vertically (real bKash app
    # statement) or aligns them to the top of the row (demo statement).
    pitch = [b - a for a, b in zip(centres, centres[1:])]
    reach = max(pitch) * 0.75 if pitch else 30.0
    for column, line in cells:
        if column == "date":
            continue
        y = line.y_center
        index = min(range(len(centres)), key=lambda i: abs(centres[i] - y))
        if abs(centres[index] - y) > reach:
            continue  # page title, summary box or footer
        rows[index].setdefault(column, []).append(line)

    return [_to_transaction(row) for row in rows]


def _texts(row: dict[str, list[TextLine]], column: str) -> list[str]:
    return [line.text for line in sorted(row.get(column, []), key=lambda l: (l.y0, l.x0))]


def _amount(row: dict[str, list[TextLine]], column: str) -> Decimal | None:
    for text in _texts(row, column):
        cleaned = text.replace("৳", "").replace("Tk", "").strip()
        if is_amount(cleaned):
            return parse_amount(cleaned)
    return None


def _to_transaction(row: dict[str, list[TextLine]]) -> Transaction:
    date_cell = _texts(row, "date")
    date = next(t for t in date_cell if DATE_RE.match(t))
    time = next((t for t in date_cell if TIME_RE.match(t)), "")

    transaction_id, detail_lines = extract_transaction_id(_texts(row, "details"))
    out, inflow, charge, balance = (_amount(row, c) for c in AMOUNT_COLUMNS)

    return Transaction(
        date=date,
        time=time,
        transaction_type=" ".join(_texts(row, "type")),
        details=" ".join(detail_lines),
        transaction_id=transaction_id,
        # Statements may print debits/fees with a minus sign; the column already
        # tells us the direction, so keep magnitudes. Balance keeps its sign.
        amount_out=abs(out) if out is not None else Decimal("0"),
        amount_in=abs(inflow) if inflow is not None else Decimal("0"),
        charge=abs(charge) if charge is not None else Decimal("0"),
        balance=balance,
    )
