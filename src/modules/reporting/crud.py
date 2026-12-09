"""CRUD (data access, no business rules) - Reporting: read-only queries for UC6."""

from __future__ import annotations

from typing import Dict, List

from infrastructure.database.connection import query_all

# Timestamps are stored as Vietnam time 'YYYY-MM-DD HH:MM:SS', so the first 10 characters are the Vietnam date
# (FR-26). SUBSTR works the same on SQLite and MySQL.
_DAY = "SUBSTR({column}, 1, 10)"


class ReportRepository:
    def find_sales_lines(self, start_date: str, end_date: str) -> List[Dict]:
        """One row per delivery day and item, Delivered and Paid orders only (FR-25, A-09)."""
        day = _DAY.format(column="o.delivered_at")
        rows = query_all(
            f"""
            SELECT {day} AS day, oi.item_name_at_order AS item, o.order_id,
                   oi.quantity, oi.quantity * oi.unit_price_at_order AS gross_sales,
                   oi.allocated_discount AS discounts, COALESCE(r.refunded, 0) AS refunds
            FROM orders o
            JOIN payments p ON p.order_id = o.order_id
            JOIN order_items oi ON oi.order_id = o.order_id
            LEFT JOIN (SELECT order_item_id, SUM(amount) AS refunded FROM item_refunds GROUP BY order_item_id) r
                   ON r.order_item_id = oi.order_item_id
            WHERE o.status = 'Delivered' AND p.status = 'Paid' AND {day} BETWEEN ? AND ?
            ORDER BY day, item
            """,
            (start_date, end_date),
        )
        lines: Dict[tuple, Dict] = {}
        for row in rows:
            line = lines.setdefault((row["day"], row["item"]), {
                "day": row["day"], "item": row["item"], "quantity": 0, "gross_sales": 0.0,
                "discounts": 0.0, "refunds": 0.0, "order_ids": set()})
            line["quantity"] += row["quantity"]
            for key in ("gross_sales", "discounts", "refunds"):
                line[key] += float(row[key])
            line["order_ids"].add(row["order_id"])
        for line in lines.values():
            line["net_sales"] = line["gross_sales"] - line["discounts"] - line["refunds"]
        return list(lines.values())

    def find_finished_deliveries(self, start_date: str, end_date: str) -> List[Dict]:
        """Deliveries that ended (Delivered or Failed) in the period, by the day they ended (FR-29)."""
        ended = "COALESCE(d.delivered_at, d.failed_at)"
        return query_all(
            f"""
            SELECT d.delivery_id, d.order_id, d.status, d.picked_up_at, d.delivered_at, d.failed_at,
                   d.contact_attempts, d.failure_reason, s.full_name AS shipper_name, h.name AS hub_name
            FROM deliveries d
            JOIN shippers s ON s.shipper_id = d.shipper_id
            JOIN orders o ON o.order_id = d.order_id
            JOIN hubs h ON h.hub_id = o.hub_id
            WHERE d.status IN ('Delivered', 'Failed') AND {_DAY.format(column=ended)} BETWEEN ? AND ?
            ORDER BY {ended}
            """,
            (start_date, end_date),
        )
