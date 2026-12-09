"""Models - Kitchen: entities and their business rules."""

from __future__ import annotations

from dataclasses import dataclass

from shared.common import DomainError, new_id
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

    @classmethod
    def report(cls, order_item_id: str, staff_id: str, reason: str, now: str) -> "StockIssue":
        """UC3 3.1, FR-15, A-04: an item ran out after acceptance; the order waits for office review."""
        if not reason.strip():
            raise DomainError("Say what ran out, so the office can agree a replacement with the customer.")
        return cls(new_id("si"), order_item_id, staff_id, reason.strip(), now)

    def is_open(self) -> bool:
        return self.review_status == ReviewStatus.OPEN
