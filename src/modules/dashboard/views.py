"""Views (HTML) - Landing page. Markup lives in templates/landing.html."""

from __future__ import annotations

from typing import Dict

from infrastructure.web.templates import render
from modules.auth.navigation import page_context


class LandingView:
    def render(self, data: Dict) -> str:
        return render("dashboard/landing.html", data=data, **page_context(None))
