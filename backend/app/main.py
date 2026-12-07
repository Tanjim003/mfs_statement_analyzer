from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.formparsers import MultiPartParser

from app.api.statements import router as statement_router
from app.config import CORS_ALLOWED_ORIGINS, MAX_REQUEST_BYTES
from app.middleware.body_size_limit import BodySizeLimitMiddleware

# Keep uploads in RAM. Starlette buffers each uploaded file in a
# SpooledTemporaryFile that is written to a temp file on disk once it passes
# spool_max_size (1 MB by default). BodySizeLimitMiddleware guarantees no
# request is larger than MAX_REQUEST_BYTES, so with this threshold the
# statement PDF can never roll over to disk.
MultiPartParser.spool_max_size = MAX_REQUEST_BYTES

app = FastAPI(
    title="Statement Analyzer",
    version="1.0.0",
)

# Middleware added last runs first. Order on the way in:
# CORS -> body size limit -> routes.
app.add_middleware(BodySizeLimitMiddleware, max_bytes=MAX_REQUEST_BYTES)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.get("/health")
def health():
    return {"status": "up"}


app.include_router(statement_router)
