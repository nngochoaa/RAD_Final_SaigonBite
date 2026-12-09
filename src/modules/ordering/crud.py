"""CRUD (data access, no business rules) - Ordering subsystem (customers, orders, vouchers, payments)."""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Optional, Sequence, Tuple

from infrastructure.database.connection import insert_row, query_all, query_one

Conn = Optional[sqlite3.Connection]


class CustomerRepository:
    def find_by_id(self, customer_id: str, conn: Conn = None) -> Optional[Dict]:
        return query_one(
            """
            SELECT c.customer_id, c.full_name, c.preferred_language, c.customer_type, lc.phone_number
            FROM customers c LEFT JOIN local_customers lc ON lc.customer_id = c.customer_id
            WHERE c.customer_id = ?
            """,
            (customer_id,),
            conn,
        )

    def add_address(self, conn: sqlite3.Connection, address: Dict) -> None:
        insert_row(conn, "delivery_addresses", address)

    def find_addresses(self, customer_id: str, conn: Conn = None) -> List[Dict]:
        return query_all(
            "SELECT * FROM delivery_addresses WHERE customer_id = ? ORDER BY is_default DESC, full_address",
            (customer_id,),
            conn,
        )


_ORDER_LIST_SQL = """
    SELECT o.*, c.full_name AS customer_name, c.customer_type, c.preferred_language, h.name AS hub_name,
           p.method AS payment_method, p.status AS payment_status
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    JOIN hubs h ON h.hub_id = o.hub_id
    LEFT JOIN payments p ON p.order_id = o.order_id
"""
_ORDER_COLUMNS = (
    "order_id, customer_id, hub_id, voucher_id, delivery_address_id, status, placed_at, delivery_address, "
    "delivery_contact, distance_km, item_subtotal, delivery_fee, surcharge, voucher_discount, total_amount, "
    "accepted_at, preparation_started_at, ready_at, delivered_at, rejection_reason"
)


class OrderRepository:
    def count_by_status(self) -> Dict[str, int]:
        rows = query_all("SELECT status, COUNT(*) AS total FROM orders GROUP BY status ORDER BY status")
        return {row["status"]: int(row["total"]) for row in rows}

    def count_for_hub(self, hub_id: str) -> Dict[str, int]:
        rows = query_all("SELECT status, COUNT(*) AS total FROM orders WHERE hub_id = ? GROUP BY status", (hub_id,))
        return {row["status"]: int(row["total"]) for row in rows}

    def find_by_hub_and_status(self, hub_id: str, statuses: Sequence[str]) -> List[Dict]:
        marks = ", ".join("?" * len(statuses))
        return query_all(
            _ORDER_LIST_SQL + f" WHERE o.hub_id = ? AND o.status IN ({marks}) ORDER BY o.placed_at",
            (hub_id, *statuses),
        )

    def find_items(self, order_ids: Sequence[str]) -> Dict[str, List[Dict]]:
        """Order items grouped by order_id."""
        if not order_ids:
            return {}
        marks = ", ".join("?" * len(order_ids))
        rows = query_all(
            f"""
            SELECT oi.*, hmi.availability FROM order_items oi
            LEFT JOIN hub_menu_items hmi ON hmi.hub_menu_item_id = oi.hub_menu_item_id
            WHERE oi.order_id IN ({marks}) ORDER BY oi.order_item_id
            """,
            tuple(order_ids),
        )
        grouped: Dict[str, List[Dict]] = {}
        for row in rows:
            grouped.setdefault(row["order_id"], []).append(row)
        return grouped

    def find_by_id(self, order_id: str, conn: Conn = None) -> Optional[Dict]:
        """Columns match the Order entity, so callers can do Order(**row)."""
        return query_one(f"SELECT {_ORDER_COLUMNS} FROM orders WHERE order_id = ?", (order_id,), conn)

    def find_pending_placed_before(self, hub_id: str, cutoff: str, conn: Conn = None) -> List[Dict]:
        """A-10: Pending orders at the hub placed at or before the cutoff time. Columns match the Order entity."""
        return query_all(f"SELECT {_ORDER_COLUMNS} FROM orders WHERE hub_id = ? AND status = 'Pending' AND placed_at <= ?",
                         (hub_id, cutoff), conn)

    def insert(self, conn: sqlite3.Connection, order: Dict, items: List[Dict]) -> None:
        insert_row(conn, "orders", order)
        for item in items:
            insert_row(conn, "order_items", item)

    def save_progress(self, conn: sqlite3.Connection, order) -> None:
        """Persist the fields UC2, UC3 and UC4 change on an Order entity."""
        conn.execute(
            """
            UPDATE orders SET status = ?, accepted_at = ?, preparation_started_at = ?, ready_at = ?, delivered_at = ?,
                              rejection_reason = ?
            WHERE order_id = ?
            """,
            (order.status.value, order.accepted_at, order.preparation_started_at, order.ready_at, order.delivered_at,
             order.rejection_reason, order.order_id),
        )


class VoucherRepository:
    def find_active(self, conn: Conn = None) -> List[Dict]:
        return query_all("SELECT * FROM vouchers WHERE is_active = 1 ORDER BY code", (), conn)

    def find_by_code(self, code: str, conn: Conn = None) -> Optional[Dict]:
        """Columns match the Voucher entity."""
        return query_one("SELECT * FROM vouchers WHERE upper(code) = upper(?)", (code,), conn)

    def count_usages(self, voucher_id: str, customer_id: str, conn: Conn = None) -> Tuple[int, int]:
        row = query_one(
            """
            SELECT COUNT(*) AS total, COALESCE(SUM(customer_id = ?), 0) AS by_customer
            FROM voucher_usages WHERE voucher_id = ?
            """,
            (customer_id, voucher_id),
            conn,
        )
        return int(row["total"]), int(row["by_customer"])

    def insert_usage(self, conn: sqlite3.Connection, usage: Dict) -> None:
        insert_row(conn, "voucher_usages", usage)


class PaymentRepository:
    def summarize_refunds(self) -> Dict[str, float]:
        row = query_one(
            "SELECT COUNT(*) AS refund_count, COALESCE(SUM(amount), 0) AS total_item_refunds FROM item_refunds"
        )
        return {
            "item_refund_count": int(row["refund_count"]),
            "total_item_refunds": float(row["total_item_refunds"]),
        }

    def find_by_order(self, order_id: str, conn: Conn = None) -> Optional[Dict]:
        return query_one("SELECT * FROM payments WHERE order_id = ?", (order_id,), conn)

    def insert(self, conn: sqlite3.Connection, payment: Dict) -> None:
        insert_row(conn, "payments", payment)

    def save_collection(self, conn: sqlite3.Connection, payment) -> None:
        """UC4: persist the COD cash a shipper recorded (FR-19, FR-20)."""
        conn.execute(
            """
            UPDATE payments SET status = ?, amount_collected = ?, collected_by_shipper_id = ?, collected_at = ?, paid_at = ?,
                                discrepancy_reason = ?, office_review_required = ?
            WHERE payment_id = ?
            """,
            (payment.status.value, payment.amount_collected, payment.collected_by_shipper_id, payment.collected_at,
             payment.paid_at, payment.discrepancy_reason, int(payment.office_review_required), payment.payment_id),
        )

    def mark_refunded(self, conn: sqlite3.Connection, payment_id: str, amount: float, now: str) -> None:
        conn.execute(
            "UPDATE payments SET status = 'Refunded', refunded_amount = ?, refunded_at = ? WHERE payment_id = ?",
            (amount, now, payment_id),
        )
