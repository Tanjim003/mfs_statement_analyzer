import logging

from fastapi import APIRouter, File, Form, HTTPException, Response, UploadFile
from fastapi.concurrency import run_in_threadpool

from app.config import MAX_UPLOAD_BYTES
from app.middleware.body_size_limit import TOO_LARGE_MESSAGE
from app.models.transaction import (
    AnalyzeResponse,
    Transaction,
    TransactionResponse,
)
from app.parser.pdf_parser import (
    INVALID_PDF_MESSAGE,
    PdfContent,
    PdfReadError,
    looks_like_pdf,
    read_pdf,
)
from app.parser.table_parser import parse_table
from app.parser.transaction_parser import parse_transaction, split_transactions
from app.services.categorizations_service import categorize_transaction
from app.services.insights import build_summary
from app.services.sanitizer import sanitize_description

# PRIVACY RULE for this module: never log or print file bytes, the password,
# extracted text, transactions or exception messages. Exception *type names*
# are the only thing that may be logged.
logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/statements",
    tags=["statements"],
)

UNREADABLE_STATEMENT_MESSAGE = (
    "We couldn't read the transactions in this statement. "
    "The format may not be supported yet."
)
NO_TRANSACTIONS_MESSAGE = (
    "No transactions were found in this PDF. Please upload a bKash statement."
)


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_statement(
    response: Response,
    file: UploadFile = File(...),
    password: str | None = Form(default=None),
) -> AnalyzeResponse:
    # The response holds a person's transactions: browsers and proxies must
    # not keep a copy.
    response.headers["Cache-Control"] = "no-store"
    try:
        # Read at most one byte past the limit: enough to detect "too big"
        # without loading an arbitrarily large file into memory.
        file_bytes = await file.read(MAX_UPLOAD_BYTES + 1)
    finally:
        await file.close()

    if not file_bytes:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    if len(file_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=TOO_LARGE_MESSAGE)

    # PDF decryption and parsing are CPU work. Running them here, directly in
    # the async function, would block the event loop: every other request
    # would wait until this statement was parsed. run_in_threadpool hands the
    # work to a worker thread and lets the event loop keep serving.
    return await run_in_threadpool(_analyze_pdf, file_bytes, password)


def _analyze_pdf(file_bytes: bytes, password: str | None) -> AnalyzeResponse:
    if not looks_like_pdf(file_bytes):
        raise HTTPException(status_code=400, detail=INVALID_PDF_MESSAGE)

    try:
        content = read_pdf(file_bytes, password=password)
    except PdfReadError as error:
        # str(error) is one of our own fixed, safe messages.
        raise HTTPException(status_code=400, detail=str(error)) from None

    try:
        transactions = _parse_and_categorize(content)
    except Exception as error:
        # The parser is fed untrusted input. Any failure becomes a safe 422.
        # Only the type name is logged: messages (e.g. Pydantic validation
        # errors) can contain statement data.
        logger.warning("Statement parsing failed: %s", type(error).__name__)
        raise HTTPException(status_code=422, detail=UNREADABLE_STATEMENT_MESSAGE) from None

    if not transactions:
        raise HTTPException(status_code=422, detail=NO_TRANSACTIONS_MESSAGE)

    public_transactions = [_to_response(transaction) for transaction in transactions]
    return AnalyzeResponse(
        transactions=public_transactions,
        summary=build_summary(public_transactions),
    )


def _parse_and_categorize(content: PdfContent) -> list[Transaction]:
    # Prefer reading the table by position (works for the real bKash app PDF,
    # whose stored text order is scrambled). Fall back to the line-by-line
    # parser for PDFs without a recognisable table header.
    transactions = parse_table(content.pages)
    if transactions is None:
        transactions = [
            parse_transaction(block) for block in split_transactions(content.text)
        ]
    for transaction in transactions:
        # Categorize on the raw details, before sanitizing removes text.
        transaction.category = categorize_transaction(transaction)
    return transactions


def _to_response(transaction: Transaction) -> TransactionResponse:
    return TransactionResponse(
        date=transaction.date,
        time=transaction.time,
        transaction_type=transaction.transaction_type,
        description=sanitize_description(
            transaction.transaction_type, transaction.details
        ),
        category=transaction.category,
        amount=transaction.amount_in - transaction.amount_out,
        fee=transaction.charge,
        balance=transaction.balance,
    )
