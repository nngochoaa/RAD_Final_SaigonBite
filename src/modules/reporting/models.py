"""Models - Reporting: entities and their business rules."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ItemRefund:
    refund_id: str
    order_item_id: str
    amount: float
    recorded_at: str
    reason: str
