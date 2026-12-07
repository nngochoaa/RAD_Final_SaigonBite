"""CRUD (data access) - Auth: sign-in accounts and the person each one belongs to."""

from __future__ import annotations

from typing import Dict, Optional

from infrastructure.database.connection import query_one
from modules.auth.models import Role

# role -> (table, id column) of the person behind an account. Code constants only, so safe in SQL text.
PERSON_TABLES = {
    Role.CUSTOMER: ("customers", "customer_id"),
    Role.KITCHEN_STAFF: ("kitchen_staff", "staff_id"),
    Role.SHIPPER: ("shippers", "shipper_id"),
    Role.ADMIN: ("admins", "admin_id"),
    Role.MANAGER: ("managers", "manager_id"),
    Role.OFFICE_STAFF: ("office_staff", "office_staff_id"),
}


class AccountRepository:
    def find_by_username(self, username: str) -> Optional[Dict]:
        return query_one("SELECT * FROM user_accounts WHERE username = ?", (username,))

    def find_person(self, role: str, person_id: str) -> Optional[Dict]:
        if role not in PERSON_TABLES:
            return None
        table, key = PERSON_TABLES[role]
        return query_one(f"SELECT {key} AS person_id, full_name FROM {table} WHERE {key} = ?", (person_id,))
