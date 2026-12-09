"""HTTP edge - Delivery: the shipper's deliveries, confirm pickup, confirm delivery, report a failed delivery."""

from __future__ import annotations

from typing import Annotated, Dict

from fastapi import APIRouter, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse

from infrastructure.web.response import back_to, notice
from modules.auth.dependencies import require
from modules.auth.models import SignedInUser, UseCase
from modules.delivery.service import DeliverOrderController
from modules.delivery.views import DeliverOrderView

router = APIRouter(tags=["delivery"])
FormText = Annotated[str, Form()]
CanView = Annotated[SignedInUser, Depends(require(UseCase.DELIVER_ORDER, "Delivery", "R"))]
CanUpdate = Annotated[SignedInUser, Depends(require(UseCase.DELIVER_ORDER, "Delivery", "U"))]


@router.get("/deliveries", response_class=HTMLResponse)
def deliveries_page(user: CanView, flash: Annotated[Dict[str, str], Depends(notice)]) -> str:
    return DeliverOrderView().render(user, DeliverOrderController().get_deliveries(user.user_id), flash)


@router.post("/deliveries/pickup")
def confirm_pickup(user: CanUpdate, order_id: FormText = "") -> RedirectResponse:
    return back_to("/deliveries", lambda: DeliverOrderController().confirm_pickup(user.user_id, order_id))


@router.post("/deliveries/deliver")
def confirm_delivery(user: CanUpdate, order_id: FormText = "", amount_collected: FormText = "",
                     reason: FormText = "") -> RedirectResponse:
    return back_to("/deliveries", lambda: DeliverOrderController().confirm_delivery(
        user.user_id, order_id, amount_collected, reason))


@router.post("/deliveries/fail")
def report_failure(user: CanUpdate, order_id: FormText = "", reason: FormText = "",
                   contact_attempts: FormText = "") -> RedirectResponse:
    return back_to("/deliveries", lambda: DeliverOrderController().report_failure(
        user.user_id, order_id, reason, contact_attempts))
