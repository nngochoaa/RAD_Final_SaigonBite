"""Models - Ordering: entities and their business rules."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from shared.common import DomainError
from shared.enums import CustomerType, DiscountType, OrderStatus, PaymentMethod, PaymentStatus
from modules.kitchen.models import StockIssue
from modules.delivery.models import Delivery
from modules.reporting.models import ItemRefund


@dataclass
class Customer:
    """Abstract customer supertype mapped via Class Table Inheritance."""

    customer_id: str
    full_name: str
    preferred_language: str
    customer_type: CustomerType

    def get_allowed_payment_methods(self) -> List[PaymentMethod]:
        # FR-06: COD is offered to both customer types.
        return [PaymentMethod.COD, PaymentMethod.ONLINE]

    def get_online_payment_options(self) -> List[str]:
        # FR-06: online options differ by customer type.
        if self.customer_type == CustomerType.LOCAL:
            return ["MoMo", "VNPay"]
        return ["Visa/Mastercard"]


@dataclass
class LocalCustomer(Customer):
    phone_number: str = ""
    district: str = ""
    loyalty_points: int = 0


@dataclass
class ForeignTourist(Customer):
    nationality: str = ""
    passport_number: str = ""
    email: str = ""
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
    hub_id: Optional[str] = None
    brand_id: Optional[str] = None

    def check_eligibility(
        self, now: str, hub_id: str, eligible_subtotal: float, total_used: int, customer_used: int
    ) -> None:
        """FR-05 / A-01. eligible_subtotal = cart items the voucher applies to (its brand, or all items)."""
        if not self.is_active:
            raise DomainError(f"Voucher {self.code} is no longer active.")
        if not self.valid_from <= now <= self.valid_until:
            raise DomainError(f"Voucher {self.code} is only valid from {self.valid_from[:10]} to {self.valid_until[:10]}.")
        if self.hub_id and self.hub_id != hub_id:
            raise DomainError(f"Voucher {self.code} is not valid at this hub.")
        if self.brand_id and eligible_subtotal == 0:
            raise DomainError(f"Voucher {self.code} only applies to a brand that is not in your cart.")
        if eligible_subtotal < self.min_item_subtotal:
            raise DomainError(f"Voucher {self.code} needs an item subtotal of at least {self.min_item_subtotal:,.0f} VND.")
        if total_used >= self.total_usage_limit:
            raise DomainError(f"Voucher {self.code} has reached its usage limit.")
        if customer_used >= self.per_customer_limit:
            raise DomainError(f"You have already used voucher {self.code} the maximum number of times.")

    def calculate_discount(self, eligible_subtotal: float) -> float:
        if self.discount_type == DiscountType.PERCENTAGE:
            discount = eligible_subtotal * self.discount_value / 100
        else:
            discount = self.discount_value
        return float(round(min(discount, eligible_subtotal)))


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

    def __post_init__(self) -> None:
        self.method, self.status = PaymentMethod(self.method), PaymentStatus(self.status)
        self.office_review_required = bool(self.office_review_required)

    def record_cod_collection(self, amount: float, shipper_id: str, now: str, reason: str = "") -> None:
        """FR-19, FR-20, A-06: matched cash makes the payment Paid; a difference needs a reason and keeps it
        unresolved in Discrepancy status for office reconciliation (UC4 3.2a)."""
        if self.method != PaymentMethod.COD:
            return  # paid online: nothing to collect
        if amount < 0:
            raise DomainError("The amount collected cannot be negative.")
        if amount != self.amount_due:
            if not reason.strip():
                raise DomainError(f"Collected {amount:,.0f} VND but {self.amount_due:,.0f} VND is due: enter the reason.")
            self.discrepancy_reason, self.office_review_required = reason.strip(), True
            self.status = PaymentStatus.DISCREPANCY
        else:
            self.status, self.paid_at = PaymentStatus.PAID, now
        self.amount_collected, self.collected_by_shipper_id, self.collected_at = amount, shipper_id, now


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

    def __post_init__(self) -> None:
        self.status = OrderStatus(self.status)

    def _transition_to(self, target: OrderStatus) -> None:
        if not self.can_transition_to(target):
            raise DomainError(f"Order {self.order_id} is {self.status.value} and cannot be changed to {target.value}.")
        self.status = target

    def accept(self, now: str) -> None:
        self._transition_to(OrderStatus.ACCEPTED)
        self.accepted_at = now

    def reject(self, reason: str) -> None:
        if not reason.strip():
            raise DomainError("A rejection reason is required.")  # FR-12
        self._transition_to(OrderStatus.REJECTED)
        self.rejection_reason = reason.strip()

    def cancel_for_timeout(self, timeout_minutes: int) -> None:
        """A-10: the kitchen gave no decision within the confirmation timeout."""
        if self.status != OrderStatus.PENDING:
            raise DomainError(f"Order {self.order_id} is {self.status.value}; only a Pending order can time out.")
        self._transition_to(OrderStatus.CANCELLED)
        self.rejection_reason = f"No kitchen response within {timeout_minutes} minutes (timeout)"

    def start_preparation(self, now: str, preparation_paused: bool = False) -> None:
        self._ensure_not_paused(preparation_paused)
        self._transition_to(OrderStatus.PREPARING)
        self.preparation_started_at = now

    def mark_ready(self, now: str, preparation_paused: bool = False) -> None:
        self._ensure_not_paused(preparation_paused)
        self._transition_to(OrderStatus.READY)
        self.ready_at = now

    def start_delivery(self) -> None:
        self._transition_to(OrderStatus.IN_DELIVERY)  # FR-17

    def mark_delivered(self, now: str) -> None:
        self._transition_to(OrderStatus.DELIVERED)  # FR-18
        self.delivered_at = now

    def mark_failed(self) -> None:
        self._transition_to(OrderStatus.FAILED)  # FR-21

    def _ensure_not_paused(self, preparation_paused: bool) -> None:
        if preparation_paused:  # A-04: an open stock issue pauses preparation until office review
            raise DomainError(f"Order {self.order_id} is paused by an open stock issue awaiting office review.")

    def can_transition_to(self, target: OrderStatus) -> bool:
        allowed = {
            OrderStatus.PENDING: {OrderStatus.ACCEPTED, OrderStatus.REJECTED, OrderStatus.CANCELLED},
            OrderStatus.ACCEPTED: {OrderStatus.PREPARING, OrderStatus.CANCELLED},
            OrderStatus.PREPARING: {OrderStatus.READY, OrderStatus.CANCELLED},
            OrderStatus.READY: {OrderStatus.IN_DELIVERY},
            OrderStatus.IN_DELIVERY: {OrderStatus.DELIVERED, OrderStatus.FAILED},
        }
        return target in allowed.get(self.status, set())


# Surcharge rule (FR-03) has not been defined by the client yet.
SURCHARGE_VND = 0.0  # shortcut: flat 0 until the client agrees a surcharge rule; apply it here.


def calculate_total(item_subtotal: float, delivery_fee: float, surcharge: float, voucher_discount: float) -> float:
    return item_subtotal + delivery_fee + surcharge - voucher_discount


def allocate_discount(line_totals: List[float], discount: float) -> List[float]:
    """Split an order-level voucher discount across lines in proportion to their totals (kept for net sales, A-09).

    Lines the voucher does not apply to should be passed as 0. Rounding remainder goes to the largest line.
    """
    base = sum(line_totals)
    if not discount or not base:
        return [0.0] * len(line_totals)
    shares = [float(round(discount * total / base)) for total in line_totals]
    largest = line_totals.index(max(line_totals))
    shares[largest] += discount - sum(shares)
    return shares
