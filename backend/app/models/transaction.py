from decimal import Decimal
from pydantic import BaseModel

class Transaction(BaseModel):
    date: str
    time: str
    transaction_type: str
    details: str
    transaction_id: str

    amount_out: Decimal
    amount_in: Decimal
    charge: Decimal
    balance: Decimal
    category: str = "Uncategorized"