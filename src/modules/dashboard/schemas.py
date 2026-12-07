"""Response contracts - Dashboard."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class UseCaseCardDTO:
    title: str
    subsystem: str
    route: str
    controller_name: str
    summary: str
