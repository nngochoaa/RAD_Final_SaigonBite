"""Views (HTML) - Reporting. Markup lives in templates/reports.html."""

from __future__ import annotations

from typing import Dict

from infrastructure.web.templates import render
from modules.auth.models import SignedInUser
from modules.auth.navigation import page_context


class ManagementReportView:
    def render(self, user: SignedInUser, data: Dict, period: Dict, error: str = "") -> str:
        data = {"sales": None, "performance": None, **data}  # strict template: keys exist even without a period
        return render("reporting/reports.html", data=data, period=period, error=error, **page_context(user))
