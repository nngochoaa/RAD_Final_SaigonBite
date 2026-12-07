"""Views (HTML) - Delivery. Markup lives in templates/deliveries.html."""

from __future__ import annotations

from typing import Dict

from infrastructure.web.templates import render
from modules.auth.models import SignedInUser
from modules.auth.navigation import page_context


class DeliverOrderView:
    def render(self, user: SignedInUser, data: Dict) -> str:
        return render("delivery/deliveries.html", data=data, **page_context(user))
