"""HTTP edge - Catalogue: brands, menu items and hub menus."""

from __future__ import annotations

from typing import Annotated, Dict, Optional

from fastapi import APIRouter, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse

from infrastructure.web.response import back_to, notice
from modules.auth.dependencies import authorize, current_user, require
from modules.auth.models import SignedInUser, UseCase
from modules.catalogue.service import CatalogueManagementController as Catalogue
from modules.catalogue.views import CatalogueManagementView

router = APIRouter(prefix="/catalogue", tags=["catalogue"])
FormText = Annotated[str, Form()]
PAGE = "/catalogue"
UC = UseCase.MANAGE_CATALOGUE
CanView = Annotated[SignedInUser, Depends(require(UC, "Brand", "R"))]
User = Annotated[Optional[SignedInUser], Depends(current_user)]  # for actions whose operation depends on the form


@router.get("", response_class=HTMLResponse)
def catalogue_page(user: CanView, flash: Annotated[Dict[str, str], Depends(notice)]) -> str:
    return CatalogueManagementView().render(user, Catalogue().get_data(), flash)


@router.post("/brand/save")
def save_brand(user: User, brand_id: FormText = "", name: FormText = "") -> RedirectResponse:
    authorize(user, UC, "Brand", "U" if brand_id else "C")
    return back_to(PAGE, lambda: Catalogue().save_brand(brand_id, name))


@router.post("/brand/delete")
def delete_brand(user: User, brand_id: FormText = "") -> RedirectResponse:
    authorize(user, UC, "Brand", "D")
    return back_to(PAGE, lambda: Catalogue().delete_brand(brand_id))


@router.post("/item/save")
def save_menu_item(
    user: User, menu_item_id: FormText = "", brand_id: FormText = "", name: FormText = "",
    description: FormText = "", base_price: FormText = "",
) -> RedirectResponse:
    authorize(user, UC, "MenuItem", "U" if menu_item_id else "C")
    # base_price stays text: schemas.parse_price turns bad input into a friendly message instead of a 422.
    return back_to(PAGE, lambda: Catalogue().save_menu_item(menu_item_id, brand_id, name, description, base_price))


@router.post("/item/delete")
def delete_menu_item(user: User, menu_item_id: FormText = "") -> RedirectResponse:
    authorize(user, UC, "MenuItem", "D")
    return back_to(PAGE, lambda: Catalogue().delete_menu_item(menu_item_id))


@router.post("/hub-item/assign")
def assign_to_hub(user: User, hub_id: FormText = "", menu_item_id: FormText = "") -> RedirectResponse:
    authorize(user, UC, "MenuItem", "C")  # adds a HubMenuItem; the sheet's row is "MenuItem (HubMenuItem)"
    return back_to(PAGE, lambda: Catalogue().assign_to_hub(hub_id, menu_item_id))


@router.post("/hub-item/unassign")
def unassign_from_hub(user: User, hub_id: FormText = "", menu_item_id: FormText = "") -> RedirectResponse:
    authorize(user, UC, "MenuItem", "D")
    return back_to(PAGE, lambda: Catalogue().unassign_from_hub(hub_id, menu_item_id))
