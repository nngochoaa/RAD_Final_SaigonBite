"""Signed, expiring sign-in tokens: "<username>|<expires at>|<HMAC-SHA256 signature>".

The signature uses SECRET_KEY, so a token cannot be made up or edited in the browser.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from typing import Optional

from infrastructure.config.settings import SECRET_KEY, SESSION_HOURS


def _sign(payload: str) -> str:
    return hmac.new(SECRET_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()


def make_token(username: str, now: Optional[float] = None) -> str:
    payload = f"{username}|{int((now or time.time()) + SESSION_HOURS * 3600)}"
    return f"{payload}|{_sign(payload)}"


def read_token(token: str) -> Optional[str]:
    """The username in a valid, unexpired token; None otherwise."""
    payload, _, signature = token.rpartition("|")
    username, _, expires = payload.partition("|")
    if not (username and expires.isdigit() and hmac.compare_digest(signature, _sign(payload))):
        return None
    return username if int(expires) > time.time() else None
