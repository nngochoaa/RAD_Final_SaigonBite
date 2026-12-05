"""Core persistent domain entities across SaigonBite subsystems."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from .enums import (
    CustomerType,
    DeliveryStatus,
    DiscountType,
    ItemAvailability,
    OrderStatus,
    PaymentMethod,
    PaymentStatus,
    ReviewStatus,
)


@dataclass
class Customer:
    """Abstract customer supertype mapped via Class Table Inheritance."""

    customer_id: str
    full_name: str
    preferred_language: str
    customer_type: CustomerType

    def get_allowed_payment_methods(self) -> List[PaymentMethod]:
        return [PaymentMethod.ONLINE]


@dataclass
class LocalCustomer(Customer):
    phone_number: str = ""
    district: str = ""
    loyalty_points: int = 0

    def get_allowed_payment_methods(self) -> List[PaymentMethod]:
        return [PaymentMethod.COD, PaymentMethod.ONLINE]


@dataclass
class ForeignTourist(Customer):
    nationality: str = ""
    passport_number: str = ""
    hotel_name: Optional[str] = None
    preferred_currency: str = "VND"


@dataclass
class DeliveryAddress:
    address_id: str
    customer_id: str
    full_address: str
    latitude: float
    longitude: float
    is_default: bool = False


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

    def is_delivery_eligible(self, distance_km: float) -> bool:
        return distance_km <= self.max_delivery_distance_km


@dataclass
class KitchenStaff:
    staff_id: str
    hub_id: str
    full_name: str


@dataclass
class Shipper:
    shipper_id: str
    full_name: str
    phone_number: str


@dataclass
class Brand:
    brand_id: str
    name: str
    is_archived: bool = False


@dataclass
class MenuItem:
    menu_item_id: str
    brand_id: str
    name: str
    description: str
    base_price: float
    is_archived: bool = False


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


@dataclass
class Voucher:
    voucher_id: str
    code: str
    discount_type: DiscountType
    discount_value: float
    valid_from: str
    valid_until: str
    min_item_subtotal: float
    total_usage_limit: int
    per_customer_limit: int
    is_active: bool = True


@dataclass
class StockIssue:
    issue_id: str
    order_item_id: str
    reported_by_staff_id: str
    reason: str
    reported_at: str
    review_status: ReviewStatus = ReviewStatus.OPEN

    def is_open(self) -> bool:
        return self.review_status == ReviewStatus.OPEN


@dataclass
class ItemRefund:
    refund_id: str
    order_item_id: str
    amount: float
    recorded_at: str
    reason: str


@dataclass
class OrderItem:
    order_item_id: str
    order_id: str
    menu_item_id: str
    item_name_at_order: str
    quantity: int
    unit_price_at_order: float
    allocated_discount: float = 0.0
    hub_menu_item_id: Optional[str] = None
    stock_issues: List[StockIssue] = field(default_factory=list)
    refunds: List[ItemRefund] = field(default_factory=list)

    def get_line_total(self) -> float:
        return max(0.0, self.quantity * self.unit_price_at_order - self.allocated_discount)


@dataclass
class Payment:
    payment_id: str
    order_id: str
    method: PaymentMethod
    status: PaymentStatus
    amount_due: float
    amount_collected: Optional[float] = None
    collected_by_shipper_id: Optional[str] = None
    transaction_ref: Optional[str] = None
    paid_at: Optional[str] = None
    collected_at: Optional[str] = None
    discrepancy_reason: Optional[str] = None
    office_review_required: bool = False
    refunded_amount: float = 0.0
    refunded_at: Optional[str] = None


@dataclass
class Delivery:
    delivery_id: str
    order_id: str
    shipper_id: str
    status: DeliveryStatus
    picked_up_at: Optional[str] = None
    delivered_at: Optional[str] = None
    failed_at: Optional[str] = None
    failure_reason: Optional[str] = None
    contact_attempts: int = 0
    office_review_required: bool = False


@dataclass
class Order:
    order_id: str
    customer_id: str
    hub_id: str
    status: OrderStatus
    placed_at: str
    delivery_address: str
    delivery_contact: str
    distance_km: float
    item_subtotal: float
    delivery_fee: float
    surcharge: float
    voucher_discount: float
    total_amount: float
    voucher_id: Optional[str] = None
    delivery_address_id: Optional[str] = None
    accepted_at: Optional[str] = None
    preparation_started_at: Optional[str] = None
    ready_at: Optional[str] = None
    delivered_at: Optional[str] = None
    rejection_reason: Optional[str] = None
    items: List[OrderItem] = field(default_factory=list)
    payment: Optional[Payment] = None
    delivery: Optional[Delivery] = None

    def can_transition_to(self, target: OrderStatus) -> bool:
        allowed = {
            OrderStatus.PENDING: {OrderStatus.ACCEPTED, OrderStatus.REJECTED, OrderStatus.CANCELLED},
            OrderStatus.ACCEPTED: {OrderStatus.PREPARING, OrderStatus.CANCELLED},
            OrderStatus.PREPARING: {OrderStatus.READY, OrderStatus.CANCELLED},
            OrderStatus.READY: {OrderStatus.IN_DELIVERY},
            OrderStatus.IN_DELIVERY: {OrderStatus.DELIVERED, OrderStatus.FAILED},
        }
        return target in allowed.get(self.status, set())
