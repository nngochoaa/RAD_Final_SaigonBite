"""HTTP edge - Reporting."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse

from modules.auth.dependencies import require
from modules.auth.models import SignedInUser, UseCase
from modules.reporting.service import ManagementReportController
from modules.reporting.views import ManagementReportView

router = APIRouter(tags=["reporting"])


@router.get("/reports", response_class=HTMLResponse)
def reports_page(user: Annotated[SignedInUser, Depends(require(UseCase.REPORTS, "Order", "R"))]) -> str:
    return ManagementReportView().render(user, ManagementReportController().get_skeleton_data())
