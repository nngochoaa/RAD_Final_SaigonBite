"""HTTP edge - Delivery."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse

from modules.auth.dependencies import require
from modules.auth.models import SignedInUser, UseCase
from modules.delivery.service import DeliverOrderController
from modules.delivery.views import DeliverOrderView

router = APIRouter(tags=["delivery"])


@router.get("/deliveries", response_class=HTMLResponse)
def deliveries_page(user: Annotated[SignedInUser, Depends(require(UseCase.DELIVER_ORDER, "Delivery", "R"))]) -> str:
    return DeliverOrderView().render(user, DeliverOrderController().get_skeleton_data())
