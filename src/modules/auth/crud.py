"""CRUD (data access) - Auth: the accounts of each role, read from that role's table."""

from __future__ import annotations

from typing import Dict, List, Optional

from infrastructure.database.connection import query_all, query_one
from modules.auth.models import Role

# role -> (table, id column). Code constants only, so they are safe to put into SQL text.
ACCOUNT_TABLES = {
    Role.CUSTOMER: ("customers", "customer_id"),
    Role.KITCHEN_STAFF: ("kitchen_staff", "staff_id"),
    Role.SHIPPER: ("shippers", "shipper_id"),
    Role.ADMIN: ("admins", "admin_id"),
    Role.MANAGER: ("managers", "manager_id"),
    Role.OFFICE_STAFF: ("office_staff", "office_staff_id"),
}


class AccountRepository:
    def find_all(self, role: str) -> List[Dict]:
        table, key = ACCOUNT_TABLES[role]
        return query_all(f"SELECT {key} AS user_id, full_name FROM {table} ORDER BY full_name")

    def find(self, role: str, user_id: str) -> Optional[Dict]:
        if role not in ACCOUNT_TABLES:
            return None
        table, key = ACCOUNT_TABLES[role]
        return query_one(f"SELECT {key} AS user_id, full_name FROM {table} WHERE {key} = ?", (user_id,))
