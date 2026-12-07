"""Business logic - Auth: sign in as an account and recognise it on later requests."""

from __future__ import annotations

from typing import Dict, List, Optional

from modules.auth.crud import ACCOUNT_TABLES, AccountRepository
from modules.auth.models import SignedInUser
from shared.common import DomainError


class AuthController:
    def __init__(self) -> None:
        self.accounts = AccountRepository()

    def list_accounts(self) -> Dict[str, List[Dict]]:
        return {role: self.accounts.find_all(role) for role in ACCOUNT_TABLES}

    def sign_in(self, role: str, user_id: str) -> SignedInUser:
        user = self.resolve(self.token(role, user_id))
        if user is None:
            raise DomainError("Unknown account.")
        return user

    @staticmethod
    def token(role: str, user_id: str) -> str:
        return f"{role}:{user_id}"

    def resolve(self, token: str) -> Optional[SignedInUser]:
        """The signed-in user for a session token, or None if it names no existing account."""
        role, _, user_id = token.partition(":")
        row = self.accounts.find(role, user_id) if user_id else None
        return SignedInUser(role, row["user_id"], row["full_name"]) if row else None
