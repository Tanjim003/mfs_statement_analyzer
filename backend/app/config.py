"""Application-wide limits and settings.

Kept in one place so the middleware, the endpoint and the tests all agree
on the same numbers (think: a Spring @ConfigurationProperties class).
"""

import os

# Largest PDF we accept. Real bKash statements are typically well under 1 MB.
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MiB

# PDF parsing runs one statement at a time. PyMuPDF (MuPDF) is not thread-safe:
# parsing two PDFs in parallel threads can return wrong data or crash the
# process. Uploads that arrive while one is being parsed wait in a short queue;
# beyond that the API answers 503 "busy" instead of piling up uploads in RAM
# (each waiting upload holds up to 5 MB, and the free host has 512 MB).
MAX_QUEUED_PARSES = 4

# A multipart request is the file plus boundaries, part headers and the
# password field. 64 KiB of headroom covers that overhead comfortably.
MAX_REQUEST_BYTES = MAX_UPLOAD_BYTES + 64 * 1024

# Browser origins allowed to call the API. Default: the local Vite dev server.
# Comma-separated; set CORS_ALLOWED_ORIGINS when a deployed frontend exists.
CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ALLOWED_ORIGINS", "http://localhost:5173"
    ).split(",")
    if origin.strip()
]


def _env_flag(name: str, default: bool) -> bool:
    """Read a true/false environment variable. Anything else is a startup error."""
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    normalized = value.strip().lower()
    if normalized in ("true", "1", "yes"):
        return True
    if normalized in ("false", "0", "no"):
        return False
    raise ValueError(f"{name} must be true or false")


# Swagger UI (/docs, /redoc) and /openapi.json. On for local development; the
# Docker image turns it off, so the public deployment doesn't advertise the API.
API_DOCS_ENABLED = _env_flag("API_DOCS_ENABLED", default=True)

# Folder with the built React app (frontend/dist). When set, FastAPI serves it
# at "/" so the API and the UI share one origin (see ARCHITECTURE.md). Unset in local
# development, where Vite serves the UI.
STATIC_DIR = os.getenv("STATIC_DIR") or None
