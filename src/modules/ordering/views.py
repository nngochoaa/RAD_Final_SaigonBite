"""Views (HTML) - Ordering (place an order; confirm or reject an incoming order).

Markup lives in templates/place_order.html and templates/incoming_orders.html.
"""

from __future__ import annotations

from typing import Dict, Optional

from infrastructure.web.templates import render
from modules.auth.models import SignedInUser
from modules.auth.navigation import page_context


class PlaceOrderView:
    def render(
        self, user: SignedInUser, data: Dict, notice: Optional[Dict] = None, form: Optional[Dict] = None,
        quote: Optional[Dict] = None,
    ) -> str:
        return render("ordering/place_order.html", data=data, flash=notice, form=form or {}, quote=quote, **page_context(user))


class IncomingOrderView:
    def render(self, user: SignedInUser, data: Dict, notice: Optional[Dict] = None) -> str:
        return render("ordering/incoming_orders.html", data=data, flash=notice, **page_context(user))
