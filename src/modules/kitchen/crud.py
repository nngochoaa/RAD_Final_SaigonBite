"""CRUD (data access, no business rules) - Kitchen subsystem."""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Optional, Set

from infrastructure.database.connection import insert_row, query_all, query_one


class KitchenStaffRepository:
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

    def add(self, conn: sqlite3.Connection, issue) -> None:
        insert_row(conn, "stock_issues", {
            "issue_id": issue.issue_id, "order_item_id": issue.order_item_id,
            "reported_by_staff_id": issue.reported_by_staff_id, "reason": issue.reason,
            "reported_at": issue.reported_at, "review_status": issue.review_status.value,
        })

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
