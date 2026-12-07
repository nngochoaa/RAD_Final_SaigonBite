"""Business logic - Auth: check a username and password, sign up new customers, find the signed-in user."""

from __future__ import annotations

import re
from typing import Dict, List, Optional

from infrastructure.database.connection import UnitOfWork
from modules.auth.crud import AccountRepository
from modules.auth.models import Role, SignedInUser
from modules.auth.passwords import hash_password, verify_password
from modules.catalogue.crud import HubRepository
from shared.common import DomainError, new_id, vn_now

USERNAME = re.compile(r"[a-z0-9._]{3,30}")
PHONE = re.compile(r"0\d{9}")  # Vietnamese mobile number, 10 digits
MIN_PASSWORD = 8


class AuthController:
    def __init__(self) -> None:
        self.accounts = AccountRepository()

    def sign_in(self, username: str, password: str) -> SignedInUser:
        account = self.accounts.find_by_username(username.strip())
        user = self._user(account) if account and verify_password(password, account["password_hash"]) else None
        if user is None:
            # Same message for an unknown user, a wrong password and a locked account: do not reveal which.
            raise DomainError("Wrong username or password.")
        return user

    def signup_options(self) -> List[Dict]:
        """The hub areas a new customer can choose from."""
        return HubRepository().find_all()

    def sign_up(self, form: Dict[str, str]) -> SignedInUser:
        """Create a local customer with their first delivery address and a customer account."""
        full_name = form.get("full_name", "").strip()
        district = form.get("district", "").strip()
        address = form.get("address", "").strip()
        phone = re.sub(r"[\s.\-]", "", form.get("phone", ""))
        username = form.get("username", "").strip().lower()
        password = form.get("password", "")
        if not (full_name and district and address):
            raise DomainError("Fill in your name, district and delivery address.")
        if not PHONE.fullmatch(phone):
            raise DomainError("Enter a 10-digit phone number, e.g. 0901234567.")
        if not USERNAME.fullmatch(username):
            raise DomainError("Username: 3-30 characters, using only letters, numbers, dots and underscores.")
        if len(password) < MIN_PASSWORD:
            raise DomainError(f"Password must be at least {MIN_PASSWORD} characters.")
        if password != form.get("confirm_password", ""):
            raise DomainError("The two passwords do not match.")

        with UnitOfWork() as uow:
            hub = HubRepository().find_by_id(form.get("hub_id", ""), uow.conn)
            if hub is None:
                raise DomainError("Choose the hub area you live in.")
            if self.accounts.find_by_username(username, uow.conn):
                raise DomainError("That username is taken. Please choose another.")
            if self.accounts.phone_in_use(phone, uow.conn):
                raise DomainError("This phone number already has an account. Please sign in instead.")
            customer_id = new_id("cust")
            self.accounts.create_customer(
                uow.conn,
                {"customer_id": customer_id, "full_name": full_name, "preferred_language": "vi",
                 "customer_type": "LOCAL", "created_at": vn_now()},
                {"customer_id": customer_id, "phone_number": phone, "district": district, "loyalty_points": 0},
                # shortcut: no geocoding, so the address takes its hub's coordinates (base delivery fee);
                # replace with a map pin or geocoding API when real distances matter.
                {"address_id": new_id("addr"), "customer_id": customer_id, "full_address": address,
                 "latitude": hub["latitude"], "longitude": hub["longitude"], "is_default": 1},
                {"username": username, "password_hash": hash_password(password), "role": Role.CUSTOMER,
                 "person_id": customer_id, "is_active": 1},
            )
        return SignedInUser(Role.CUSTOMER, customer_id, full_name, username)

    def find_user(self, username: str) -> Optional[SignedInUser]:
        """The user for a signed-in username, or None if the account is gone or locked."""
        account = self.accounts.find_by_username(username)
        return self._user(account) if account else None

    def _user(self, account: Dict) -> Optional[SignedInUser]:
        if not account["is_active"]:
            return None
        person = self.accounts.find_person(account["role"], account["person_id"])
        return SignedInUser(account["role"], person["person_id"], person["full_name"], account["username"]) if person else None
