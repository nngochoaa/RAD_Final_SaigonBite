"""Models - Delivery: entities and their business rules."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from shared.common import DomainError
from shared.enums import DeliveryStatus


@dataclass
class Shipper:
    shipper_id: str
    full_name: str
    phone_number: str


@dataclass
class Delivery:
    """UC4: Assigned -> InDelivery (pickup) -> Delivered or Failed."""

    delivery_id: str
    order_id: str
    shipper_id: str
    status: DeliveryStatus
    picked_up_at: Optional[str] = None
    delivered_at: Optional[str] = None
    failed_at: Optional[str] = None
    failure_reason: Optional[str] = None
    contact_attempts: int = 0
    office_review_required: bool = False

    def __post_init__(self) -> None:
        self.status = DeliveryStatus(self.status)
        self.office_review_required = bool(self.office_review_required)

    def record_pickup(self, now: str) -> None:
        if self.status != DeliveryStatus.ASSIGNED:
            raise DomainError(f"Delivery {self.delivery_id} is {self.status.value}; only an assigned order can be picked up.")
        self.status, self.picked_up_at = DeliveryStatus.IN_DELIVERY, now  # FR-17

    def record_delivery(self, now: str) -> None:
        self._ensure_in_delivery()
        self.status, self.delivered_at = DeliveryStatus.DELIVERED, now  # FR-18

    def record_failure(self, now: str, reason: str, attempts: int) -> None:
        self._ensure_in_delivery()
        if not reason.strip() or attempts < 1:
            raise DomainError("A failure reason and at least one contact attempt are required.")  # FR-21, A-05
        self.status, self.failed_at = DeliveryStatus.FAILED, now
        self.failure_reason, self.contact_attempts = reason.strip(), attempts
        self.office_review_required = True  # A-05: the office decides what happens next

    def _ensure_in_delivery(self) -> None:
        if self.status != DeliveryStatus.IN_DELIVERY:
            raise DomainError(f"Delivery {self.delivery_id} is {self.status.value}; confirm the pickup first.")
