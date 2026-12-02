
from fastapi import (
    APIRouter,
    UploadFile,
    File,
    Form,
    HTTPException,
)

import fitz

from app.parser.pdf_parser import extract_text
from app.services.categorizations_service import categorize_transaction
from app.parser.transaction_parser import (
    split_transactions,
    parse_transaction,
)

router = APIRouter(
    prefix="/api/v1/statements",
    tags=["statements"],
)


@router.post("/analyze")
async def analyze_statement(
    file: UploadFile = File(...),
    password: str | None = Form(default=None),
):
    file_bytes = await file.read()

    if not file_bytes:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is empty.",
        )

    try:
        raw_text = extract_text(
            file_bytes,
            password=password,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error
    except fitz.FileDataError as error:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid PDF.",
        ) from error
    finally:
        await file.close()

    blocks = split_transactions(raw_text)

    transactions = [
        parse_transaction(block)
        for block in blocks
    ]

    for transaction in transactions:
        transaction.category = categorize_transaction(
            transaction
        )

    return {
        "filename": file.filename,
        "transaction_count": len(transactions),
        "transactions": transactions,
    }
