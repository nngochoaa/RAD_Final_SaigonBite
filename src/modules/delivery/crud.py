"""CRUD (data access, no business rules) - Delivery subsystem."""

from __future__ import annotations

from typing import Dict, List

from infrastructure.database.connection import query_all


class DeliveryRepository:
    def find_all(self) -> List[Dict]:
        return query_all(
            """
            SELECT d.*, s.full_name AS shipper_name, o.status AS order_status,
                   o.delivery_address, o.delivery_contact, o.total_amount, h.name AS hub_name,
                   p.method AS payment_method, p.status AS payment_status
            FROM deliveries d
            JOIN shippers s ON s.shipper_id = d.shipper_id
            JOIN orders o ON o.order_id = d.order_id
            JOIN hubs h ON h.hub_id = o.hub_id
            LEFT JOIN payments p ON p.order_id = d.order_id
            ORDER BY d.delivery_id
            """
        )
