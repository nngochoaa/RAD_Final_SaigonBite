"""Views (HTML) - Reporting. Markup lives in templates/reports.html."""

from __future__ import annotations

from typing import Dict

from infrastructure.web.templates import render
from modules.auth.models import SignedInUser
from modules.auth.navigation import page_context


class ManagementReportView:
    def render(self, user: SignedInUser, data: Dict) -> str:
        return render("reporting/reports.html", data=data, **page_context(user))
