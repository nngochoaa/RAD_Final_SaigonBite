"""HTTP edge - Reporting."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from modules.reporting.service import ManagementReportController
from modules.reporting.views import ManagementReportView

router = APIRouter(tags=["reporting"])


@router.get("/reports", response_class=HTMLResponse)
def reports_page() -> str:
    return ManagementReportView().render(ManagementReportController().get_skeleton_data())
