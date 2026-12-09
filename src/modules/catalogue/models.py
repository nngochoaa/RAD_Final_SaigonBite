"""Models - Catalogue: entities and their business rules."""

from __future__ import annotations

import math
from dataclasses import dataclass

from shared.common import DomainError
from shared.enums import ItemAvailability

# A-02 delivery rules. The client has not confirmed real values yet; these match the seeded orders.
ROAD_DISTANCE_FACTOR = 1.4  # straight-line distance x factor = estimated road distance
DELIVERY_FEE_SCHEDULE = ((1.0, 12000), (2.0, 15000), (3.0, 18000), (math.inf, 20000))  # (up to km, fee in VND)


@dataclass
class Admin:
    admin_id: str
    full_name: str
    email: str


@dataclass
class Hub:
    hub_id: str
    name: str
    address: str
    latitude: float
    longitude: float
    capacity_limit: int
    max_delivery_distance_km: float
    is_quiet_hub: bool = False
    active_workload: int = 0

    def is_accepting_orders(self) -> bool:
        return self.active_workload < self.capacity_limit

    def ensure_accepting_orders(self) -> None:
        """FR-13, A-03: a hub at its capacity limit takes no new orders until one is marked Ready."""
        if not self.is_accepting_orders():
            raise DomainError(
                f"{self.name} is at capacity ({self.active_workload}/{self.capacity_limit} orders). "
                "The order stays Pending: accept it when an order is marked Ready, or reject it with a reason."
            )

    def is_delivery_eligible(self, distance_km: float) -> bool:
        return distance_km <= self.max_delivery_distance_km

    def estimate_road_distance_km(self, latitude: float, longitude: float) -> float:
        # shortcut: haversine x fixed road factor; replace with a map DistanceCalculationGateway when available.
        lat1, lon1, lat2, lon2 = map(math.radians, (self.latitude, self.longitude, latitude, longitude))
        a = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
        return round(2 * 6371 * math.asin(math.sqrt(a)) * ROAD_DISTANCE_FACTOR, 2)

    def calculate_delivery_fee(self, distance_km: float) -> float:
        """FR-07/FR-08: block out-of-range addresses, otherwise apply the distance-based fee schedule."""
        if not self.is_delivery_eligible(distance_km):
            raise DomainError(
                f"The address is about {distance_km} km from {self.name}, beyond its "
                f"{self.max_delivery_distance_km} km delivery range. Change the address or choose another hub."
            )
        return next(fee for limit_km, fee in DELIVERY_FEE_SCHEDULE if distance_km <= limit_km)


@dataclass
class Brand:
    brand_id: str
    name: str
    is_archived: bool = False

    def validate(self) -> None:
        if not self.name.strip():
            raise DomainError("Brand name is required.")


@dataclass
class MenuItem:
    menu_item_id: str
    brand_id: str
    name: str
    description: str
    base_price: float
    is_archived: bool = False

    def validate(self) -> None:
        if not self.name.strip():
            raise DomainError("Menu item name is required.")
        if self.base_price <= 0:
            raise DomainError("Base price must be greater than 0.")


@dataclass
class HubMenuItem:
    """Association class between Hub and MenuItem."""

    hub_menu_item_id: str
    hub_id: str
    menu_item_id: str
    availability: ItemAvailability
    updated_at: str

    def is_available(self) -> bool:
        return self.availability == ItemAvailability.AVAILABLE
