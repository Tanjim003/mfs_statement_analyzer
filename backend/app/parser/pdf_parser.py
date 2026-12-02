
import fitz


def extract_text(
    file_bytes: bytes,
    password: str | None = None,
) -> str:
    with fitz.open(
        stream=file_bytes,
        filetype="pdf",
    ) as document:

        if document.needs_pass:
            if not password:
                raise ValueError(
                    "This PDF requires a password."
                )

            authenticated = document.authenticate(password)

            if not authenticated:
                raise ValueError(
                    "The PDF password is incorrect."
                )

        text = "\n".join(
            page.get_text()
            for page in document
        )

        if not text.strip():
            raise ValueError(
                "No extractable text found in this PDF."
            )

        return text
