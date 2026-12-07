"""HTTP edge - Kitchen: preparation queue, start preparation, mark ready."""

from __future__ import annotations

from typing import Annotated, Dict

from fastapi import APIRouter, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse

from infrastructure.web.response import back_to, notice
from modules.kitchen.service import OrderPreparationController
from modules.kitchen.views import OrderPreparationView

router = APIRouter(tags=["kitchen"])
FormText = Annotated[str, Form()]


@router.get("/kitchen", response_class=HTMLResponse)
def kitchen_page(flash: Annotated[Dict[str, str], Depends(notice)], staff_id: str = "") -> str:
    return OrderPreparationView().render(OrderPreparationController().get_queue(staff_id), flash)


@router.post("/kitchen/start")
def start_preparation(staff_id: FormText = "", order_id: FormText = "") -> RedirectResponse:
    return back_to("/kitchen", lambda: OrderPreparationController().start_preparation(staff_id, order_id), staff_id)


@router.post("/kitchen/ready")
def mark_ready(staff_id: FormText = "", order_id: FormText = "") -> RedirectResponse:
    return back_to("/kitchen", lambda: OrderPreparationController().mark_ready(staff_id, order_id), staff_id)
