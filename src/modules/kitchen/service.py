"""Service - Kitchen (prepare an order and mark it ready; keep the hub's dish availability up to date)."""

from __future__ import annotations

from itertools import groupby
from typing import Dict

from modules.catalogue.crud import HubMenuItemRepository, HubRepository
from modules.kitchen.crud import KitchenStaffRepository, StockIssueRepository
from modules.kitchen.models import StockIssue
from modules.ordering.crud import OrderRepository
from infrastructure.database.connection import UnitOfWork
from shared.common import DomainError, vn_now
from shared.enums import ItemAvailability, OrderStatus

from modules.delivery.service import assign_ready_order
from modules.ordering.service import load_order_for_staff, staff_queue


class OrderPreparationController:
    """UC3: Accepted -> Preparing -> Ready. An open stock issue pauses the order (A-04)."""

    def __init__(self) -> None:
        self.orders = OrderRepository()
        self.hubs = HubRepository()
        self.stock_issues = StockIssueRepository()
        self.hub_items = HubMenuItemRepository()

    def get_queue(self, staff_id: str) -> Dict:
        data = staff_queue(staff_id, [OrderStatus.ACCEPTED.value, OrderStatus.PREPARING.value])
        if data["staff"]:
            issues = {i["order_id"]: i for i in self.stock_issues.find_open(data["staff"]["hub_id"])}
            for order in data["orders"]:
                order["stock_issue"] = issues.get(order["order_id"])
                order["paused"] = order["stock_issue"] is not None
        data["columns"] = [
            (status, [o for o in data["orders"] if o["status"] == status])
            for status in (OrderStatus.ACCEPTED.value, OrderStatus.PREPARING.value)
        ]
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
            shipper = assign_ready_order(uow.conn, order_id)  # UC4 starts here: the order waits for this shipper
            hub = self.hubs.find_by_id(order.hub_id, uow.conn)
        handoff = f" Assigned to shipper {shipper}." if shipper else " No shipper is free yet."
        return (f"Order {order_id} is Ready for pickup.{handoff} "
                f"Hub workload is now {hub['active_workload']}/{hub['capacity_limit']}.")


    def report_stock_issue(self, staff_id: str, order_id: str, order_item_id: str, reason: str) -> str:
        """UC3 3.1 (FR-15, FR-16, A-04): pause the order for office review and mark the dish sold out."""
        with UnitOfWork() as uow:
            order = load_order_for_staff(uow.conn, staff_id, order_id)
            if order.status not in (OrderStatus.ACCEPTED, OrderStatus.PREPARING):
                raise DomainError(f"Order {order_id} is {order.status.value}; only accepted or preparing orders can be paused.")
            item = next((i for i in self.orders.find_items([order_id]).get(order_id, [])
                         if i["order_item_id"] == order_item_id), None)
            if item is None:
                raise DomainError(f"Choose an item of order {order_id}.")
            if any(i["order_item_id"] == order_item_id for i in self.stock_issues.find_open(order.hub_id)):
                raise DomainError(f'"{item["item_name_at_order"]}" is already waiting for office review.')
            now = vn_now()
            self.stock_issues.add(uow.conn, StockIssue.report(order_item_id, staff_id, reason, now))
            if item["hub_menu_item_id"]:  # stop new orders for the dish that ran out (FR-16)
                self.hub_items.set_availability(uow.conn, item["hub_menu_item_id"], ItemAvailability.UNAVAILABLE.value, now)
        return (f'Order {order_id} is paused: "{item["item_name_at_order"]}" ran out and the office will agree a '
                "replacement or cancellation with the customer. The dish is now sold out at your hub.")


class MenuAvailabilityController:
    """Supporting UC "Manage menu item availability at a hub" (FR-16): kitchen staff mark dishes at their own hub
    sold out or back in stock, so customers cannot order what has run out."""

    def __init__(self) -> None:
        self.hub_items = HubMenuItemRepository()

    def get_menu(self, staff_id: str) -> Dict:
        data = staff_queue(staff_id, [])
        if data["staff"]:
            dishes = self.hub_items.find_for_hub(data["staff"]["hub_id"])
            data["brands"] = [
                {"name": name, "dishes": items,
                 "available": sum(d["availability"] == ItemAvailability.AVAILABLE for d in items)}
                for name, items in ((n, list(g)) for n, g in groupby(dishes, key=lambda d: d["brand_name"]))
            ]
        return data

    def set_availability(self, staff_id: str, hub_menu_item_id: str, available: bool) -> str:
        staff = KitchenStaffRepository().find_by_id(staff_id)
        with UnitOfWork() as uow:
            dish = self.hub_items.find_by_id(hub_menu_item_id, uow.conn)
            if staff is None or dish is None or dish["hub_id"] != staff["hub_id"]:
                raise DomainError("That dish is not offered at your hub.")
            if available and dish["is_archived"]:
                raise DomainError(f'"{dish["name"]}" was archived by an administrator and cannot be sold.')
            status = ItemAvailability.AVAILABLE if available else ItemAvailability.UNAVAILABLE
            self.hub_items.set_availability(uow.conn, hub_menu_item_id, status.value, vn_now())
        return f'"{dish["name"]}" is now {"available" if available else "sold out"} at your hub.'
