"""Views (HTML) - Catalogue (manage brands, menu items and hub offerings). Markup lives in templates/catalogue.html."""

from __future__ import annotations

from typing import Dict, Optional

from infrastructure.web.templates import render
from modules.auth.models import SignedInUser
from modules.auth.navigation import page_context


class CatalogueManagementView:
    def render(self, user: SignedInUser, data: Dict, notice: Optional[Dict] = None) -> str:
        return render("catalogue/catalogue.html", data=data, flash=notice, **page_context(user))
