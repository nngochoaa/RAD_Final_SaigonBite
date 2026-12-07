"""Service - Catalogue (manage brands, menu items and hub offerings)."""

from __future__ import annotations

from typing import Dict

from modules.catalogue.crud import BrandRepository, HubMenuItemRepository, HubRepository, MenuItemRepository
from infrastructure.database.connection import UnitOfWork
from modules.catalogue.models import Brand, MenuItem
from shared.common import DomainError, new_id, vn_now
from modules.catalogue.schemas import parse_price


class CatalogueManagementController:
    """UC5: CRUD brands and shared menu items; delete only when never referenced, otherwise archive (A-08)."""

    def __init__(self) -> None:
        self.brands = BrandRepository()
        self.menu_items = MenuItemRepository()
        self.hubs = HubRepository()
        self.hub_items = HubMenuItemRepository()

    def get_data(self) -> Dict:
        return {
            "brands": self.brands.find_all(),
            "menu_items": self.menu_items.find_all(),
            "hubs": self.hubs.find_all(),
            "assignments": {(a["hub_id"], a["menu_item_id"]): a["availability"] for a in self.hub_items.find_all()},
        }

    def save_brand(self, brand_id: str, name: str) -> str:
        brand = Brand(brand_id or new_id("brand"), name.strip())
        brand.validate()
        with UnitOfWork() as uow:
            if brand_id and self.brands.find_by_id(brand_id, uow.conn) is None:
                raise DomainError("Brand not found.")
            if self.brands.name_taken(brand.name, brand.brand_id, uow.conn):
                raise DomainError(f'A brand named "{brand.name}" already exists.')
            if brand_id:
                self.brands.update(uow.conn, brand.brand_id, brand.name)
            else:
                self.brands.insert(uow.conn, brand.brand_id, brand.name)
        return f'Brand "{brand.name}" saved.'

    def delete_brand(self, brand_id: str) -> str:
        with UnitOfWork() as uow:
            brand = self.brands.find_by_id(brand_id, uow.conn)
            if brand is None:
                raise DomainError("Brand not found.")
            if self.brands.has_dependents(brand_id, uow.conn):
                self.brands.archive(uow.conn, brand_id)
                self.hub_items.deactivate_brand(uow.conn, brand_id, vn_now())
                return f'Brand "{brand["name"]}" is used by past orders or vouchers, so it was archived instead of deleted.'
            self.brands.delete(uow.conn, brand_id)
        return f'Brand "{brand["name"]}" deleted.'

    def save_menu_item(self, menu_item_id: str, brand_id: str, name: str, description: str, base_price: str) -> str:
        item = MenuItem(menu_item_id or new_id("item"), brand_id, name.strip(), description.strip(), parse_price(base_price))
        item.validate()
        with UnitOfWork() as uow:
            brand = self.brands.find_by_id(brand_id, uow.conn)
            if brand is None:
                raise DomainError("Choose a valid brand.")
            if brand["is_archived"]:
                raise DomainError(f'Brand "{brand["name"]}" is archived; items cannot be added to it.')
            if menu_item_id and self.menu_items.find_by_id(menu_item_id, uow.conn) is None:
                raise DomainError("Menu item not found.")
            if self.menu_items.name_taken(brand_id, item.name, item.menu_item_id, uow.conn):
                raise DomainError(f'"{item.name}" already exists for this brand.')
            values = vars(item)
            if menu_item_id:
                self.menu_items.update(uow.conn, values)
            else:
                self.menu_items.insert(uow.conn, values)
        return f'Menu item "{item.name}" saved.'

    def delete_menu_item(self, menu_item_id: str) -> str:
        with UnitOfWork() as uow:
            item = self.menu_items.find_by_id(menu_item_id, uow.conn)
            if item is None:
                raise DomainError("Menu item not found.")
            if self.menu_items.has_order_history(menu_item_id, uow.conn):
                self.menu_items.archive(uow.conn, menu_item_id)
                self.hub_items.deactivate_item(uow.conn, menu_item_id, vn_now())
                return f'"{item["name"]}" appears on past orders, so it was archived instead of deleted.'
            self.menu_items.delete(uow.conn, menu_item_id)
        return f'"{item["name"]}" deleted.'

    def assign_to_hub(self, hub_id: str, menu_item_id: str) -> str:
        with UnitOfWork() as uow:
            item = self.menu_items.find_by_id(menu_item_id, uow.conn)
            hub = self.hubs.find_by_id(hub_id, uow.conn)
            if item is None or hub is None:
                raise DomainError("Hub or menu item not found.")
            if item["is_archived"]:
                raise DomainError("Archived items cannot be offered at a hub.")
            self.hub_items.assign(uow.conn, new_id("hmi"), hub_id, menu_item_id, vn_now())
        return f'"{item["name"]}" is now offered at {hub["name"]}.'

    def unassign_from_hub(self, hub_id: str, menu_item_id: str) -> str:
        with UnitOfWork() as uow:
            self.hub_items.unassign(uow.conn, hub_id, menu_item_id)
        return "Item removed from the hub menu."
