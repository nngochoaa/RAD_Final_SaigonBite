"""Request contracts - Ordering: turn raw form text into checked values."""

from __future__ import annotations

from shared.common import DomainError

MAX_QUANTITY = 50


def parse_quantity(text: str) -> int:
    try:
        quantity = int(text)
    except ValueError:
        raise DomainError("Quantities must be whole numbers.") from None
    if not 0 <= quantity <= MAX_QUANTITY:
        raise DomainError(f"Quantities must be between 0 and {MAX_QUANTITY}.")
    return quantity
