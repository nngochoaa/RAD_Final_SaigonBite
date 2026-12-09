"""HTTP edge - Kitchen: preparation board, start preparation, mark ready, report a stock issue; dish availability."""

from __future__ import annotations

from typing import Annotated, Dict

from fastapi import APIRouter, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse

from infrastructure.web.response import back_to, notice
from modules.auth.dependencies import require
from modules.auth.models import SignedInUser, UseCase
from modules.kitchen.service import MenuAvailabilityController, OrderPreparationController
from modules.kitchen.views import MenuAvailabilityView, OrderPreparationView

router = APIRouter(tags=["kitchen"])
FormText = Annotated[str, Form()]
CanView = Annotated[SignedInUser, Depends(require(UseCase.PREPARE_ORDER, "Order", "R"))]
CanUpdate = Annotated[SignedInUser, Depends(require(UseCase.PREPARE_ORDER, "Order", "U"))]
CanFlagItem = Annotated[SignedInUser, Depends(require(UseCase.PREPARE_ORDER, "OrderItem", "U"))]  # CRUD Check: FR-15
CanViewMenu = Annotated[SignedInUser, Depends(require(UseCase.MANAGE_AVAILABILITY, "MenuItem", "R"))]
CanToggleMenu = Annotated[SignedInUser, Depends(require(UseCase.MANAGE_AVAILABILITY, "MenuItem", "U"))]


@router.get("/kitchen", response_class=HTMLResponse)
def kitchen_page(user: CanView, flash: Annotated[Dict[str, str], Depends(notice)]) -> str:
    return OrderPreparationView().render(user, OrderPreparationController().get_queue(user.user_id), flash)


@router.post("/kitchen/start")
def start_preparation(user: CanUpdate, order_id: FormText = "") -> RedirectResponse:
    return back_to("/kitchen", lambda: OrderPreparationController().start_preparation(user.user_id, order_id))


@router.post("/kitchen/ready")
def mark_ready(user: CanUpdate, order_id: FormText = "") -> RedirectResponse:
    return back_to("/kitchen", lambda: OrderPreparationController().mark_ready(user.user_id, order_id))


@router.post("/kitchen/stock-issue")
def report_stock_issue(user: CanFlagItem, order_id: FormText = "", order_item_id: FormText = "",
                       reason: FormText = "") -> RedirectResponse:
    return back_to("/kitchen", lambda: OrderPreparationController().report_stock_issue(
        user.user_id, order_id, order_item_id, reason))


@router.get("/kitchen/menu", response_class=HTMLResponse)
def menu_availability_page(user: CanViewMenu, flash: Annotated[Dict[str, str], Depends(notice)]) -> str:
    return MenuAvailabilityView().render(user, MenuAvailabilityController().get_menu(user.user_id), flash)


@router.post("/kitchen/menu/availability")
def set_availability(user: CanToggleMenu, hub_menu_item_id: FormText = "", available: FormText = "") -> RedirectResponse:
    return back_to("/kitchen/menu",
                   lambda: MenuAvailabilityController().set_availability(user.user_id, hub_menu_item_id, available == "1"))
