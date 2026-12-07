"""Service - Reporting."""

from __future__ import annotations

from typing import Dict

from modules.catalogue.crud import HubRepository
from modules.delivery.crud import DeliveryRepository
from modules.ordering.crud import OrderRepository, PaymentRepository


class ManagementReportController:
    def __init__(self) -> None:
        self.orders = OrderRepository()
        self.hubs = HubRepository()
        self.payments = PaymentRepository()
        self.deliveries = DeliveryRepository()

    def get_skeleton_data(self) -> Dict:
        return {
            "orders_by_status": self.orders.count_by_status(),
            "hubs": self.hubs.find_all(),
            "refunds": self.payments.summarize_refunds(),
            "deliveries": self.deliveries.find_all(),
        }
