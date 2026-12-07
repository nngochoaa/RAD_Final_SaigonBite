"""HTTP edge - Kitchen: preparation queue, start preparation, mark ready."""

from __future__ import annotations

from typing import Annotated, Dict

from fastapi import APIRouter, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse

from infrastructure.web.response import back_to, notice
from modules.auth.dependencies import require
from modules.auth.models import SignedInUser, UseCase
from modules.kitchen.service import OrderPreparationController
from modules.kitchen.views import OrderPreparationView

router = APIRouter(tags=["kitchen"])
FormText = Annotated[str, Form()]
CanView = Annotated[SignedInUser, Depends(require(UseCase.PREPARE_ORDER, "Order", "R"))]
CanUpdate = Annotated[SignedInUser, Depends(require(UseCase.PREPARE_ORDER, "Order", "U"))]


@router.get("/kitchen", response_class=HTMLResponse)
def kitchen_page(user: CanView, flash: Annotated[Dict[str, str], Depends(notice)]) -> str:
    return OrderPreparationView().render(user, OrderPreparationController().get_queue(user.user_id), flash)


@router.post("/kitchen/start")
def start_preparation(user: CanUpdate, order_id: FormText = "") -> RedirectResponse:
    return back_to("/kitchen", lambda: OrderPreparationController().start_preparation(user.user_id, order_id))


@router.post("/kitchen/ready")
def mark_ready(user: CanUpdate, order_id: FormText = "") -> RedirectResponse:
    return back_to("/kitchen", lambda: OrderPreparationController().mark_ready(user.user_id, order_id))
