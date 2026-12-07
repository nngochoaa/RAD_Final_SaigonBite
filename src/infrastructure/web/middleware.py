"""HTTP middleware: runs around every request, before any module router."""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import PlainTextResponse

from infrastructure.config.settings import MAX_FORM_BYTES


async def limit_body_size(request: Request, call_next):
    """Refuse oversized form posts before they are read."""
    if int(request.headers.get("content-length") or 0) > MAX_FORM_BYTES:
        return PlainTextResponse("Form too large", status_code=413)
    return await call_next(request)
