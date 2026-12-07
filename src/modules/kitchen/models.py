"""Models - Kitchen: entities and their business rules."""

from __future__ import annotations

from dataclasses import dataclass

from shared.enums import ReviewStatus


@dataclass
class KitchenStaff:
    staff_id: str
    hub_id: str
    full_name: str


@dataclass
class StockIssue:
    issue_id: str
    order_item_id: str
    reported_by_staff_id: str
    reason: str
    reported_at: str
    review_status: ReviewStatus = ReviewStatus.OPEN

    def is_open(self) -> bool:
        return self.review_status == ReviewStatus.OPEN
