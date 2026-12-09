"""Views (HTML) - Kitchen: preparation board and dish availability. Markup lives in templates/."""

from __future__ import annotations

from typing import Dict, Optional

from infrastructure.web.templates import render
from modules.auth.models import SignedInUser
from modules.auth.navigation import page_context


class OrderPreparationView:
    def render(self, user: SignedInUser, data: Dict, notice: Optional[Dict] = None) -> str:
        return render("kitchen/kitchen.html", data=data, flash=notice, **page_context(user))


class MenuAvailabilityView:
    def render(self, user: SignedInUser, data: Dict, notice: Optional[Dict] = None) -> str:
        return render("kitchen/menu_availability.html", data=data, flash=notice, **page_context(user))
