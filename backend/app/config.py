"""Application-wide limits and settings.

Kept in one place so the middleware, the endpoint and the tests all agree
on the same numbers (think: a Spring @ConfigurationProperties class).
"""

import os

# Largest PDF we accept. Real bKash statements are typically well under 1 MB.
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MiB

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
