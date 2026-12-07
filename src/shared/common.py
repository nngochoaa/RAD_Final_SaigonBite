"""Shared domain helpers: business-rule error and Vietnam-time clock."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

VN_TZ = timezone(timedelta(hours=7))


class DomainError(ValueError):
    """A business rule was violated; the message is safe to show to the user."""


def vn_now() -> str:
    """Current time in Vietnam, in the same text format the database uses."""
    return datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S")


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10]}"
