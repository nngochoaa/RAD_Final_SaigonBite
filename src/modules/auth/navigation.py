"""The menu each signed-in user sees: only the pages their role may open (same rules the routers enforce)."""

from __future__ import annotations

from typing import Dict, List, Optional

from modules.auth.models import SignedInUser, UseCase

# (path, label, permission the page's router requires). Keep in step with the routers; a test checks it.
MENU = [
    ("/place-order", "Order food", (UseCase.PLACE_ORDER, "Order", "C")),
    ("/incoming-orders", "Incoming orders", (UseCase.CONFIRM_REJECT, "Order", "R")),
    ("/kitchen", "Kitchen", (UseCase.PREPARE_ORDER, "Order", "R")),
    ("/kitchen/menu", "Menu availability", (UseCase.MANAGE_AVAILABILITY, "MenuItem", "R")),
    ("/deliveries", "Deliveries", (UseCase.DELIVER_ORDER, "Delivery", "R")),
    ("/catalogue", "Catalogue", (UseCase.MANAGE_CATALOGUE, "Brand", "R")),
    ("/reports", "Reports", (UseCase.REPORTS, "Order", "R")),
]


def menu_for(user: Optional[SignedInUser]) -> List[Dict[str, str]]:
    if user is None:
        return []
    return [{"path": path, "label": label} for path, label, permission in MENU if user.can(*permission)]


def start_page(user: SignedInUser) -> str:
    """Where a user lands after signing in: their first page, or their account page if they have none yet."""
    menu = menu_for(user)
    return menu[0]["path"] if menu else "/account"


def page_context(user: Optional[SignedInUser]) -> Dict:
    """What shared/base.html needs on every page: who is signed in and their menu."""
    return {"user": user, "menu": menu_for(user)}
