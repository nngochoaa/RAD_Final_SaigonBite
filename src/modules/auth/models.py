"""Roles, use cases and the CRUD permission matrix, copied row by row from the Workbook sheet "CRUD Check".

A role may do an operation (C/R/U/D) on an entity only inside the use cases listed in its cell.
So reading orders is allowed for Kitchen Staff in "Confirm or Reject an Incoming Order",
but not in "Produce Management Reports", which only the Manager may run.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, FrozenSet, Tuple


class Role:
    CUSTOMER = "customer"
    KITCHEN_STAFF = "kitchen_staff"
    SHIPPER = "shipper"
    ADMIN = "admin"
    MANAGER = "manager"
    OFFICE_STAFF = "office_staff"


ROLE_LABELS = {
    Role.CUSTOMER: "Customer",
    Role.KITCHEN_STAFF: "Kitchen Staff",
    Role.SHIPPER: "Shipper",
    Role.ADMIN: "Administrator",
    Role.MANAGER: "Manager",
    Role.OFFICE_STAFF: "Office Staff",
}


class UseCase:
    # Main use cases
    PLACE_ORDER = "Place an Order"
    CONFIRM_REJECT = "Confirm or Reject an Incoming Order"
    PREPARE_ORDER = "Prepare an Order and Mark It Ready"
    DELIVER_ORDER = "Deliver an Order"
    MANAGE_CATALOGUE = "Manage Brands and Menu Items"
    REPORTS = "Produce Management Reports"
    # Supporting use cases (kept so the matrix matches the sheet; only MANAGE_AVAILABILITY has pages so far)
    MANAGE_CUSTOMER = "Register customer and manage addresses"
    TRACK_ORDER = "Track an order"
    CANCEL_EDIT_ORDER = "Cancel or edit an order"
    PAY_ORDER = "Pay for an order"
    HANDLE_COMPLAINT = "Handle a complaint and decide on a refund"
    MANAGE_AVAILABILITY = "Manage menu item availability at a hub"
    MANAGE_HUBS = "Manage hubs and kitchen capacity"
    MANAGE_VOUCHERS = "Manage vouchers"
    MANAGE_ACCOUNTS = "Manage user accounts"
    RESOLVE_COD = "Resolve COD discrepancy"


OPERATIONS = ("C", "R", "U", "D")
OPERATION_LABELS = {"C": "create", "R": "read", "U": "update", "D": "delete or archive"}

Cell = Dict[str, FrozenSet[str]]


def _row(role: str, entity: str, create=(), read=(), update=(), delete=()) -> Tuple[Tuple[str, str], Cell]:
    return (role, entity), dict(zip(OPERATIONS, map(frozenset, (create, read, update, delete))))


U = UseCase
CRUD_CHECK: Dict[Tuple[str, str], Cell] = dict([
    _row(Role.CUSTOMER, "Customer", [U.MANAGE_CUSTOMER], [U.MANAGE_CUSTOMER], [U.MANAGE_CUSTOMER], [U.MANAGE_CUSTOMER]),
    _row(Role.CUSTOMER, "Order", [U.PLACE_ORDER], [U.PLACE_ORDER, U.TRACK_ORDER], [U.CANCEL_EDIT_ORDER], [U.CANCEL_EDIT_ORDER]),
    _row(Role.CUSTOMER, "OrderItem", [U.PLACE_ORDER], [U.PLACE_ORDER], [U.CANCEL_EDIT_ORDER], [U.CANCEL_EDIT_ORDER]),
    _row(Role.CUSTOMER, "Payment", [U.PLACE_ORDER], [U.PLACE_ORDER], [U.PAY_ORDER]),
    _row(Role.CUSTOMER, "Complaint", [U.HANDLE_COMPLAINT], [U.HANDLE_COMPLAINT]),

    _row(Role.KITCHEN_STAFF, "Order", [], [U.CONFIRM_REJECT, U.PREPARE_ORDER], [U.CONFIRM_REJECT, U.PREPARE_ORDER], [U.CONFIRM_REJECT]),
    _row(Role.KITCHEN_STAFF, "OrderItem", [], [U.CONFIRM_REJECT, U.PREPARE_ORDER], [U.CONFIRM_REJECT, U.PREPARE_ORDER]),
    _row(Role.KITCHEN_STAFF, "MenuItem", [], [U.CONFIRM_REJECT, U.MANAGE_AVAILABILITY], [U.MANAGE_AVAILABILITY]),

    _row(Role.SHIPPER, "Order", [], [U.DELIVER_ORDER], [U.DELIVER_ORDER], [U.DELIVER_ORDER]),
    # Delivery is created by the system when the kitchen marks an order ready, not by the shipper.
    _row(Role.SHIPPER, "Delivery", [], [U.DELIVER_ORDER], [U.DELIVER_ORDER], [U.DELIVER_ORDER]),
    _row(Role.SHIPPER, "Payment", [], [U.DELIVER_ORDER], [U.DELIVER_ORDER]),

    _row(Role.ADMIN, "Brand", [U.MANAGE_CATALOGUE], [U.MANAGE_CATALOGUE], [U.MANAGE_CATALOGUE], [U.MANAGE_CATALOGUE]),
    _row(Role.ADMIN, "MenuItem", [U.MANAGE_CATALOGUE], [U.MANAGE_CATALOGUE], [U.MANAGE_CATALOGUE], [U.MANAGE_CATALOGUE]),
    _row(Role.ADMIN, "Hub", [U.MANAGE_HUBS], [U.MANAGE_HUBS], [U.MANAGE_HUBS], [U.MANAGE_HUBS]),
    _row(Role.ADMIN, "Voucher", [U.MANAGE_VOUCHERS], [U.MANAGE_VOUCHERS, U.PLACE_ORDER], [U.MANAGE_VOUCHERS, U.PLACE_ORDER], [U.MANAGE_VOUCHERS]),
    _row(Role.ADMIN, "UserAccount", [U.MANAGE_ACCOUNTS], [U.MANAGE_ACCOUNTS], [U.MANAGE_ACCOUNTS], [U.MANAGE_ACCOUNTS]),

    _row(Role.MANAGER, "Order", [], [U.REPORTS]),
    _row(Role.MANAGER, "Delivery", [], [U.REPORTS]),
    _row(Role.MANAGER, "Payment", [], [U.REPORTS]),

    _row(Role.OFFICE_STAFF, "Complaint", [], [U.HANDLE_COMPLAINT], [U.HANDLE_COMPLAINT], [U.HANDLE_COMPLAINT]),
    # The sheet's "Order & Payment" row, split into its two entities.
    _row(Role.OFFICE_STAFF, "Order", [], [U.HANDLE_COMPLAINT, U.RESOLVE_COD], [U.HANDLE_COMPLAINT, U.RESOLVE_COD], [U.HANDLE_COMPLAINT]),
    _row(Role.OFFICE_STAFF, "Payment", [], [U.HANDLE_COMPLAINT, U.RESOLVE_COD], [U.HANDLE_COMPLAINT, U.RESOLVE_COD], [U.HANDLE_COMPLAINT]),
])


def is_allowed(role: str, use_case: str, entity: str, operation: str) -> bool:
    return use_case in CRUD_CHECK.get((role, entity), {}).get(operation, ())


@dataclass(frozen=True)
class SignedInUser:
    role: str
    user_id: str  # id in the role's own table, e.g. customers.customer_id or kitchen_staff.staff_id
    full_name: str
    username: str = ""

    @property
    def role_label(self) -> str:
        return ROLE_LABELS[self.role]

    def can(self, use_case: str, entity: str, operation: str) -> bool:
        return is_allowed(self.role, use_case, entity, operation)
