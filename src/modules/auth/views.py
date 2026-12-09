"""Views (HTML) - Auth: sign-in, sign-up, account page, access denied. Markup lives in templates/."""

from __future__ import annotations

from typing import Dict, List, Optional

from infrastructure.web.templates import render
from modules.auth.models import CRUD_CHECK, OPERATIONS, SignedInUser
from modules.auth.navigation import page_context
from modules.auth.service import LANGUAGES, LOCAL, TOURIST


class LoginView:
    def render(self, next_page: str = "", flash: Optional[Dict] = None, username: str = "") -> str:
        return render("auth/login.html", next_page=next_page, flash=flash, username=username, **page_context(None))


class SignupView:
    def render(self, kind: str, flash: Optional[Dict] = None, form: Optional[Dict] = None) -> str:
        kind = kind if kind in (LOCAL, TOURIST) else LOCAL
        return render("auth/signup.html", kind=kind, languages=LANGUAGES, flash=flash, form=form or {}, **page_context(None))


class AccountView:
    def render(self, user: SignedInUser) -> str:
        return render("auth/account.html", permissions=self._permissions(user.role), **page_context(user))

    @staticmethod
    def _permissions(role: str) -> List:
        """(entity, [use cases for C, R, U, D]) rows of the CRUD Check for this role."""
        return [
            (entity, ["; ".join(sorted(cell[op])) or "—" for op in OPERATIONS])
            for (row_role, entity), cell in CRUD_CHECK.items()
            if row_role == role
        ]


class AccessDeniedView:
    def render(self, status_code: int, message: str, user: Optional[SignedInUser]) -> str:
        return render("auth/access_denied.html", status_code=status_code, message=message, **page_context(user))
