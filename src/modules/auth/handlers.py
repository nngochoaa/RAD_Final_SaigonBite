"""Exception handler - Auth: show the permission checks' 401/403 as an HTML page."""

from __future__ import annotations

from fastapi import Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import HTMLResponse
from starlette.exceptions import HTTPException

from modules.auth.views import AccessDeniedView


async def access_denied_page(request: Request, exc: HTTPException):
    if exc.status_code in (401, 403):
        return HTMLResponse(AccessDeniedView().render(exc.status_code, str(exc.detail)), status_code=exc.status_code)
    return await http_exception_handler(request, exc)
