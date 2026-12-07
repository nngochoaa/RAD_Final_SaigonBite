"""Business logic - Auth: check a sign-in, sign up new customers, find the signed-in user."""

from __future__ import annotations

import re
from typing import Dict, Optional

from infrastructure.database.connection import UnitOfWork
from modules.auth.crud import AccountRepository
from modules.auth.models import Role, SignedInUser
from modules.auth.passwords import hash_password, verify_password
from shared.common import DomainError, new_id, vn_now
from shared.enums import CustomerType

USERNAME = re.compile(r"[a-z0-9._]{3,30}")
PHONE = re.compile(r"0\d{9}")  # Vietnamese mobile number, 10 digits
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
PASSPORT = re.compile(r"[A-Z0-9]{6,20}")
LANGUAGES = {"vi": "Tiếng Việt", "en": "English"}  # NFR-05
MIN_PASSWORD = 8
LOCAL, TOURIST = "local", "tourist"


class AuthController:
    def __init__(self) -> None:
        self.accounts = AccountRepository()

    def sign_in(self, login: str, password: str) -> SignedInUser:
        """login is a username, or the e-mail a foreign tourist signed up with."""
        login = login.strip()
        account = self.accounts.find_by_username(login)
        if account is None and "@" in login:
            account = self.accounts.find_by_email(login.lower())
        user = self._user(account) if account and verify_password(password, account["password_hash"]) else None
        if user is None:
            # Same message for an unknown user, a wrong password and a locked account: do not reveal which.
            raise DomainError("Wrong username, e-mail or password.")
        return user

    def sign_up(self, form: Dict[str, str]) -> SignedInUser:
        """Create a customer and their account: a local customer (Vietnamese phone) or a foreign tourist
        (passport and e-mail), as the proposal describes. Delivery addresses are entered when ordering."""
        kind = form.get("customer_kind", LOCAL)
        if kind not in (LOCAL, TOURIST):
            raise DomainError("Choose local customer or foreign tourist.")
        full_name = form.get("full_name", "").strip()
        language = form.get("preferred_language", "")
        username = form.get("username", "").strip().lower()
        password = form.get("password", "")
        if not full_name:
            raise DomainError("Enter your full name.")
        if language not in LANGUAGES:
            raise DomainError("Choose a language.")
        details = self._local_details(form) if kind == LOCAL else self._tourist_details(form)
        if not USERNAME.fullmatch(username):
            raise DomainError("Username: 3-30 characters, using only letters, numbers, dots and underscores.")
        if len(password) < MIN_PASSWORD:
            raise DomainError(f"Password must be at least {MIN_PASSWORD} characters.")
        if password != form.get("confirm_password", ""):
            raise DomainError("The two passwords do not match.")

        with UnitOfWork() as uow:
            if self.accounts.find_by_username(username, uow.conn):
                raise DomainError("That username is taken. Please choose another.")
            if kind == LOCAL and self.accounts.phone_in_use(details["phone_number"], uow.conn):
                raise DomainError("This phone number already has an account. Please sign in instead.")
            if kind == TOURIST and self.accounts.email_in_use(details["email"], uow.conn):
                raise DomainError("This e-mail already has an account. Please sign in instead.")
            customer_id = new_id("cust")
            self.accounts.create_customer(
                uow.conn,
                {"customer_id": customer_id, "full_name": full_name, "preferred_language": language,
                 "customer_type": (CustomerType.LOCAL if kind == LOCAL else CustomerType.FOREIGN_TOURIST).value,
                 "created_at": vn_now()},
                "local_customers" if kind == LOCAL else "foreign_tourists",
                {"customer_id": customer_id, **details},
                {"username": username, "password_hash": hash_password(password), "role": Role.CUSTOMER,
                 "person_id": customer_id, "is_active": 1},
            )
        return SignedInUser(Role.CUSTOMER, customer_id, full_name, username)

    @staticmethod
    def _local_details(form: Dict[str, str]) -> Dict:
        phone = re.sub(r"[\s.\-]", "", form.get("phone", ""))
        district = form.get("district", "").strip()
        if not PHONE.fullmatch(phone):
            raise DomainError("Enter a 10-digit Vietnamese phone number, e.g. 0901234567.")
        if not district:
            raise DomainError("Enter your district.")
        return {"phone_number": phone, "district": district, "loyalty_points": 0}

    @staticmethod
    def _tourist_details(form: Dict[str, str]) -> Dict:
        email = form.get("email", "").strip().lower()
        nationality = form.get("nationality", "").strip()
        passport = re.sub(r"\s", "", form.get("passport_number", "")).upper()
        if not EMAIL.fullmatch(email):
            raise DomainError("Enter a valid e-mail address.")
        if not nationality:
            raise DomainError("Enter your nationality.")
        if not PASSPORT.fullmatch(passport):
            raise DomainError("Enter your passport number: 6-20 letters and digits.")
        return {"nationality": nationality, "passport_number": passport, "email": email, "preferred_currency": "VND"}

    def find_user(self, username: str) -> Optional[SignedInUser]:
        """The user for a signed-in username, or None if the account is gone or locked."""
        account = self.accounts.find_by_username(username)
        return self._user(account) if account else None

    def _user(self, account: Dict) -> Optional[SignedInUser]:
        if not account["is_active"]:
            return None
        person = self.accounts.find_person(account["role"], account["person_id"])
        return SignedInUser(account["role"], person["person_id"], person["full_name"], account["username"]) if person else None
