"""Service - Dashboard."""

from __future__ import annotations

from typing import Dict

from modules.catalogue.crud import BrandRepository, HubMenuItemRepository, HubRepository, MenuItemRepository
from modules.ordering.crud import OrderRepository, PaymentRepository
from modules.dashboard.schemas import UseCaseCardDTO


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
                    title="Place an Order",
                    subsystem="Ordering",
                    route="/place-order",
                    controller_name="PlaceOrderController",
                    summary="Select Hub, browse available items, apply Voucher, choose payment & submit Order.",
                ),
                UseCaseCardDTO(
                    title="Confirm or Reject an Incoming Order",
                    subsystem="Ordering",
                    route="/incoming-orders",
                    controller_name="IncomingOrderController",
                    summary="Review Pending queue at Hub, accept or reject with reason & trigger online refund.",
                ),
                UseCaseCardDTO(
                    title="Prepare an Order and Mark It Ready",
                    subsystem="Kitchen",
                    route="/kitchen",
                    controller_name="OrderPreparationController",
                    summary="Transition Accepted -> Preparing -> Ready; report StockIssue to pause preparation.",
                ),
                UseCaseCardDTO(
                    title="Deliver an Order",
                    subsystem="Delivery",
                    route="/deliveries",
                    controller_name="DeliverOrderController",
                    summary="Confirm pickup, collect COD / flag discrepancy, mark Delivered or Failed.",
                ),
                UseCaseCardDTO(
                    title="Manage Brands and Menu Items",
                    subsystem="Catalogue",
                    route="/catalogue",
                    controller_name="CatalogueManagementController",
                    summary="CRUD / archive Brands & MenuItems, and assign HubMenuItem availability.",
                ),
                UseCaseCardDTO(
                    title="Produce Management Reports",
                    subsystem="Reporting",
                    route="/reports",
                    controller_name="ManagementReportController",
                    summary="Read-only Sales (net of discounts & refunds), Hub Workload, and Delivery Performance.",
                ),
            ],
        }
