"""CRUD (data access, no business rules) - Delivery subsystem."""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Optional

from infrastructure.database.connection import insert_row, query_all, query_one

Conn = Optional[sqlite3.Connection]

_LIST_SQL = """
    SELECT d.*, s.full_name AS shipper_name, o.status AS order_status,
           o.delivery_address, o.delivery_contact, o.total_amount, h.name AS hub_name,
           p.method AS payment_method, p.status AS payment_status, p.amount_due, p.amount_collected,
           p.discrepancy_reason
    FROM deliveries d
    JOIN shippers s ON s.shipper_id = d.shipper_id
    JOIN orders o ON o.order_id = d.order_id
    JOIN hubs h ON h.hub_id = o.hub_id
    LEFT JOIN payments p ON p.order_id = d.order_id
"""


class DeliveryRepository:
    def find_all(self) -> List[Dict]:
        return query_all(_LIST_SQL + " ORDER BY d.delivery_id")

    def find_for_shipper(self, shipper_id: str) -> List[Dict]:
        """The shipper's own deliveries, open ones (Assigned, InDelivery) first."""
        return query_all(
            _LIST_SQL + """ WHERE d.shipper_id = ?
            ORDER BY CASE d.status WHEN 'InDelivery' THEN 0 WHEN 'Assigned' THEN 1 ELSE 2 END, d.delivery_id DESC""",
            (shipper_id,),
        )

    def find_by_order(self, order_id: str, conn: Conn = None) -> Optional[Dict]:
        """Columns match the Delivery entity, so callers can do Delivery(**row)."""
        return query_one("SELECT * FROM deliveries WHERE order_id = ?", (order_id,), conn)

    def least_busy_shipper(self, conn: sqlite3.Connection) -> Optional[str]:
        """A-12: a Ready order goes to the shipper with the fewest open (Assigned or InDelivery) deliveries."""
        row = query_one(
            """
            SELECT s.shipper_id FROM shippers s
            LEFT JOIN deliveries d ON d.shipper_id = s.shipper_id AND d.status IN ('Assigned', 'InDelivery')
            GROUP BY s.shipper_id ORDER BY COUNT(d.delivery_id), s.shipper_id LIMIT 1
            """,
            (),
            conn,
        )
        return row["shipper_id"] if row else None

    def insert(self, conn: sqlite3.Connection, delivery: Dict) -> None:
        insert_row(conn, "deliveries", delivery)

    def save(self, conn: sqlite3.Connection, delivery) -> None:
        conn.execute(
            """
            UPDATE deliveries SET status = ?, picked_up_at = ?, delivered_at = ?, failed_at = ?, failure_reason = ?,
                                  contact_attempts = ?, office_review_required = ?
            WHERE delivery_id = ?
            """,
            (delivery.status.value, delivery.picked_up_at, delivery.delivered_at, delivery.failed_at,
             delivery.failure_reason, delivery.contact_attempts, int(delivery.office_review_required),
             delivery.delivery_id),
        )
