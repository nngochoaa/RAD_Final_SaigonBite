"""CRUD (data access, no business rules) - Catalogue subsystem (hubs, brands, menu items, hub offerings)."""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Optional

from infrastructure.database.connection import query_all, query_one

Conn = Optional[sqlite3.Connection]

# Active workload = accepted orders not yet Ready, including paused ones (A-03).
_HUB_SQL = """
    SELECT h.*,
           (SELECT COUNT(*) FROM orders o
            WHERE o.hub_id = h.hub_id AND o.status IN ('Accepted', 'Preparing')) AS active_workload
    FROM hubs h
"""


class HubRepository:
    def find_all(self, conn: Conn = None) -> List[Dict]:
        return query_all(_HUB_SQL + " ORDER BY h.name", (), conn)

    def find_by_id(self, hub_id: str, conn: Conn = None) -> Optional[Dict]:
        return query_one(_HUB_SQL + " WHERE h.hub_id = ?", (hub_id,), conn)


class BrandRepository:
    def find_all(self) -> List[Dict]:
        return query_all("SELECT * FROM brands ORDER BY is_archived, name")

    def find_by_id(self, brand_id: str, conn: Conn = None) -> Optional[Dict]:
        return query_one("SELECT * FROM brands WHERE brand_id = ?", (brand_id,), conn)

    def name_taken(self, name: str, exclude_brand_id: str, conn: Conn = None) -> bool:
        return query_one(
            "SELECT 1 FROM brands WHERE lower(name) = lower(?) AND brand_id <> ?", (name, exclude_brand_id), conn
        ) is not None

    def has_dependents(self, brand_id: str, conn: Conn = None) -> bool:
        """A-08: ordered items or vouchers scoped to the brand keep it from being hard-deleted."""
        return query_one(
            """
            SELECT 1 FROM order_items oi JOIN menu_items m ON m.menu_item_id = oi.menu_item_id WHERE m.brand_id = ?
            UNION ALL
            SELECT 1 FROM vouchers WHERE brand_id = ?
            """,
            (brand_id, brand_id),
            conn,
        ) is not None

    def insert(self, conn: sqlite3.Connection, brand_id: str, name: str) -> None:
        conn.execute("INSERT INTO brands (brand_id, name) VALUES (?, ?)", (brand_id, name))

    def update(self, conn: sqlite3.Connection, brand_id: str, name: str) -> None:
        conn.execute("UPDATE brands SET name = ? WHERE brand_id = ?", (name, brand_id))

    def archive(self, conn: sqlite3.Connection, brand_id: str) -> None:
        conn.execute("UPDATE brands SET is_archived = 1 WHERE brand_id = ?", (brand_id,))
        conn.execute("UPDATE menu_items SET is_archived = 1 WHERE brand_id = ?", (brand_id,))

    def delete(self, conn: sqlite3.Connection, brand_id: str) -> None:
        conn.execute("DELETE FROM menu_items WHERE brand_id = ?", (brand_id,))  # hub offerings cascade
        conn.execute("DELETE FROM brands WHERE brand_id = ?", (brand_id,))


class MenuItemRepository:
    def find_all(self) -> List[Dict]:
        return query_all(
            """
            SELECT m.*, b.name AS brand_name,
                   EXISTS (SELECT 1 FROM order_items oi WHERE oi.menu_item_id = m.menu_item_id) AS has_order_history
            FROM menu_items m
            JOIN brands b ON b.brand_id = m.brand_id
            ORDER BY m.is_archived, b.name, m.name
            """
        )

    def find_by_id(self, menu_item_id: str, conn: Conn = None) -> Optional[Dict]:
        return query_one("SELECT * FROM menu_items WHERE menu_item_id = ?", (menu_item_id,), conn)

    def name_taken(self, brand_id: str, name: str, exclude_item_id: str, conn: Conn = None) -> bool:
        return query_one(
            "SELECT 1 FROM menu_items WHERE brand_id = ? AND lower(name) = lower(?) AND menu_item_id <> ?",
            (brand_id, name, exclude_item_id),
            conn,
        ) is not None

    def has_order_history(self, menu_item_id: str, conn: Conn = None) -> bool:
        return query_one("SELECT 1 FROM order_items WHERE menu_item_id = ?", (menu_item_id,), conn) is not None

    def insert(self, conn: sqlite3.Connection, item: Dict) -> None:
        conn.execute(
            "INSERT INTO menu_items (menu_item_id, brand_id, name, description, base_price) VALUES (?, ?, ?, ?, ?)",
            (item["menu_item_id"], item["brand_id"], item["name"], item["description"], item["base_price"]),
        )

    def update(self, conn: sqlite3.Connection, item: Dict) -> None:
        # Past orders keep their own name/price snapshot in order_items (FR-24), so this never rewrites history.
        conn.execute(
            "UPDATE menu_items SET brand_id = ?, name = ?, description = ?, base_price = ? WHERE menu_item_id = ?",
            (item["brand_id"], item["name"], item["description"], item["base_price"], item["menu_item_id"]),
        )

    def archive(self, conn: sqlite3.Connection, menu_item_id: str) -> None:
        conn.execute("UPDATE menu_items SET is_archived = 1 WHERE menu_item_id = ?", (menu_item_id,))

    def delete(self, conn: sqlite3.Connection, menu_item_id: str) -> None:
        conn.execute("DELETE FROM menu_items WHERE menu_item_id = ?", (menu_item_id,))  # hub offerings cascade


