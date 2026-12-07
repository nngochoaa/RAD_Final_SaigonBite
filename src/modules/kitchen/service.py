"""Service - Kitchen (prepare an order and mark it ready)."""

from __future__ import annotations

from typing import Dict

from modules.catalogue.crud import HubRepository
from modules.kitchen.crud import StockIssueRepository
from modules.ordering.crud import OrderRepository
from infrastructure.database.connection import UnitOfWork
from shared.common import vn_now
from shared.enums import OrderStatus

from modules.ordering.service import load_order_for_staff, staff_queue


class OrderPreparationController:
    """UC3: Accepted -> Preparing -> Ready. An open stock issue pauses the order (A-04)."""

    def __init__(self) -> None:
        self.orders = OrderRepository()
        self.hubs = HubRepository()
        self.stock_issues = StockIssueRepository()

    def get_queue(self, staff_id: str) -> Dict:
        data = staff_queue(staff_id, [OrderStatus.ACCEPTED.value, OrderStatus.PREPARING.value])
        data["open_stock_issues"] = []
        if data["staff"]:
            hub_id = data["staff"]["hub_id"]
            paused = self.stock_issues.paused_order_ids(hub_id)
            for order in data["orders"]:
                order["paused"] = order["order_id"] in paused
            data["open_stock_issues"] = self.stock_issues.find_open(hub_id)
        return data

    def start_preparation(self, staff_id: str, order_id: str) -> str:
        with UnitOfWork() as uow:
            order = load_order_for_staff(uow.conn, staff_id, order_id)
            order.start_preparation(vn_now(), self.stock_issues.has_open_issue(order_id, uow.conn))
            self.orders.save_progress(uow.conn, order)
        return f"Order {order_id} is now Preparing."

    def mark_ready(self, staff_id: str, order_id: str) -> str:
        with UnitOfWork() as uow:
            order = load_order_for_staff(uow.conn, staff_id, order_id)
            order.mark_ready(vn_now(), self.stock_issues.has_open_issue(order_id, uow.conn))
            self.orders.save_progress(uow.conn, order)
            hub = self.hubs.find_by_id(order.hub_id, uow.conn)
        return f"Order {order_id} is Ready for pickup. Hub workload is now {hub['active_workload']}/{hub['capacity_limit']}."
