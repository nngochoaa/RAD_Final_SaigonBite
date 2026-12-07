"""CRUD (data access) - Auth: sign-in accounts and the person each one belongs to."""

from __future__ import annotations

from typing import Dict, Optional

from infrastructure.database.connection import insert_row, query_one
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
    def find_by_username(self, username: str, conn=None) -> Optional[Dict]:
        return query_one("SELECT * FROM user_accounts WHERE username = ?", (username,), conn)

    def find_by_email(self, email: str, conn=None) -> Optional[Dict]:
        """The account of the foreign tourist with this e-mail (stored in lower case)."""
        return query_one(
            """
            SELECT ua.* FROM user_accounts ua
            JOIN foreign_tourists ft ON ft.customer_id = ua.person_id
            WHERE ua.role = 'customer' AND ft.email = ?
            """,
            (email,),
            conn,
        )

    def phone_in_use(self, phone: str, conn=None) -> bool:
        return query_one("SELECT customer_id FROM local_customers WHERE phone_number = ?", (phone,), conn) is not None

    def email_in_use(self, email: str, conn=None) -> bool:
        return query_one("SELECT customer_id FROM foreign_tourists WHERE email = ?", (email,), conn) is not None

    def create_customer(self, conn, customer: Dict, subtype_table: str, details: Dict, account: Dict) -> None:
        """Sign-up: the customer, their subtype row (local_customers / foreign_tourists) and account, in one transaction."""
        for table, row in (("customers", customer), (subtype_table, details), ("user_accounts", account)):
            insert_row(conn, table, row)

    def find_person(self, role: str, person_id: str) -> Optional[Dict]:
        if role not in PERSON_TABLES:
            return None
        table, key = PERSON_TABLES[role]
        return query_one(f"SELECT {key} AS person_id, full_name FROM {table} WHERE {key} = ?", (person_id,))
