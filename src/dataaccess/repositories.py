"""Repository classes matching UC1-UC6 Data Access layer."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

from .db import get_connection


class HubRepository:
    def __init__(self, db_path: Optional[Path] = None) -> None:
        self._db_path = db_path

    def find_all(self) -> List[Dict]:
        with get_connection(self._db_path) as conn:
            rows = conn.execute(
                """
                SELECT h.*,
                       COALESCE(SUM(CASE WHEN o.status IN ('Accepted', 'Preparing') THEN 1 ELSE 0 END), 0) AS active_workload
                FROM hubs h
                LEFT JOIN orders o ON o.hub_id = h.hub_id
                GROUP BY h.hub_id
                ORDER BY h.name
                """
            ).fetchall()
            return [dict(r) for r in rows]


class OrderRepository:
    def __init__(self, db_path: Optional[Path] = None) -> None:
        self._db_path = db_path

    def count_by_status(self) -> Dict[str, int]:
        with get_connection(self._db_path) as conn:
            rows = conn.execute(
                "SELECT status, COUNT(*) AS total FROM orders GROUP BY status ORDER BY status"
            ).fetchall()
            return {row["status"]: int(row["total"]) for row in rows}

    def find_recent(self, limit: int = 20) -> List[Dict]:
        with get_connection(self._db_path) as conn:
            rows = conn.execute(
                """
                SELECT o.order_id, o.status, o.placed_at, o.total_amount,
                       c.full_name AS customer_name, c.customer_type,
                       h.name AS hub_name, p.method AS payment_method, p.status AS payment_status
                FROM orders o
                JOIN customers c ON c.customer_id = o.customer_id
                JOIN hubs h ON h.hub_id = o.hub_id
                LEFT JOIN payments p ON p.order_id = o.order_id
                ORDER BY o.placed_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]


class BrandRepository:
    def __init__(self, db_path: Optional[Path] = None) -> None:
        self._db_path = db_path

    def find_all(self) -> List[Dict]:
        with get_connection(self._db_path) as conn:
            rows = conn.execute("SELECT * FROM brands ORDER BY is_archived, name").fetchall()
            return [dict(r) for r in rows]


class MenuItemRepository:
    def __init__(self, db_path: Optional[Path] = None) -> None:
        self._db_path = db_path

    def find_all(self) -> List[Dict]:
        with get_connection(self._db_path) as conn:
            rows = conn.execute(
                """
                SELECT m.*, b.name AS brand_name
                FROM menu_items m
                JOIN brands b ON b.brand_id = m.brand_id
                ORDER BY m.is_archived, b.name, m.name
                """
            ).fetchall()
            return [dict(r) for r in rows]


class HubMenuItemRepository:
    def __init__(self, db_path: Optional[Path] = None) -> None:
        self._db_path = db_path

    def count_available(self) -> int:
        with get_connection(self._db_path) as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM hub_menu_items WHERE availability = 'Available'"
            ).fetchone()
            return int(row["cnt"])


class VoucherRepository:
    def __init__(self, db_path: Optional[Path] = None) -> None:
        self._db_path = db_path

    def find_active(self) -> List[Dict]:
        with get_connection(self._db_path) as conn:
            rows = conn.execute("SELECT * FROM vouchers WHERE is_active = 1 ORDER BY code").fetchall()
            return [dict(r) for r in rows]


class PaymentRepository:
    def __init__(self, db_path: Optional[Path] = None) -> None:
        self._db_path = db_path

    def summarize_refunds(self) -> Dict[str, float]:
        with get_connection(self._db_path) as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS refund_count, COALESCE(SUM(amount), 0) AS total_item_refunds FROM item_refunds"
            ).fetchone()
            return {
                "item_refund_count": int(row["refund_count"]),
                "total_item_refunds": float(row["total_item_refunds"]),
            }


class DeliveryRepository:
    def __init__(self, db_path: Optional[Path] = None) -> None:
        self._db_path = db_path

    def find_all(self) -> List[Dict]:
        with get_connection(self._db_path) as conn:
            rows = conn.execute(
                """
                SELECT d.*, s.full_name AS shipper_name, o.status AS order_status
                FROM deliveries d
                JOIN shippers s ON s.shipper_id = d.shipper_id
                JOIN orders o ON o.order_id = d.order_id
                ORDER BY d.delivery_id
                """
            ).fetchall()
            return [dict(r) for r in rows]


class StockIssueRepository:
    def __init__(self, db_path: Optional[Path] = None) -> None:
        self._db_path = db_path

    def find_open(self) -> List[Dict]:
        with get_connection(self._db_path) as conn:
            rows = conn.execute(
                """
                SELECT si.*, oi.order_id, oi.item_name_at_order, ks.full_name AS staff_name
                FROM stock_issues si
                JOIN order_items oi ON oi.order_item_id = si.order_item_id
                JOIN kitchen_staff ks ON ks.staff_id = si.reported_by_staff_id
                WHERE si.review_status = 'Open'
                """
            ).fetchall()
            return [dict(r) for r in rows]
