"""HTTP edge - Dashboard: home page and health check."""

from __future__ import annotations

from typing import Dict, Union

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from modules.dashboard.service import DashboardController
from modules.dashboard.views import HomeView

router = APIRouter(tags=["dashboard"])


@router.get("/", response_class=HTMLResponse)
def home() -> str:
    return HomeView().render(DashboardController().get_overview())


@router.get("/health")
def health() -> Dict[str, Union[str, int]]:
    overview = DashboardController().get_overview()
    return {"status": "ok", "hubs": overview["hub_count"], "orders": overview["total_orders"]}
