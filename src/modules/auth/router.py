"""HTTP edge - Auth: sign in, sign out."""

from __future__ import annotations

from typing import Annotated, Dict, Optional
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse

from infrastructure.web.response import notice
from modules.auth.dependencies import SESSION_COOKIE, current_user
from modules.auth.models import Role, SignedInUser
from modules.auth.service import AuthController
from modules.auth.views import LoginView
from shared.common import DomainError

router = APIRouter(tags=["auth"])
FormText = Annotated[str, Form()]

# Where each role lands after signing in: the page of its own use case.
START_PAGE = {
    Role.CUSTOMER: "/place-order",
    Role.KITCHEN_STAFF: "/incoming-orders",
    Role.SHIPPER: "/deliveries",
    Role.ADMIN: "/catalogue",
    Role.MANAGER: "/reports",
    Role.OFFICE_STAFF: "/login",
}


@router.get("/login", response_class=HTMLResponse)
def login_page(
    flash: Annotated[Dict[str, str], Depends(notice)],
    user: Annotated[Optional[SignedInUser], Depends(current_user)],
) -> str:
    return LoginView().render(AuthController().list_accounts(), user, flash)


@router.post("/login")
def login(role: FormText = "", user_id: FormText = "") -> RedirectResponse:
    controller = AuthController()
    try:
        user = controller.sign_in(role, user_id)
    except DomainError as error:
        return RedirectResponse(f"/login?{urlencode({'err': str(error)})}", status_code=303)
    response = RedirectResponse(START_PAGE[user.role], status_code=303)
    # httponly: scripts cannot read it; samesite=lax: other sites cannot post forms with it.
    response.set_cookie(SESSION_COOKIE, controller.token(user.role, user.user_id), httponly=True, samesite="lax")
    return response


@router.post("/logout")
def logout() -> RedirectResponse:
    response = RedirectResponse("/login?msg=Signed+out.", status_code=303)
    response.delete_cookie(SESSION_COOKIE)
    return response
