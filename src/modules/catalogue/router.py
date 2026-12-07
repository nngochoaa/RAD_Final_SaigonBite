"""HTTP edge - Catalogue: brands, menu items and hub menus."""

from __future__ import annotations

from typing import Annotated, Dict

from fastapi import APIRouter, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse

from infrastructure.web.response import back_to, notice
from modules.catalogue.service import CatalogueManagementController as Catalogue
from modules.catalogue.views import CatalogueManagementView

router = APIRouter(prefix="/catalogue", tags=["catalogue"])
FormText = Annotated[str, Form()]
PAGE = "/catalogue"


@router.get("", response_class=HTMLResponse)
def catalogue_page(flash: Annotated[Dict[str, str], Depends(notice)]) -> str:
    return CatalogueManagementView().render(Catalogue().get_data(), flash)


@router.post("/brand/save")
def save_brand(brand_id: FormText = "", name: FormText = "") -> RedirectResponse:
    return back_to(PAGE, lambda: Catalogue().save_brand(brand_id, name))


@router.post("/brand/delete")
def delete_brand(brand_id: FormText = "") -> RedirectResponse:
    return back_to(PAGE, lambda: Catalogue().delete_brand(brand_id))


@router.post("/item/save")
def save_menu_item(
    menu_item_id: FormText = "", brand_id: FormText = "", name: FormText = "",
    description: FormText = "", base_price: FormText = "",
) -> RedirectResponse:
    # base_price stays text: schemas.parse_price turns bad input into a friendly message instead of a 422.
    return back_to(PAGE, lambda: Catalogue().save_menu_item(menu_item_id, brand_id, name, description, base_price))


@router.post("/item/delete")
def delete_menu_item(menu_item_id: FormText = "") -> RedirectResponse:
    return back_to(PAGE, lambda: Catalogue().delete_menu_item(menu_item_id))


@router.post("/hub-item/assign")
def assign_to_hub(hub_id: FormText = "", menu_item_id: FormText = "") -> RedirectResponse:
    return back_to(PAGE, lambda: Catalogue().assign_to_hub(hub_id, menu_item_id))


@router.post("/hub-item/unassign")
def unassign_from_hub(hub_id: FormText = "", menu_item_id: FormText = "") -> RedirectResponse:
    return back_to(PAGE, lambda: Catalogue().unassign_from_hub(hub_id, menu_item_id))
