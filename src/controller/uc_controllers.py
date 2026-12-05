"""Application controllers for SaigonBite (4-layer skeleton)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from dataaccess import (
    BrandRepository,
    DeliveryRepository,
    HubMenuItemRepository,
    HubRepository,
    MenuItemRepository,
    OrderRepository,
    PaymentRepository,
    StockIssueRepository,
    VoucherRepository,
)


@dataclass(frozen=True)
class UseCaseCardDTO:
    code: str
    title: str
    subsystem: str
    owner: str
    route: str
    controller_name: str
    summary: str


class DashboardController:
    def __init__(self) -> None:
        self.hubs = HubRepository()
        self.orders = OrderRepository()
        self.brands = BrandRepository()
        self.menu_items = MenuItemRepository()
        self.hub_items = HubMenuItemRepository()
        self.payments = PaymentRepository()

    def get_overview(self) -> Dict:
        hubs = self.hubs.find_all()
        brands = self.brands.find_all()
        menu_items = self.menu_items.find_all()
        orders_by_status = self.orders.count_by_status()
        recent_orders = self.orders.find_recent(limit=15)
        refunds = self.payments.summarize_refunds()
        return {
            "hub_count": len(hubs),
            "brand_count": len([b for b in brands if not b["is_archived"]]),
            "menu_item_count": len([m for m in menu_items if not m["is_archived"]]),
            "available_offerings": self.hub_items.count_available(),
            "total_orders": sum(orders_by_status.values()),
            "orders_by_status": orders_by_status,
            "recent_orders": recent_orders,
            "refunds": refunds,
            "use_cases": [
                UseCaseCardDTO(
                    code="UC1",
                    title="Place an Order",
                    subsystem="Ordering",
                    owner="Đinh Ngọc Hoa (524K0031)",
                    route="/uc1",
                    controller_name="PlaceOrderController",
                    summary="Select Hub, browse available items, apply Voucher, choose payment & submit Order.",
                ),
                UseCaseCardDTO(
                    code="UC2",
                    title="Confirm or Reject an Incoming Order",
                    subsystem="Ordering",
                    owner="Phi (524K0008)",
                    route="/uc2",
                    controller_name="IncomingOrderController",
                    summary="Review Pending queue at Hub, accept or reject with reason & trigger online refund.",
                ),
                UseCaseCardDTO(
                    code="UC3",
                    title="Prepare an Order and Mark It Ready",
                    subsystem="Kitchen",
                    owner="Phi (524K0008)",
                    route="/uc3",
                    controller_name="OrderPreparationController",
                    summary="Transition Accepted -> Preparing -> Ready; report StockIssue to pause preparation.",
                ),
                UseCaseCardDTO(
                    code="UC4",
                    title="Deliver an Order",
                    subsystem="Delivery",
                    owner="Đinh Ngọc Hoa (524K0031)",
                    route="/uc4",
                    controller_name="DeliverOrderController",
                    summary="Confirm pickup, collect COD / flag discrepancy, mark Delivered or Failed.",
                ),
                UseCaseCardDTO(
                    code="UC5",
                    title="Manage Brands and Menu Items",
                    subsystem="Catalogue",
                    owner="Trần Hoàng Khải (523V0003)",
                    route="/uc5",
                    controller_name="CatalogueManagementController",
                    summary="CRUD / archive Brands & MenuItems, and assign HubMenuItem availability.",
                ),
                UseCaseCardDTO(
                    code="UC6",
                    title="Produce Management Reports",
                    subsystem="Reporting",
                    owner="Trần Hoàng Khải (523V0003)",
                    route="/uc6",
                    controller_name="ManagementReportController",
                    summary="Read-only Sales (net of discounts & refunds), Hub Workload, and Delivery Performance.",
                ),
            ],
        }


class PlaceOrderController:
    def __init__(self) -> None:
        self.hubs = HubRepository()
        self.vouchers = VoucherRepository()
        self.menu_items = MenuItemRepository()

    def get_skeleton_data(self) -> Dict:
        return {
            "hubs": self.hubs.find_all(),
            "vouchers": self.vouchers.find_active(),
            "menu_items": [m for m in self.menu_items.find_all() if not m["is_archived"]],
        }


class IncomingOrderController:
    def __init__(self) -> None:
        self.orders = OrderRepository()
        self.hubs = HubRepository()

    def get_skeleton_data(self) -> Dict:
        recent = self.orders.find_recent(limit=50)
        return {
            "pending_orders": [o for o in recent if o["status"] == "Pending"],
            "hubs": self.hubs.find_all(),
        }


class OrderPreparationController:
    def __init__(self) -> None:
        self.orders = OrderRepository()
        self.stock_issues = StockIssueRepository()

    def get_skeleton_data(self) -> Dict:
        recent = self.orders.find_recent(limit=50)
        return {
            "active_orders": [o for o in recent if o["status"] in ("Accepted", "Preparing")],
            "open_stock_issues": self.stock_issues.find_open(),
        }


class DeliverOrderController:
    def __init__(self) -> None:
        self.deliveries = DeliveryRepository()

    def get_skeleton_data(self) -> Dict:
        return {"deliveries": self.deliveries.find_all()}


class CatalogueManagementController:
    def __init__(self) -> None:
        self.brands = BrandRepository()
        self.menu_items = MenuItemRepository()
        self.hubs = HubRepository()

    def get_skeleton_data(self) -> Dict:
        return {
            "brands": self.brands.find_all(),
            "menu_items": self.menu_items.find_all(),
            "hubs": self.hubs.find_all(),
        }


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
