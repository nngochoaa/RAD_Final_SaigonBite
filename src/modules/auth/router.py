"""HTTP edge - Auth: sign in, sign up, sign out, account page."""

from __future__ import annotations

from typing import Annotated, Dict, Optional

from fastapi import APIRouter, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse

from infrastructure.config.settings import SESSION_HOURS
from infrastructure.web.response import form_fields
from modules.auth.dependencies import SESSION_COOKIE, current_user, signed_in
from modules.auth.models import SignedInUser
from modules.auth.navigation import start_page
from modules.auth.service import AuthController
from modules.auth.session import make_token
from modules.auth.views import AccountView, LoginView, SignupView
from shared.common import DomainError

router = APIRouter(tags=["auth"])
FormText = Annotated[str, Form()]
User = Annotated[Optional[SignedInUser], Depends(current_user)]


def _safe_next(next_page: str) -> str:
    """Only go back to a page of this site after sign-in (never to another site: open redirect)."""
    return next_page if next_page.startswith("/") and not next_page.startswith("//") and "\\" not in next_page else ""


@router.get("/login", response_class=HTMLResponse, response_model=None)
def login_page(user: User, next: str = "", msg: str = ""):
    if user:
        return RedirectResponse(start_page(user), status_code=303)
    return LoginView().render(next_page=_safe_next(next), flash={"msg": msg})


@router.post("/login", response_class=HTMLResponse, response_model=None)
def login(username: FormText = "", password: FormText = "", next: FormText = ""):
    try:
        user = AuthController().sign_in(username, password)
    except DomainError as error:
        return HTMLResponse(LoginView().render(next_page=_safe_next(next), flash={"err": str(error)}, username=username),
                            status_code=401)
    return _signed_in_redirect(user, _safe_next(next) or start_page(user))


def _signed_in_redirect(user: SignedInUser, page: str) -> RedirectResponse:
    response = RedirectResponse(page, status_code=303)
    # httponly: scripts cannot read it; samesite=lax: other sites cannot post forms with it.
    # shortcut: add secure=True once the app is served over HTTPS (NFR-03).
    response.set_cookie(SESSION_COOKIE, make_token(user.username), max_age=SESSION_HOURS * 3600,
                        httponly=True, samesite="lax")
    return response


@router.get("/signup", response_class=HTMLResponse, response_model=None)
def signup_page(user: User):
    if user:
        return RedirectResponse(start_page(user), status_code=303)
    return SignupView().render(AuthController().signup_options())


@router.post("/signup", response_class=HTMLResponse, response_model=None)
def signup(form: Annotated[Dict[str, str], Depends(form_fields)]):
    controller = AuthController()
    try:
        user = controller.sign_up(form)
    except DomainError as error:
        # Passwords are never sent back into the page.
        kept = {k: v for k, v in form.items() if "password" not in k}
        return HTMLResponse(SignupView().render(controller.signup_options(), {"err": str(error)}, kept), status_code=400)
    return _signed_in_redirect(user, f"/place-order?hub_id={form['hub_id']}")


@router.post("/logout")
def logout() -> RedirectResponse:
    response = RedirectResponse("/login?msg=Signed+out.", status_code=303)
    response.delete_cookie(SESSION_COOKIE)
    return response


@router.get("/account", response_class=HTMLResponse)
def account_page(user: Annotated[SignedInUser, Depends(signed_in)]) -> str:
    return AccountView().render(user)
