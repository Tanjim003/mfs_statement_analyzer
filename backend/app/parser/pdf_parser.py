from dataclasses import dataclass

import fitz


class PdfReadError(Exception):
    """A PDF problem whose message is safe to show to the user.

    The message is always one of the fixed strings below. It never contains
    file contents, the password, or a PyMuPDF error message.
    """


class PdfPasswordRequiredError(PdfReadError):
    pass


class PdfPasswordIncorrectError(PdfReadError):
    pass


INVALID_PDF_MESSAGE = "The uploaded file is not a valid PDF."

# The PDF spec requires the "%PDF-" header within the first 1024 bytes.
PDF_MAGIC = b"%PDF-"


def looks_like_pdf(file_bytes: bytes) -> bool:
    return PDF_MAGIC in file_bytes[:1024]


@dataclass(frozen=True)
class TextLine:
    """One line of text and where it sits on the page (PDF points, y grows down)."""

    text: str
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def x_center(self) -> float:
        return (self.x0 + self.x1) / 2

    @property
    def y_center(self) -> float:
        return (self.y0 + self.y1) / 2


@dataclass(frozen=True)
class PdfContent:
    text: str                      # plain text, in the PDF's stored order
    pages: list[list[TextLine]]    # positioned lines, per page


def read_pdf(
    file_bytes: bytes,
    password: str | None = None,
) -> PdfContent:
    """Open the PDF from memory (no temp file); return its text and line positions."""
    try:
        with fitz.open(stream=file_bytes, filetype="pdf") as document:

            if document.needs_pass:
                if not password:
                    raise PdfPasswordRequiredError(
                        "This PDF is password-protected. Please enter its password."
                    )

                if not document.authenticate(password):
                    raise PdfPasswordIncorrectError(
                        "The PDF password is incorrect."
                    )

            texts: list[str] = []
            pages: list[list[TextLine]] = []
            for page in document:
                texts.append(page.get_text())
                pages.append(_page_lines(page))

    except PdfReadError:
        raise
    except RuntimeError:
        # fitz.FileDataError, EmptyFileError and other PyMuPDF failures are
        # RuntimeError subclasses. Their messages are not shown to the user.
        raise PdfReadError(INVALID_PDF_MESSAGE) from None

    text = "\n".join(texts)
    if not text.strip():
        raise PdfReadError(
            "No readable text was found in this PDF. Scanned statements are not supported."
        )

    return PdfContent(text=text, pages=pages)


def extract_text(
    file_bytes: bytes,
    password: str | None = None,
) -> str:
    return read_pdf(file_bytes, password).text


def _page_lines(page) -> list[TextLine]:
    lines = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            text = "".join(span["text"] for span in line["spans"]).strip()
            if text:
                x0, y0, x1, y1 = line["bbox"]
                lines.append(TextLine(text, x0, y0, x1, y1))
    return lines
