"""Domain enumerations aligned with design diagrams and DB schema."""

from enum import Enum


class OrderStatus(str, Enum):
    PENDING = "Pending"
    ACCEPTED = "Accepted"
    PREPARING = "Preparing"
    READY = "Ready"
    IN_DELIVERY = "InDelivery"
    DELIVERED = "Delivered"
    REJECTED = "Rejected"
    FAILED = "Failed"
    CANCELLED = "Cancelled"


class PaymentMethod(str, Enum):
    COD = "COD"
    ONLINE = "Online"


class PaymentStatus(str, Enum):
    UNPAID = "Unpaid"
    PAID = "Paid"
    DISCREPANCY = "Discrepancy"  # UC4 3.2a: COD cash differs from the amount due; unresolved until office review
    REFUNDED = "Refunded"


class DeliveryStatus(str, Enum):
    ASSIGNED = "Assigned"
    IN_DELIVERY = "InDelivery"
    DELIVERED = "Delivered"
    FAILED = "Failed"


class ItemAvailability(str, Enum):
    AVAILABLE = "Available"
    UNAVAILABLE = "Unavailable"


class ReviewStatus(str, Enum):
    OPEN = "Open"
    RESOLVED = "Resolved"


class DiscountType(str, Enum):
    PERCENTAGE = "Percentage"
    FIXED_AMOUNT = "FixedAmount"


class CustomerType(str, Enum):
    LOCAL = "LOCAL"
    FOREIGN_TOURIST = "FOREIGN_TOURIST"
