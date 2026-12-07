"""Exception handler - Auth: signed-out visitors go to the sign-in page; 403 shows a "not allowed" page."""

from __future__ import annotations

from urllib.parse import urlencode

from fastapi import Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette.exceptions import HTTPException

from modules.auth.dependencies import SESSION_COOKIE, current_user
from modules.auth.views import AccessDeniedView


async def access_denied_page(request: Request, exc: HTTPException):
    if exc.status_code == 401 and request.method == "GET":
        page = request.url.path + (f"?{request.url.query}" if request.url.query else "")
        return RedirectResponse(f"/login?{urlencode({'next': page})}", status_code=303)
    if exc.status_code in (401, 403):
        user = current_user(request.cookies.get(SESSION_COOKIE, ""))
        return HTMLResponse(AccessDeniedView().render(exc.status_code, str(exc.detail), user), status_code=exc.status_code)
    return await http_exception_handler(request, exc)
