"""Mounts every module's router into one APIRouter."""

from __future__ import annotations

from typing import Dict, Tuple

from fastapi import APIRouter

from modules.auth.router import router as auth
from modules.catalogue.router import router as catalogue
from modules.dashboard.router import router as dashboard
from modules.delivery.router import router as delivery
from modules.kitchen.router import router as kitchen
from modules.ordering.router import router as ordering
from modules.reporting.router import router as reporting

MODULE_ROUTERS = {
    "dashboard": dashboard,
    "auth": auth,
    "ordering": ordering,
    "kitchen": kitchen,
    "delivery": delivery,
    "catalogue": catalogue,
    "reporting": reporting,
}


def build_api_router() -> APIRouter:
    """FastAPI silently lets the first matching route win, so fail fast if two modules claim the same URL."""
    api = APIRouter()
    owners: Dict[Tuple[str, str], str] = {}
    for module, router in MODULE_ROUTERS.items():
        for route in router.routes:
            for method in route.methods:
                key = (method, route.path)
                if key in owners:
                    raise RuntimeError(f"{method} {route.path} is declared by both {owners[key]} and {module}.")
                owners[key] = module
        api.include_router(router)
    return api


api_router = build_api_router()
