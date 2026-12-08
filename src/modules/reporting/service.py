"""Service - Reporting (UC6 Produce Management Reports; read-only)."""

from __future__ import annotations

from datetime import datetime
from typing import Dict, Optional

from modules.catalogue.crud import HubRepository
from modules.delivery.crud import DeliveryRepository
from modules.ordering.crud import OrderRepository, PaymentRepository
from modules.reporting.crud import ReportRepository
from modules.reporting.models import DeliveryPerformanceReport, SalesReport, validate_period

DB_TIME = "%Y-%m-%d %H:%M:%S"


class ManagementReportController:
    def __init__(self) -> None:
        self.orders = OrderRepository()
        self.hubs = HubRepository()
        self.payments = PaymentRepository()
        self.deliveries = DeliveryRepository()
        self.reports = ReportRepository()

    def get_skeleton_data(self) -> Dict:
        """Overview without a period: orders by status, hub workload (FR-28) and every delivery."""
        return {
            "orders_by_status": self.orders.count_by_status(),
            "hubs": self.hubs.find_all(),
            "refunds": self.payments.summarize_refunds(),
            "deliveries": self.deliveries.find_all(),
        }

    def generate_sales_report(self, start_date: str, end_date: str) -> SalesReport:
        validate_period(start_date, end_date)
        return SalesReport(start_date, end_date, self.reports.find_sales_lines(start_date, end_date))

    def generate_delivery_performance(self, start_date: str, end_date: str) -> DeliveryPerformanceReport:
        validate_period(start_date, end_date)
        rows = self.reports.find_finished_deliveries(start_date, end_date)
        for r in rows:
            done = r["status"] == "Delivered" and r["picked_up_at"] and r["delivered_at"]
            r["minutes"] = round(_minutes(r["picked_up_at"], r["delivered_at"])) if done else None
        minutes = [r["minutes"] for r in rows if r["minutes"] is not None]
        return DeliveryPerformanceReport(
            start_date, end_date,
            delivered=sum(r["status"] == "Delivered" for r in rows),
            failed=sum(r["status"] == "Failed" for r in rows),
            average_minutes=round(sum(minutes) / len(minutes), 1) if minutes else None,
            rows=rows,
        )

    def get_page_data(self, start_date: Optional[str] = None, end_date: Optional[str] = None) -> Dict:
        """The overview, plus the sales and delivery performance reports when a period was entered."""
        data = self.get_skeleton_data()
        if start_date or end_date:
            data["sales"] = self.generate_sales_report(start_date or "", end_date or "")
            data["performance"] = self.generate_delivery_performance(start_date, end_date)
        return data


def _minutes(start: str, end: str) -> float:
    return (datetime.strptime(end, DB_TIME) - datetime.strptime(start, DB_TIME)).total_seconds() / 60
