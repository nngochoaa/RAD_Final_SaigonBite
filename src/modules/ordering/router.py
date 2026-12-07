"""HTTP edge - Ordering: place an order; confirm or reject incoming orders."""

from __future__ import annotations

from typing import Annotated, Dict, Union
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse

from infrastructure.web.response import back_to, form_fields, notice
from modules.auth.dependencies import require
from modules.auth.models import SignedInUser, UseCase
from modules.ordering.service import IncomingOrderController, PlaceOrderController
from modules.ordering.views import IncomingOrderView, PlaceOrderView
from shared.common import DomainError

router = APIRouter(tags=["ordering"])
Notice = Annotated[Dict[str, str], Depends(notice)]
FormText = Annotated[str, Form()]
CanOrder = Annotated[SignedInUser, Depends(require(UseCase.PLACE_ORDER, "Order", "C"))]
CanViewIncoming = Annotated[SignedInUser, Depends(require(UseCase.CONFIRM_REJECT, "Order", "R"))]
CanDecide = Annotated[SignedInUser, Depends(require(UseCase.CONFIRM_REJECT, "Order", "U"))]


@router.get("/place-order", response_class=HTMLResponse)
def place_order_page(user: CanOrder, flash: Notice, hub_id: str = "") -> str:
    return PlaceOrderView().render(user, PlaceOrderController().get_form_data(user.user_id, hub_id), flash)


@router.post("/place-order", response_class=HTMLResponse, response_model=None)
def place_order(user: CanOrder, form: Annotated[Dict[str, str], Depends(form_fields)]) -> Union[str, RedirectResponse]:
    """'Review price' re-renders the form with the breakdown; 'Confirm order' saves and redirects."""
    form["customer_id"] = user.user_id  # a customer orders only for themself, whatever the form says
    controller = PlaceOrderController()
    flash: Dict[str, str] = {}
    quote = None
    if form.get("action") == "confirm":
        try:
            order_id = controller.place_order(form)
            query = urlencode({"msg": f"Order {order_id} placed and sent to the hub."})
            return RedirectResponse(f"/place-order?{query}", status_code=303)
        except DomainError as error:
            flash = {"err": str(error)}
    try:
        quote = controller.quote(form)
    except DomainError as error:
        flash = flash or {"err": str(error)}
    data = controller.get_form_data(form.get("customer_id", ""), form.get("hub_id", ""))
    return PlaceOrderView().render(user, data, flash, form, quote)


@router.get("/incoming-orders", response_class=HTMLResponse)
def incoming_orders_page(user: CanViewIncoming, flash: Notice, order_id: str = "") -> str:
    return IncomingOrderView().render(user, IncomingOrderController().get_queue(user.user_id, order_id), flash)


@router.post("/incoming-orders/accept")
def accept_order(user: CanDecide, order_id: FormText = "") -> RedirectResponse:
    return back_to("/incoming-orders", lambda: IncomingOrderController().accept(user.user_id, order_id))


@router.post("/incoming-orders/reject")
def reject_order(user: CanDecide, order_id: FormText = "", reason: FormText = "") -> RedirectResponse:
    return back_to("/incoming-orders", lambda: IncomingOrderController().reject(user.user_id, order_id, reason))