class HubMenuItemRepository:
    def find_orderable_for_hub(self, hub_id: str, conn: Conn = None) -> List[Dict]:
        """FR-01: only available offerings of non-archived items and brands can be ordered."""
        return query_all(
            """
            SELECT hmi.hub_menu_item_id, m.menu_item_id, m.name, m.description, m.base_price,
                   b.brand_id, b.name AS brand_name
            FROM hub_menu_items hmi
            JOIN menu_items m ON m.menu_item_id = hmi.menu_item_id
            JOIN brands b ON b.brand_id = m.brand_id
            WHERE hmi.hub_id = ? AND hmi.availability = 'Available' AND m.is_archived = 0 AND b.is_archived = 0
            ORDER BY b.name, m.name
            """,
            (hub_id,),
            conn,
        )

    def find_all(self) -> List[Dict]:
        return query_all("SELECT hub_id, menu_item_id, availability FROM hub_menu_items")

    def find_for_hub(self, hub_id: str) -> List[Dict]:
        """Every dish a hub offers, sold out or not, for the kitchen's availability board."""
        return query_all(
            """
            SELECT hmi.hub_menu_item_id, hmi.availability, hmi.updated_at, m.name, m.base_price,
                   b.brand_id, b.name AS brand_name, (m.is_archived = 1 OR b.is_archived = 1) AS is_archived
            FROM hub_menu_items hmi
            JOIN menu_items m ON m.menu_item_id = hmi.menu_item_id
            JOIN brands b ON b.brand_id = m.brand_id
            WHERE hmi.hub_id = ?
            ORDER BY b.name, m.name
            """,
            (hub_id,),
        )

    def find_by_id(self, hub_menu_item_id: str, conn: Conn = None) -> Optional[Dict]:
        return query_one(
            """
            SELECT hmi.*, m.name, (m.is_archived = 1 OR b.is_archived = 1) AS is_archived
            FROM hub_menu_items hmi
            JOIN menu_items m ON m.menu_item_id = hmi.menu_item_id
            JOIN brands b ON b.brand_id = m.brand_id
            WHERE hmi.hub_menu_item_id = ?
            """,
            (hub_menu_item_id,),
            conn,
        )

    def set_availability(self, conn: sqlite3.Connection, hub_menu_item_id: str, availability: str, now: str) -> None:
        conn.execute(
            "UPDATE hub_menu_items SET availability = ?, updated_at = ? WHERE hub_menu_item_id = ?",
            (availability, now, hub_menu_item_id),
        )

    def assign(self, conn: sqlite3.Connection, hub_menu_item_id: str, hub_id: str, menu_item_id: str, now: str) -> None:
        # Update-then-insert instead of an upsert, whose syntax differs between SQLite and MySQL.
        updated = conn.execute(
            "UPDATE hub_menu_items SET availability = 'Available', updated_at = ? WHERE hub_id = ? AND menu_item_id = ?",
            (now, hub_id, menu_item_id),
        )
        if updated.rowcount == 0:
            conn.execute(
                "INSERT INTO hub_menu_items (hub_menu_item_id, hub_id, menu_item_id, availability, updated_at)"
                " VALUES (?, ?, ?, 'Available', ?)",
                (hub_menu_item_id, hub_id, menu_item_id, now),
            )

    def unassign(self, conn: sqlite3.Connection, hub_id: str, menu_item_id: str) -> None:
        conn.execute("DELETE FROM hub_menu_items WHERE hub_id = ? AND menu_item_id = ?", (hub_id, menu_item_id))

    def deactivate_item(self, conn: sqlite3.Connection, menu_item_id: str, now: str) -> None:
        conn.execute(
            "UPDATE hub_menu_items SET availability = 'Unavailable', updated_at = ? WHERE menu_item_id = ?",
            (now, menu_item_id),
        )

    def deactivate_brand(self, conn: sqlite3.Connection, brand_id: str, now: str) -> None:
        conn.execute(
            """
            UPDATE hub_menu_items SET availability = 'Unavailable', updated_at = ?
            WHERE menu_item_id IN (SELECT menu_item_id FROM menu_items WHERE brand_id = ?)
            """,
            (now, brand_id),
        )
