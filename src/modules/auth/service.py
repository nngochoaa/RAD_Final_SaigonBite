"""Business logic - Auth: check a username and password, and find the signed-in user on later requests."""

from __future__ import annotations

from typing import Dict, Optional

from modules.auth.crud import AccountRepository
from modules.auth.models import SignedInUser
from modules.auth.passwords import verify_password
from shared.common import DomainError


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

    def find_user(self, username: str) -> Optional[SignedInUser]:
        """The user for a signed-in username, or None if the account is gone or locked."""
        account = self.accounts.find_by_username(username)
        return self._user(account) if account else None

    def _user(self, account: Dict) -> Optional[SignedInUser]:
        if not account["is_active"]:
            return None
        person = self.accounts.find_person(account["role"], account["person_id"])
        return SignedInUser(account["role"], person["person_id"], person["full_name"], account["username"]) if person else None
