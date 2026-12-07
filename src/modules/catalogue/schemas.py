"""Request contracts - Catalogue: turn raw form text into checked values."""

from __future__ import annotations

import math

from shared.common import DomainError


def parse_price(text: str) -> float:
    try:
        price = float(text)
    except ValueError:
        raise DomainError("Base price must be a number.") from None
    if not math.isfinite(price):
        raise DomainError("Base price must be a number.")
    return price
