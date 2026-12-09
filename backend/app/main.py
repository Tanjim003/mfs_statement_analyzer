from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.formparsers import MultiPartParser

from app.api.statements import router as statement_router
from app.config import (
    API_DOCS_ENABLED,
    CORS_ALLOWED_ORIGINS,
    MAX_REQUEST_BYTES,
    STATIC_DIR,
)
from app.middleware.body_size_limit import BodySizeLimitMiddleware

# Keep uploads in RAM. Starlette buffers each uploaded file in a
# SpooledTemporaryFile that is written to a temp file on disk once it passes
# spool_max_size (1 MB by default). BodySizeLimitMiddleware guarantees no
# request is larger than MAX_REQUEST_BYTES, so with this threshold the
# statement PDF can never roll over to disk.
MultiPartParser.spool_max_size = MAX_REQUEST_BYTES


def create_app(*, docs_enabled: bool, static_dir: str | None) -> FastAPI:
    """Build the application. Settings are parameters so tests can build
    variants (think: a Spring @Configuration class taking properties)."""
    app = FastAPI(
        title="Statement Analyzer",
        version="1.0.0",
        docs_url="/docs" if docs_enabled else None,
        redoc_url="/redoc" if docs_enabled else None,
        openapi_url="/openapi.json" if docs_enabled else None,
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

    if static_dir is not None:
        if not (Path(static_dir) / "index.html").is_file():
            # Fail at startup, not on the first visitor's request.
            raise RuntimeError(f"STATIC_DIR has no index.html: {static_dir}")
        # Mounted LAST: Starlette tries routes in order, so /health and /api/...
        # match first and only the remaining paths reach the static files.
        # html=True serves index.html for "/". The app has no client-side
        # routes, so other unknown paths are a plain 404.
        app.mount("/", StaticFiles(directory=static_dir, html=True), name="frontend")

    return app


app = create_app(docs_enabled=API_DOCS_ENABLED, static_dir=STATIC_DIR)
