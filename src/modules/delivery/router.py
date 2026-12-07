"""HTTP edge - Delivery."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from modules.delivery.service import DeliverOrderController
from modules.delivery.views import DeliverOrderView

router = APIRouter(tags=["delivery"])


@router.get("/deliveries", response_class=HTMLResponse)
def deliveries_page() -> str:
    return DeliverOrderView().render(DeliverOrderController().get_skeleton_data())
