"""Reject request bodies larger than a fixed limit, before they are parsed.

Why a middleware and not just a check in the endpoint?
FastAPI parses the multipart body *before* the endpoint function runs, so an
endpoint-only check would let a 2 GB upload be fully received first.
This sits at the ASGI layer (comparable to a Servlet Filter wrapping the
request InputStream) and stops reading as soon as the limit is crossed.
"""

from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

TOO_LARGE_MESSAGE = "The uploaded file is too large. The maximum size is 5 MB."


class BodySizeLimitMiddleware:
    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # 1. Fast path: trust-but-verify the declared Content-Length.
        content_length = dict(scope["headers"]).get(b"content-length")
        if content_length is not None:
            try:
                declared = int(content_length)
            except ValueError:
                await self._reject(scope, receive, send, 400, "Invalid Content-Length header.")
                return
            if declared > self.max_bytes:
                await self._reject(scope, receive, send, 413, TOO_LARGE_MESSAGE)
                return

        # 2. Count the bytes actually received. This covers chunked uploads
        #    (no Content-Length) and clients that lie about the length.
        received = 0

        async def limited_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    # FastAPI re-raises HTTPException from body parsing, so
                    # this becomes a normal 413 JSON response.
                    raise HTTPException(status_code=413, detail=TOO_LARGE_MESSAGE)
            return message

        await self.app(scope, limited_receive, send)

    @staticmethod
    async def _reject(scope: Scope, receive: Receive, send: Send, status: int, detail: str) -> None:
        response = JSONResponse({"detail": detail}, status_code=status)
        await response(scope, receive, send)
