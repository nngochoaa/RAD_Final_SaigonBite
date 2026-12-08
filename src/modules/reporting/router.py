"""HTTP edge - Reporting."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse

from modules.auth.dependencies import require
from modules.auth.models import SignedInUser, UseCase
from modules.reporting.service import ManagementReportController
from modules.reporting.views import ManagementReportView
from shared.common import DomainError

router = APIRouter(tags=["reporting"])


@router.get("/reports", response_class=HTMLResponse)
def reports_page(user: Annotated[SignedInUser, Depends(require(UseCase.REPORTS, "Order", "R"))],
                 start: str = "", end: str = "") -> str:
    controller, period = ManagementReportController(), {"start": start, "end": end}
    try:
        data = controller.get_page_data(start, end)
        error = ""
    except DomainError as problem:  # wrong period: show the message under the date fields, keep the overview
        data, error = controller.get_skeleton_data(), str(problem)
    return ManagementReportView().render(user, data, period, error)
