"""Models - Delivery: entities and their business rules."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from shared.enums import DeliveryStatus


@dataclass
class Shipper:
    shipper_id: str
    full_name: str
    phone_number: str


@dataclass
class Delivery:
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
