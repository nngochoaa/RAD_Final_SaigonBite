"""Service - Delivery (UC4 Deliver an Order)."""

from __future__ import annotations

import sqlite3
from typing import Dict, Optional

from infrastructure.database.connection import UnitOfWork
from modules.delivery.crud import DeliveryRepository
from modules.delivery.models import Delivery
from modules.ordering.crud import OrderRepository, PaymentRepository
from modules.ordering.models import Order, Payment
from shared.common import DomainError, new_id, vn_now
from shared.enums import DeliveryStatus


def assign_ready_order(conn: sqlite3.Connection, order_id: str) -> Optional[str]:
    """Called in the kitchen's transaction when an order becomes Ready: hand it to a shipper (A-12).

    Returns the shipper's name, or None when there is no shipper (the order then waits at the hub).
    """
    deliveries = DeliveryRepository()
    shipper_id = deliveries.least_busy_shipper(conn)
    if shipper_id is None or deliveries.find_by_order(order_id, conn):
        return None
    deliveries.insert(conn, {"delivery_id": new_id("del"), "order_id": order_id, "shipper_id": shipper_id,
                             "status": DeliveryStatus.ASSIGNED.value, "contact_attempts": 0, "office_review_required": 0})
    row = conn.execute("SELECT full_name FROM shippers WHERE shipper_id = ?", (shipper_id,)).fetchone()
    return row["full_name"]


class DeliverOrderController:
    """UC4: confirm pickup, confirm delivery with the COD cash, or report a failed delivery."""

    def __init__(self) -> None:
        self.deliveries = DeliveryRepository()
        self.orders = OrderRepository()
        self.payments = PaymentRepository()

    def get_deliveries(self, shipper_id: str) -> Dict:
        return {"deliveries": self.deliveries.find_for_shipper(shipper_id)}

    def _load(self, conn, shipper_id: str, order_id: str):
        """A shipper may only act on deliveries assigned to them (NFR-02)."""
        row = self.deliveries.find_by_order(order_id, conn)
        if row is None or row["shipper_id"] != shipper_id:
            raise DomainError("That delivery is not assigned to you.")
        return Delivery(**row), Order(**self.orders.find_by_id(order_id, conn))

    def confirm_pickup(self, shipper_id: str, order_id: str) -> str:
        with UnitOfWork() as uow:
            delivery, order = self._load(uow.conn, shipper_id, order_id)
            delivery.record_pickup(vn_now())
            order.start_delivery()
            self.deliveries.save(uow.conn, delivery)
            self.orders.save_progress(uow.conn, order)
        return f"Order {order_id} picked up. It is now in delivery."

    def confirm_delivery(self, shipper_id: str, order_id: str, amount_collected: str = "", reason: str = "") -> str:
        with UnitOfWork() as uow:
            delivery, order = self._load(uow.conn, shipper_id, order_id)
            now = vn_now()
            delivery.record_delivery(now)
            order.mark_delivered(now)
            payment = Payment(**self.payments.find_by_order(order_id, uow.conn))
            payment.record_cod_collection(parse_amount(amount_collected, payment.amount_due), shipper_id, now, reason)
            self.deliveries.save(uow.conn, delivery)
            self.orders.save_progress(uow.conn, order)
            self.payments.save_collection(uow.conn, payment)
        if payment.office_review_required:
            return f"Order {order_id} delivered. The payment is on hold as a Discrepancy until the office reconciles the cash."
        return f"Order {order_id} delivered."

    def report_failure(self, shipper_id: str, order_id: str, reason: str, attempts: str) -> str:
        with UnitOfWork() as uow:
            delivery, order = self._load(uow.conn, shipper_id, order_id)
            delivery.record_failure(vn_now(), reason, parse_attempts(attempts))
            order.mark_failed()
            self.deliveries.save(uow.conn, delivery)
            self.orders.save_progress(uow.conn, order)
        return f"Delivery of order {order_id} reported as failed and sent to office review."


def parse_amount(text: str, default: float) -> float:
    """The cash field; empty means the full amount due (online orders send nothing)."""
    text = (text or "").replace(",", "").replace(".", "").strip()
    if not text:
        return default
    if not text.isdigit():
        raise DomainError("Enter the amount collected as a whole number of VND.")
    return float(text)


def parse_attempts(text: str) -> int:
    text = (text or "").strip()
    if not text.isdigit():
        raise DomainError("Enter how many times you tried to contact the customer.")
    return int(text)
