from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse

Next = Callable[[Request], Awaitable[Response]]
MAX_BODY_BYTES = 65_536
READ_ONLY = {"GET", "HEAD", "OPTIONS"}


class RequestGuard:
    """Refuses oversized requests and changes sent from other websites, and adds safe headers."""

    def __init__(self, app_url: str) -> None:
        self._app_url = app_url

    async def __call__(self, request: Request, call_next: Next) -> Response:
        response = self._refusal(request) or await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "frame-ancestors 'none'; base-uri 'none'; object-src 'none'"
        )
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    def _refusal(self, request: Request) -> Response | None:
        if request.method in READ_ONLY:
            return None
        origin = request.headers.get("origin")
        if origin and origin != self._app_url:
            return JSONResponse({"error": "That request came from another website."}, 403)
        length = request.headers.get("content-length", "0")
        if "transfer-encoding" in request.headers or not length.isdigit():
            return JSONResponse({"error": "That request could not be read."}, 411)
        if int(length) > MAX_BODY_BYTES:
            return JSONResponse({"error": "That is too much data."}, 413)
        return None
