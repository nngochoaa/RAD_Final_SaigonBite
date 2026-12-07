"""HTTP helpers shared by every module router (FastAPI)."""

from __future__ import annotations

from typing import Callable, Dict
from urllib.parse import urlencode

from fastapi import Request
from fastapi.responses import RedirectResponse

from shared.common import DomainError


def notice(msg: str = "", err: str = "") -> Dict[str, str]:
    """Dependency: the ?msg= / ?err= banner that back_to() puts on the page after an action."""
    return {"msg": msg, "err": err}


def back_to(page: str, run: Callable[[], str]) -> RedirectResponse:
    """Post/Redirect/Get: run the action, then go back to its page with a success or error message."""
    try:
        result = {"msg": run()}
    except DomainError as error:
        result = {"err": str(error)}
    return RedirectResponse(f"{page}?{urlencode(result)}", status_code=303)


async def form_fields(request: Request) -> Dict[str, str]:
    """Dependency: every submitted form field as text. For forms whose field names are dynamic (qty_<item>)."""
    form = await request.form()
    return {key: value for key, value in form.items() if isinstance(value, str)}
