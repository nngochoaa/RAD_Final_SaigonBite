"""CRUD (data access, no business rules) - Kitchen subsystem."""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Optional, Set

from infrastructure.database.connection import query_all, query_one


class KitchenStaffRepository:
    def find_all(self) -> List[Dict]:
        return query_all(
            "SELECT ks.*, h.name AS hub_name FROM kitchen_staff ks JOIN hubs h ON h.hub_id = ks.hub_id ORDER BY h.name"
        )

    def find_by_id(self, staff_id: str) -> Optional[Dict]:
        return query_one("SELECT * FROM kitchen_staff WHERE staff_id = ?", (staff_id,))


class StockIssueRepository:
    def find_open(self, hub_id: Optional[str] = None) -> List[Dict]:
        return query_all(
            """
            SELECT si.*, oi.order_id, oi.item_name_at_order, ks.full_name AS staff_name
            FROM stock_issues si
            JOIN order_items oi ON oi.order_item_id = si.order_item_id
            JOIN orders o ON o.order_id = oi.order_id
            JOIN kitchen_staff ks ON ks.staff_id = si.reported_by_staff_id
            WHERE si.review_status = 'Open' AND (? IS NULL OR o.hub_id = ?)
            """,
            (hub_id, hub_id),
        )

    def paused_order_ids(self, hub_id: str) -> Set[str]:
        return {row["order_id"] for row in self.find_open(hub_id)}

    def has_open_issue(self, order_id: str, conn: Optional[sqlite3.Connection] = None) -> bool:
        return query_one(
            """
            SELECT 1 FROM stock_issues si JOIN order_items oi ON oi.order_item_id = si.order_item_id
            WHERE oi.order_id = ? AND si.review_status = 'Open'
            """,
            (order_id,),
            conn,
        ) is not None
