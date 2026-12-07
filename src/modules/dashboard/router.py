"""HTTP edge - Dashboard: landing page and health check."""

from __future__ import annotations

from typing import Annotated, Dict, Optional, Union

from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse, RedirectResponse

from modules.auth.dependencies import current_user
from modules.auth.models import SignedInUser
from modules.auth.navigation import start_page
from modules.dashboard.service import DashboardController
from modules.dashboard.views import LandingView

router = APIRouter(tags=["dashboard"])


@router.get("/", response_class=HTMLResponse, response_model=None)
def home(user: Annotated[Optional[SignedInUser], Depends(current_user)]) -> Union[str, RedirectResponse]:
    """Visitors see the landing page; signed-in users go straight to their own first page."""
    if user:
        return RedirectResponse(start_page(user), status_code=303)
    return LandingView().render(DashboardController().get_landing())


@router.get("/health")
def health() -> Dict[str, Union[str, int]]:
    return {"status": "ok", **DashboardController().get_health()}
