"""Pick a spending category for a transaction, using rules only.

Order: strong transaction type -> known business name -> general word -> type
fallback -> "Other". Matching is on whole words, so "bus" no longer matches
"Business Center" and "mart" no longer matches "Smart Telecom".

To add a shop: put its name, in lower case and without punctuation, in
KNOWN_BUSINESSES. Use the full name if one word of it is also an ordinary word
or a person's name ("robi axiata", not "robi").
"""

import re

from app.models.transaction import Transaction

# The type alone decides. Descriptions here are people or agents ("Rahim
# Store"), so they say nothing about what the money was for.
TYPE_CATEGORIES = {
    "cash in": "Income",
    "add money": "Income",
    "cash out": "Cash Withdrawal",
    "mobile recharge": "Mobile",
    "send money": "Transfer",
    "receive money": "Transfer",
    "received money": "Transfer",
    "cashback": "Cashback",
}

# Used only when the description gives no better answer: a "Pay Bill" to a
# university is Education, any other one is Bills.
TYPE_FALLBACKS = {
    "pay bill": "Bills",
    "bill payment": "Bills",
}

KNOWN_BUSINESSES = {
    "Bills": [
        # electricity
        "desco", "dpdc", "nesco", "breb", "bpdb", "wzpdcl", "wzpdco", "palli bidyut", "polli bidyut",
        # gas and water
        "titas gas", "bakhrabad gas", "jalalabad gas", "karnaphuli gas", "wasa",
        # internet, phone line and TV
        "btcl", "link3", "amber it", "carnival internet", "dot internet", "akash dth",
    ],
    "Mobile": [
        "grameenphone", "banglalink", "teletalk", "robi axiata", "airtel", "skitto",
    ],
    "Food": [
        "foodpanda", "pathao food", "hungrynaki", "kfc", "pizza hut", "dominos", "burger king",
        "sultans dine", "kacchi bhai", "chillox", "takeout", "madchef", "star kabab",
        "secret recipe", "north end", "crimson cup", "gloria jeans", "tasty treat", "well food",
    ],
    "Groceries": [
        "shwapno", "agora", "meena bazar", "chaldal", "unimart", "pandamart", "prince bazar",
        "daily shopping",
    ],
    "Transport": [
        "uber", "pathao", "obhai", "shohoz", "bdtickets", "bangladesh railway", "dhaka metro rail",
        "dmtcl", "biman bangladesh", "us bangla", "novoair", "air astra",
    ],
    "Healthcare": [
        "arogga", "medeasy", "lazz pharma", "ibn sina", "labaid", "popular diagnostic", "evercare",
    ],
    "Shopping": [
        "daraz", "aarong", "bata", "rokomari", "pickaboo", "othoba", "star tech", "ryans",
        "walton", "le reve", "cats eye", "miniso",
    ],
    "Education": [
        "10 minute school", "shikho",
    ],
    "Entertainment": [
        "netflix", "spotify", "chorki", "hoichoi", "bongo bd", "star cineplex", "blockbuster cinemas",
    ],
}

GENERAL_WORDS = {
    "Bills": ["electricity", "bidyut", "internet", "broadband"],
    "Food": [
        "restaurant", "resturant", "cafe", "coffee", "pizza", "burger", "food", "foods", "kitchen",
        "biryani", "biriyani", "kabab", "kebab", "bakery", "sweets", "dine",
    ],
    "Groceries": [
        "grocery", "groceries", "mart", "minimart", "bazar", "bazaar", "supermarket", "super shop",
        "supershop", "superstore", "general store", "departmental store", "department store",
    ],
    "Transport": [
        "bus", "transport", "paribahan", "cng", "filling station", "petrol", "railway", "airlines",
        "parking",
    ],
    "Healthcare": [
        "pharmacy", "pharma", "hospital", "clinic", "medicine", "diagnostic", "diagnostics", "dental",
    ],
    "Shopping": [
        "store", "shop", "fashion", "fashions", "clothing", "electronics", "shopping mall", "books",
    ],
    "Education": ["school", "college", "university", "madrasa", "coaching", "tuition"],
    "Entertainment": ["cinema", "cinemas", "cineplex"],
}


def categorize_transaction(transaction: Transaction) -> str:
    transaction_type = _normalize(transaction.transaction_type)
    if transaction_type in TYPE_CATEGORIES:
        return TYPE_CATEGORIES[transaction_type]

    details = _normalize(transaction.details)
    return (
        _known_business(details)
        or _general_word(details)
        or TYPE_FALLBACKS.get(transaction_type, "Other")
    )


def _normalize(text: str) -> str:
    """Lower case, no apostrophes, everything else that isn't a word becomes one space."""
    return re.sub(r"[\W_]+", " ", re.sub(r"['’]", "", text.lower())).strip()


def _find(phrase: str, text: str) -> int:
    """Position of the last whole-word match, or -1."""
    return f" {text} ".rfind(f" {phrase} ")


def _known_business(text: str) -> str | None:
    # The longest name wins: "Pathao Food" is Food although "Pathao" is Transport.
    matches = [
        (len(name), category)
        for category, names in KNOWN_BUSINESSES.items()
        for name in names
        if _find(name, text) >= 0
    ]
    return max(matches)[1] if matches else None


def _general_word(text: str) -> str | None:
    # The word that ends last wins, because names usually end with what the
    # place is: "Hospital Cafe" is a cafe. Ties go to the longer phrase, so
    # "General Store" is Groceries although "store" is Shopping.
    matches = [
        (position + len(word), len(word), category)
        for category, words in GENERAL_WORDS.items()
        for word in words
        if (position := _find(word, text)) >= 0
    ]
    return max(matches)[2] if matches else None
