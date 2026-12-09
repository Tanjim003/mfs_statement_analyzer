"""Build small synthetic PDFs in memory for tests. No real statement data."""

import fitz

# Synthetic bKash-style statement. All names and numbers are made up.
SYNTHETIC_STATEMENT_LINES = [
    "Date & Time",
    "Transaction",
    "Type",
    "Transaction Details",
    "05-May-24",
    "10:15 am",
    "Send Money",
    "To 01712345678 Rahim Uddin",
    "TRX ID: SYN0001AAA",
    "500.00",
    "1,500.00",
    "06-May-24",
    "01:20 pm",
    "Make Payment",
    "Shwapno Supermarket / 01812345678",
    "TRX ID: SYN0002BBB",
    "250.00",
    "1,250.00",
    "07-May-24",
    "06:45 pm",
    "Cash Out",
    "Agent 01998765432 Banani Telecom",
    "TRX ID: SYN0003CCC",
    "1,000.00",
    "18.50",
    "231.50",
    "08-May-24",
    "09:00 am",
    "Cash In",
    "From Agent 01611111111 Gulshan Store",
    "TRX ID: SYN0004DDD",
    "2,000.00",
    "2,231.50",
]


def make_pdf(lines: list[str], password: str | None = None) -> bytes:
    document = fitz.open()
    page = document.new_page()
    y = 40
    for line in lines:
        if y > 800:
            page = document.new_page()
            y = 40
        page.insert_text((40, y), line, fontsize=9)
        y += 14

    if password:
        data = document.tobytes(
            encryption=fitz.PDF_ENCRYPT_AES_256,
            user_pw=password,
            owner_pw=password + "-owner",
        )
    else:
        data = document.tobytes()
    document.close()
    return data


# ---------------------------------------------------------------------------
# Table layout like the real bKash app statement: columns positioned on the
# page, text written in a scrambled order (so plain text extraction does not
# follow the visual order), single-line cells vertically centred in each row.
# ---------------------------------------------------------------------------

# Visual left->right order: (header label, left x, right x)
TABLE_COLUMNS = {
    "date": ("Date & Time", 30, 100),
    "details": ("Transaction Details", 105, 255),
    "type": ("Transaction Type", 260, 335),
    "out": ("Out", 340, 395),
    "in": ("In", 400, 450),
    "charge": ("Charge/Fee", 455, 505),
    "balance": ("Balance", 510, 565),
}
# The order the real PDF stores its header text in (from the masked inspector).
HEADER_WRITE_ORDER = ["out", "details", "type", "in", "charge", "date", "balance"]
NUMERIC = {"out", "in", "charge", "balance"}

# Synthetic rows. Charges are printed negative, as in the real statement.
TABLE_ROWS = [
    {"date": ["05-May-24", "10:15:02 AM"], "details": ["01712345678 / TRX ID: SYNTA0001"],
     "type": ["Cash In"], "in": "2,000.00", "balance": "2,500.00"},
    {"date": ["06-May-24", "01:20:10 PM"], "details": ["01812345678 / TRX ID: SYNTA0002"],
     "type": ["Send Money"], "out": "500.00", "charge": "-5.00", "balance": "1,995.00"},
    {"date": ["07-May-24", "06:45:33 PM"], "details": ["SHWAPNO SUPERMARKET / 01998765432 / TRX ID:", "SYNTA0003"],
     "type": ["Make Payment"], "out": "250.00", "balance": "1,745.00"},
    {"date": ["08-May-24", "09:00:00 AM"], "details": ["01611111111 / TRX ID: SYNTA0004"],
     "type": ["Cash Out"], "out": "1,000.00", "charge": "-18.50", "balance": "726.50"},
    {"date": ["09-May-24", "08:30:00 PM"], "details": ["TRX ID: SYNTA0005"],
     "type": ["Mobile Recharge"], "out": "50.00", "balance": "676.50"},
    {"date": ["10-May-24", "11:11:11 AM"], "details": ["Daraz Bangladesh / TRX ID: SYNTA0006"],
     "type": ["Payment"], "out": "300.00", "balance": "376.50"},
]


def make_table_pdf(rows: list[dict] = TABLE_ROWS, password: str | None = None, seed: int = 7) -> bytes:
    import random

    font = fitz.Font("helv")
    size = 8
    line_height = 10
    row_height = 34
    writes: list[tuple[float, float, str]] = []  # (x, baseline y, text)

    def put(column: str, y_center: float, lines: list[str]) -> None:
        left, right = TABLE_COLUMNS[column][1:]
        top = y_center - len(lines) * line_height / 2
        for i, text in enumerate(lines):
            if column in NUMERIC:  # right-aligned numbers
                x = right - font.text_length(text, size)
            else:
                x = left
            writes.append((x, top + (i + 1) * line_height - 2, text))

    document = fitz.open()
    page = document.new_page()
    page.insert_text((30, 40), "bKash-like Statement (SYNTHETIC)", fontsize=12)
    page.insert_text((30, 58), "Wallet Number: 01700000000", fontsize=8)

    header_y = 90
    for key in HEADER_WRITE_ORDER:
        label, left, right = TABLE_COLUMNS[key]
        x = (left + right) / 2 - font.text_length(label, size) / 2
        page.insert_text((x, header_y), label, fontsize=size, fontname="helv")

    y = header_y + 12
    for row in rows:
        centre = y + row_height / 2
        put("date", centre, row["date"])
        put("details", centre, row["details"])
        put("type", centre, row["type"])
        for key in ("out", "in", "charge", "balance"):
            if key in row:
                put(key, centre, [row[key]])
        y += row_height

    random.Random(seed).shuffle(writes)  # scramble the stored text order
    for x, baseline, text in writes:
        page.insert_text((x, baseline), text, fontsize=size, fontname="helv")

    page.insert_text((30, y + 40), "This statement is system generated.", fontsize=7)

    kwargs = {}
    if password:
        kwargs = {"encryption": fitz.PDF_ENCRYPT_AES_256, "user_pw": password, "owner_pw": password + "-o"}
    data = document.tobytes(**kwargs)
    document.close()
    return data
