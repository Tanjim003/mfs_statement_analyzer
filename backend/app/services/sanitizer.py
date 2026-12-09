"""Remove personal identifiers from transaction descriptions before they leave the API.

Rules (applied to every transaction type):
- Bangladeshi mobile numbers, including +88/88 prefixes, spaces/dashes and
  masked forms such as 017XXXXX678 or 017*****678
- Email addresses
- TRX ID labels and values
- Any run of 6+ digits (account / reference numbers)

Person-to-person types (e.g. Send Money) have their description removed
entirely. The free text there is a private person's name or a user-typed
reference, and no regex can reliably tell a name from a shop name.
"""

import re

PERSON_TO_PERSON_TYPES = {
    "Send Money",
    "Receive Money",
    "Received Money",
}

_PATTERNS = [
    # Mobile numbers: optional +88 / 88, then 01[3-9] and 8 more digits or mask chars.
    re.compile(r"(?<![\w*])(?:\+?88[\s-]?)?01[3-9](?:[\s-]?[\dXx*]){8}(?![\w*])"),
    # Email addresses.
    re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    # TRX ID label + value (the parser already strips these; defense in depth).
    re.compile(r"\bTRX\s*ID\s*:?\s*[A-Za-z0-9]+", re.IGNORECASE),
    # Long digit runs: account numbers, references, unformatted phone numbers.
    re.compile(r"(?<!\w)\d(?:[\s-]?\d){5,}(?!\w)"),
]

# Punctuation left dangling after a removal, e.g. "Shop / " or "Agent: ".
_LEFTOVER_SEPARATORS = re.compile(r"(?:\s*[/|:,;-]\s*)+$|^(?:\s*[/|:,;-]\s*)+")
_EMPTY_BRACKETS = re.compile(r"\(\s*\)|\[\s*\]")
_WHITESPACE = re.compile(r"\s+")


def sanitize_description(transaction_type: str, details: str) -> str:
    if transaction_type in PERSON_TO_PERSON_TYPES:
        return ""

    text = details
    for pattern in _PATTERNS:
        text = pattern.sub(" ", text)

    text = _EMPTY_BRACKETS.sub(" ", text)
    text = _WHITESPACE.sub(" ", text).strip()
    text = _LEFTOVER_SEPARATORS.sub("", text).strip()
    return text
