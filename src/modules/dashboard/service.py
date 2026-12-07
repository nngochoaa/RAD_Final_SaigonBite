"""Service - Dashboard: the public landing page and the health check."""

from __future__ import annotations

from typing import Dict

from modules.catalogue.crud import BrandRepository, HubRepository
from modules.ordering.crud import OrderRepository


class DashboardController:
    def get_landing(self) -> Dict:
        return {
            "hubs": HubRepository().find_all(),
            "brands": [b for b in BrandRepository().find_all() if not b["is_archived"]],
        }

    def get_health(self) -> Dict[str, int]:
        return {"hubs": len(HubRepository().find_all()), "orders": sum(OrderRepository().count_by_status().values())}
