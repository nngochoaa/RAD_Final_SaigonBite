"""Models - Reporting: entities and their business rules."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional

from shared.common import DomainError


@dataclass
class ItemRefund:
    refund_id: str
    order_item_id: str
    amount: float
    recorded_at: str
    reason: str


def validate_period(start_date: str, end_date: str) -> None:
    """Dates are Vietnam calendar days, YYYY-MM-DD, both included (FR-26)."""
    if not start_date or not end_date:
        raise DomainError("Enter a start date and an end date.")
    try:
        start, end = (datetime.strptime(d, "%Y-%m-%d") for d in (start_date, end_date))
    except ValueError:
        raise DomainError("Dates must look like 2026-12-31.") from None
    if start > end:
        raise DomainError("The start date cannot be later than the end date.")


@dataclass
class SalesReport:
    """FR-25-FR-27, A-09: Delivered and Paid orders only; item sales minus voucher discounts and item refunds.
    Delivery fees and surcharges are not sales."""

    start_date: str
    end_date: str
    lines: List[Dict] = field(default_factory=list)  # one row per delivery day and item

    def _sum(self, key: str) -> float:
        return sum(line[key] for line in self.lines)

    @property
    def gross_sales(self) -> float:
        return self._sum("gross_sales")

    @property
    def discounts(self) -> float:
        return self._sum("discounts")

    @property
    def refunds(self) -> float:
        return self._sum("refunds")

    @property
    def net_sales(self) -> float:
        return self.gross_sales - self.discounts - self.refunds

    @property
    def orders(self) -> int:
        return len({order for line in self.lines for order in line["order_ids"]})

    def by_day(self) -> List[Dict]:
        days: Dict[str, Dict] = {}
        for line in self.lines:
            day = days.setdefault(line["day"], {"day": line["day"], "quantity": 0, "net_sales": 0.0})
            day["quantity"] += line["quantity"]
            day["net_sales"] += line["net_sales"]
        return list(days.values())


@dataclass
class DeliveryPerformanceReport:
    """FR-29: deliveries finished in the period and the average minutes from pickup to delivery."""

    start_date: str
    end_date: str
    delivered: int
    failed: int
    average_minutes: Optional[float]
    rows: List[Dict] = field(default_factory=list)
