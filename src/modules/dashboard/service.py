"""Service - Dashboard: the public landing page and the health check."""

from __future__ import annotations

from typing import Dict

from modules.catalogue.crud import BrandRepository, HubRepository, MenuItemRepository
from modules.ordering.crud import OrderRepository


class DashboardController:
    def get_landing(self) -> Dict:
        brands = [b for b in BrandRepository().find_all() if not b["is_archived"]]
        active = {b["brand_id"] for b in brands}
        return {
            "hubs": HubRepository().find_all(),
            "brands": brands,
            "dishes": [m for m in MenuItemRepository().find_all() if not m["is_archived"] and m["brand_id"] in active],
        }

    def get_health(self) -> Dict[str, int]:
        return {"hubs": len(HubRepository().find_all()), "orders": sum(OrderRepository().count_by_status().values())}
