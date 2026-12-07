"""FastAPI dependencies other modules' routers use to require a role permission (NFR-02).

    CanAccept = Annotated[SignedInUser, Depends(require(UseCase.CONFIRM_REJECT, "Order", "U"))]
"""

from __future__ import annotations

from typing import Annotated, Callable, Optional

from fastapi import Cookie, Depends, HTTPException

from modules.auth.models import OPERATION_LABELS, SignedInUser
from modules.auth.service import AuthController

SESSION_COOKIE = "saigonbite_user"


def current_user(token: Annotated[str, Cookie(alias=SESSION_COOKIE)] = "") -> Optional[SignedInUser]:
    # shortcut: the cookie only names the account (demo sign-in, no password, not signed); add passwords and a
    # signed session once "Manage user accounts" is built. Permissions below are still checked on every request.
    return AuthController().resolve(token) if token else None


def authorize(user: Optional[SignedInUser], use_case: str, entity: str, operation: str) -> SignedInUser:
    """Return the user if the CRUD matrix allows this; otherwise 401 (not signed in) or 403 (not allowed)."""
    if user is None:
        raise HTTPException(status_code=401, detail="Please sign in first.")
    if not user.can(use_case, entity, operation):
        raise HTTPException(
            status_code=403,
            detail=f"{user.role_label} may not {OPERATION_LABELS[operation]} {entity} in \"{use_case}\".",
        )
    return user


def require(use_case: str, entity: str, operation: str) -> Callable[..., SignedInUser]:
    def dependency(user: Annotated[Optional[SignedInUser], Depends(current_user)]) -> SignedInUser:
        return authorize(user, use_case, entity, operation)

    return dependency

