"""Service - Delivery."""

from __future__ import annotations

from typing import Dict

from modules.delivery.crud import DeliveryRepository


class DeliverOrderController:
    def __init__(self) -> None:
        self.deliveries = DeliveryRepository()

    def get_skeleton_data(self) -> Dict:
        return {"deliveries": self.deliveries.find_all()}
