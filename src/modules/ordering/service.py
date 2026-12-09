"""Service - Ordering (place an order; confirm or reject an incoming order)."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from modules.catalogue.crud import HubMenuItemRepository, HubRepository
from modules.kitchen.crud import KitchenStaffRepository
from modules.ordering.crud import CustomerRepository, OrderRepository, PaymentRepository, VoucherRepository
from infrastructure.config import settings
from infrastructure.database.connection import UnitOfWork
from modules.catalogue.models import Hub
from modules.ordering.models import Customer, Order, SURCHARGE_VND, Voucher, allocate_discount, calculate_total
from shared.common import DomainError, new_id, vn_now
from modules.ordering.schemas import parse_quantity
from shared.enums import CustomerType, ItemAvailability, OrderStatus, PaymentMethod, PaymentStatus

Conn = Optional[sqlite3.Connection]
MAX_ADDRESS = 300
DB_TIME = "%Y-%m-%d %H:%M:%S"  # how the database stores times (vn_now)


def _to_customer(row: Dict) -> Customer:
    return Customer(row["customer_id"], row["full_name"], row["preferred_language"], CustomerType(row["customer_type"]))


class PlaceOrderController:
    """UC1: browse a hub's menu, price the cart (FR-03) and submit a Pending order."""

    def __init__(self) -> None:
        self.customers = CustomerRepository()
        self.hubs = HubRepository()
        self.hub_items = HubMenuItemRepository()
        self.vouchers = VoucherRepository()
        self.orders = OrderRepository()
        self.payments = PaymentRepository()

    def get_form_data(self, customer_id: str = "", hub_id: str = "") -> Dict:
        customer_row = self.customers.find_by_id(customer_id) if customer_id else None
        hub = self.hubs.find_by_id(hub_id) if hub_id else None
        customer = _to_customer(customer_row) if customer_row else None
        return {
            "hubs": self.hubs.find_all(),
            "customer": customer_row,
            "hub": hub,
            "menu": self.hub_items.find_orderable_for_hub(hub_id) if hub else [],
            "addresses": self.customers.find_addresses(customer_id) if customer else [],
            "payment_methods": [m.value for m in customer.get_allowed_payment_methods()] if customer else [],
            "online_options": customer.get_online_payment_options() if customer else [],
            "vouchers": self.vouchers.find_active(),
            "incentive": self._incentives().get(hub_id),
            "quieter_hubs": self.quieter_hubs(hub_id) if hub and not Hub(**hub).is_accepting_orders() else [],
        }

    def _incentives(self, conn: Conn = None) -> Dict[str, Dict]:
        """FR-09: a hub's own active voucher is the incentive to order from that hub."""
        now = vn_now()
        return {v["hub_id"]: v for v in self.vouchers.find_active(conn) if v["hub_id"] and v["valid_until"] >= now}

    def quieter_hubs(self, hub_id: str, conn: Conn = None) -> List[Dict]:
        """6.1a (FR-09, FR-13): hubs still taking orders, quiet hubs and hubs with an incentive first."""
        incentives = self._incentives(conn)
        hubs = [{**h, "incentive": incentives.get(h["hub_id"])} for h in self.hubs.find_all(conn)
                if h["hub_id"] != hub_id and Hub(**h).is_accepting_orders()]
        return sorted(hubs, key=lambda h: (not h["is_quiet_hub"], h["incentive"] is None,
                                           h["active_workload"] / h["capacity_limit"]))

    def _hub_full_message(self, hub: Hub, conn: Conn) -> str:
        message = f"{hub.name} is at full capacity and is not taking new orders right now."
        others = self.quieter_hubs(hub.hub_id, conn)
        if others:
            best = others[0]
            message += f" Order from {best['name']} instead"
            message += f" and use code {best['incentive']['code']} for a discount." if best["incentive"] else "."
        return message

    def quote(self, form: Dict[str, str], conn: Conn = None) -> Dict:
        """Price the cart. Raises DomainError for anything that blocks the order (FR-07, unavailable items...).

        An ineligible voucher does not block the quote: it is reported in voucher_error (A-01, exception 4.1a).
        """
        customer_row = self.customers.find_by_id(form.get("customer_id", ""), conn)
        hub_row = self.hubs.find_by_id(form.get("hub_id", ""), conn)
        if customer_row is None or hub_row is None:
            raise DomainError("Choose a customer and a hub first.")
        customer = _to_customer(customer_row)
        hub = Hub(**hub_row)
        if not hub.is_accepting_orders():  # 6.1a, FR-13: checked again inside place_order's transaction
            raise DomainError(self._hub_full_message(hub, conn))

        menu = {m["hub_menu_item_id"]: m for m in self.hub_items.find_orderable_for_hub(hub.hub_id, conn)}
        lines: List[Dict] = []
        for key, value in form.items():
            if not key.startswith("qty_") or not value.strip():
                continue
            quantity = parse_quantity(value)
            if quantity == 0:
                continue
            item = menu.get(key[len("qty_"):])
            if item is None:
                raise DomainError("An item in the cart is no longer available at this hub. Please review the cart.")
            lines.append({**item, "quantity": quantity, "line_total": quantity * item["base_price"]})
        if not lines:
            raise DomainError("Add at least one item to the order.")

        new_address = form.get("new_address", "").strip()
        if len(new_address) > MAX_ADDRESS:
            raise DomainError(f"The delivery address is too long (at most {MAX_ADDRESS} characters).")
        if new_address:
            # A new address is saved with the order (place_order); customers may be somewhere new each time.
            # shortcut: no geocoding, so it takes the hub's coordinates (base delivery fee, never out of range);
            # add a map pin or a geocoding API (DistanceCalculationGateway) for real distances.
            address = {"address_id": None, "full_address": new_address, "latitude": hub.latitude, "longitude": hub.longitude}
        else:
            address = next(
                (a for a in self.customers.find_addresses(customer.customer_id, conn) if a["address_id"] == form.get("address_id")),
                None,
            )
        if address is None:
            raise DomainError("Choose a saved delivery address or enter a new one.")
        contact = form.get("contact", "").strip()
        if not contact:
            raise DomainError("Enter a contact for the shipper: a phone number, or your hotel and room.")

        method = form.get("payment_method", "")
        if method not in [m.value for m in customer.get_allowed_payment_methods()]:
            raise DomainError("Choose a payment method.")
        online_option = form.get("online_option", "") if method == PaymentMethod.ONLINE else ""
        if method == PaymentMethod.ONLINE and online_option not in customer.get_online_payment_options():
            raise DomainError("Choose an online payment option.")

        distance_km = hub.estimate_road_distance_km(address["latitude"], address["longitude"])
        delivery_fee = hub.calculate_delivery_fee(distance_km)  # raises when out of range (FR-07)
        item_subtotal = sum(line["line_total"] for line in lines)

        voucher_code = form.get("voucher_code", "").strip()
        voucher, allocations, voucher_error = self._apply_voucher(voucher_code, customer, hub, lines, conn)
        voucher_discount = sum(allocations)
        for line, share in zip(lines, allocations):
            line["allocated_discount"] = share

        return {
            "customer_id": customer.customer_id,
            "hub_id": hub.hub_id,
            "hub_name": hub.name,
            "address": address,
            "contact": contact,
            "distance_km": distance_km,
            "lines": lines,
            "item_subtotal": item_subtotal,
            "delivery_fee": delivery_fee,
            "surcharge": SURCHARGE_VND,
            "voucher_code": voucher_code,
            "voucher_id": voucher.voucher_id if voucher else None,
            "voucher_discount": voucher_discount,
            "voucher_error": voucher_error,
            "total_amount": calculate_total(item_subtotal, delivery_fee, SURCHARGE_VND, voucher_discount),
            "payment_method": method,
            "online_option": online_option,
        }

    def _apply_voucher(
        self, code: str, customer: Customer, hub: Hub, lines: List[Dict], conn: Conn
    ) -> Tuple[Optional[Voucher], List[float], Optional[str]]:
        no_discount = [0.0] * len(lines)
        if not code:
            return None, no_discount, None
        row = self.vouchers.find_by_code(code, conn)
        if row is None:
            return None, no_discount, f"Voucher code {code} does not exist."
        voucher = Voucher(**row)
        eligible = [line["line_total"] if voucher.brand_id in (None, line["brand_id"]) else 0.0 for line in lines]
        total_used, customer_used = self.vouchers.count_usages(voucher.voucher_id, customer.customer_id, conn)
        try:
            voucher.check_eligibility(vn_now(), hub.hub_id, sum(eligible), total_used, customer_used)
        except DomainError as error:
            return None, no_discount, str(error)
        return voucher, allocate_discount(eligible, voucher.calculate_discount(sum(eligible))), None

    def place_order(self, form: Dict[str, str]) -> str:
        """Re-price and save the order in one transaction (6.1-6.3). Returns the new order id."""
        with UnitOfWork() as uow:
            quote = self.quote(form, uow.conn)  # re-verifies availability and price inside the transaction
            if quote["voucher_error"]:
                raise DomainError(quote["voucher_error"] + " Remove the code to order without a discount.")
            if form.get("quoted_total") != f"{quote['total_amount']:.0f}":
                raise DomainError("The price changed since you reviewed it. Please review the new price and confirm again.")

            now = vn_now()
            if quote["address"]["address_id"] is None:
                first = not self.customers.find_addresses(quote["customer_id"], uow.conn)
                quote["address"]["address_id"] = new_id("addr")
                self.customers.add_address(uow.conn, {**quote["address"], "customer_id": quote["customer_id"],
                                                      "is_default": 1 if first else 0})
            order_id = new_id("ord")
            order = {
                "order_id": order_id,
                "customer_id": quote["customer_id"],
                "hub_id": quote["hub_id"],
                "voucher_id": quote["voucher_id"],
                "delivery_address_id": quote["address"]["address_id"],
                "status": OrderStatus.PENDING.value,
                "placed_at": now,
                "delivery_address": quote["address"]["full_address"],
                "delivery_contact": quote["contact"],
                "distance_km": quote["distance_km"],
                "item_subtotal": quote["item_subtotal"],
                "delivery_fee": quote["delivery_fee"],
                "surcharge": quote["surcharge"],
                "voucher_discount": quote["voucher_discount"],
                "total_amount": quote["total_amount"],
            }
            items = [
                {
                    "order_item_id": new_id("oi"),
                    "order_id": order_id,
                    "menu_item_id": line["menu_item_id"],
                    "hub_menu_item_id": line["hub_menu_item_id"],
                    "item_name_at_order": line["name"],  # snapshot (A-08 / FR-24)
                    "quantity": line["quantity"],
                    "unit_price_at_order": line["base_price"],
                    "allocated_discount": line["allocated_discount"],
                }
                for line in quote["lines"]
            ]
            self.orders.insert(uow.conn, order, items)

            online = quote["payment_method"] == PaymentMethod.ONLINE
            # shortcut: the online payment gateway is simulated and always approves; the decline path (6.2a)
            # needs a real OnlinePaymentGateway.
            self.payments.insert(
                uow.conn,
                {
                    "payment_id": new_id("pay"),
                    "order_id": order_id,
                    "method": quote["payment_method"],
                    "status": (PaymentStatus.PAID if online else PaymentStatus.UNPAID).value,
                    "amount_due": quote["total_amount"],
                    "amount_collected": quote["total_amount"] if online else None,
                    "transaction_ref": new_id(quote["online_option"].split("/")[0].upper()) if online else None,
                    "paid_at": now if online else None,
                },
            )
            if quote["voucher_id"]:
                self.vouchers.insert_usage(
                    uow.conn,
                    {
                        "usage_id": new_id("vu"),
                        "voucher_id": quote["voucher_id"],
                        "customer_id": quote["customer_id"],
                        "order_id": order_id,
                        "used_at": now,
                    },
                )
        return order_id


def load_order_for_staff(conn: sqlite3.Connection, staff_id: str, order_id: str) -> Order:
    """Kitchen staff may only act on orders at their own hub."""
    staff = KitchenStaffRepository().find_by_id(staff_id)
    row = OrderRepository().find_by_id(order_id, conn)
    if staff is None or row is None or row["hub_id"] != staff["hub_id"]:
        raise DomainError("That order was not found at your hub.")
    return Order(**row)


def minutes_since(timestamp: Optional[str], now: str) -> int:
    if not timestamp:
        return 0
    elapsed = datetime.strptime(now, DB_TIME) - datetime.strptime(timestamp, DB_TIME)
    return max(0, int(elapsed.total_seconds() // 60))


def refund_online_payment(conn: sqlite3.Connection, order_id: str) -> Optional[float]:
    """FR-30: give back an online payment of an order the hub did not take. Returns the amount refunded."""
    payments = PaymentRepository()
    payment = payments.find_by_order(order_id, conn)
    if payment and payment["method"] == PaymentMethod.ONLINE and payment["status"] == PaymentStatus.PAID:
        # shortcut: refund is recorded locally; call a RefundGateway here once a provider exists.
        payments.mark_refunded(conn, payment["payment_id"], payment["amount_due"], vn_now())
        return payment["amount_due"]
    return None


def cancel_overdue_orders(hub_id: str) -> List[str]:
    """UC2 temporal event (A-10): cancel the hub's Pending orders left without a decision past the confirmation
    timeout and refund online payments. Runs whenever kitchen staff open a page or decide on an order.
    shortcut: no scheduler, so an overdue order is cancelled when the kitchen next uses the app; add a timed job
    (and the customer notification) once the app runs as a service."""
    timeout = settings.ORDER_CONFIRMATION_TIMEOUT_MINUTES
    cutoff = (datetime.strptime(vn_now(), DB_TIME) - timedelta(minutes=timeout)).strftime(DB_TIME)
    orders = OrderRepository()
    with UnitOfWork() as uow:
        overdue = [Order(**row) for row in orders.find_pending_placed_before(hub_id, cutoff, uow.conn)]
        for order in overdue:
            order.cancel_for_timeout(timeout)
            orders.save_progress(uow.conn, order)
            refund_online_payment(uow.conn, order.order_id)
    return [order.order_id for order in overdue]


def staff_queue(staff_id: str, statuses: List[str]) -> Dict:
    """Shared loader for the kitchen pages (UC2, UC3, item availability): the staff member's hub, its order
    counts for the tabs, and its orders (with items and minutes waited) in the given states."""
    staff_repo, orders = KitchenStaffRepository(), OrderRepository()
    staff = staff_repo.find_by_id(staff_id) if staff_id else None
    data: Dict = {"staff": staff, "hub": None, "orders": [], "counts": {}, "timed_out": []}
    if staff is None:
        return data
    data["timed_out"] = cancel_overdue_orders(staff["hub_id"])
    data["hub"] = HubRepository().find_by_id(staff["hub_id"])
    counts = orders.count_for_hub(staff["hub_id"])
    data["counts"] = {"incoming": counts.get(OrderStatus.PENDING.value, 0),
                      "active": counts.get(OrderStatus.ACCEPTED.value, 0) + counts.get(OrderStatus.PREPARING.value, 0)}
    data["orders"] = orders.find_by_hub_and_status(staff["hub_id"], statuses) if statuses else []
    items = orders.find_items([o["order_id"] for o in data["orders"]])
    now = vn_now()
    for order in data["orders"]:
        order["items"] = items.get(order["order_id"], [])
        order["waiting_min"] = minutes_since(order["placed_at"], now)
        order["accepted_min"] = minutes_since(order["accepted_at"], now)
        order["cooking_min"] = minutes_since(order["preparation_started_at"], now)
    return data


class IncomingOrderController:
    """UC2: accept a Pending order while the hub has capacity (FR-13), or reject it with a reason and refund
    online payments (FR-12, FR-30)."""

    def __init__(self) -> None:
        self.orders = OrderRepository()
        self.payments = PaymentRepository()
        self.hubs = HubRepository()

    def get_queue(self, staff_id: str, selected_id: str = "") -> Dict:
        """Pending orders, oldest first, with the checks kitchen staff make before deciding (FR-11).
        A full hub blocks acceptance (see accept); the other checks guide the staff member's decision."""
        data = staff_queue(staff_id, [OrderStatus.PENDING.value])
        data["timeout_minutes"] = settings.ORDER_CONFIRMATION_TIMEOUT_MINUTES
        hub = data["hub"]
        for order in data["orders"]:
            unavailable = [i["item_name_at_order"] for i in order["items"] if i["availability"] != ItemAvailability.AVAILABLE]
            order["checks"] = {
                "unavailable_items": unavailable,
                "delivery_ok": order["distance_km"] <= hub["max_delivery_distance_km"],
                "slots_left": max(0, hub["capacity_limit"] - hub["active_workload"]),
            }
        data["selected"] = next((o for o in data["orders"] if o["order_id"] == selected_id), None) or (
            data["orders"][0] if data["orders"] else None)
        return data

    def _cancel_overdue_at_staff_hub(self, staff_id: str) -> None:
        staff = KitchenStaffRepository().find_by_id(staff_id)
        if staff:
            cancel_overdue_orders(staff["hub_id"])  # an order past the timeout can no longer be accepted (A-10)

    def accept(self, staff_id: str, order_id: str) -> str:
        self._cancel_overdue_at_staff_hub(staff_id)
        with UnitOfWork() as uow:
            order = load_order_for_staff(uow.conn, staff_id, order_id)
            order.accept(vn_now())
            hub = Hub(**self.hubs.find_by_id(order.hub_id, uow.conn))
            hub.ensure_accepting_orders()  # UC2 2.1a; checked inside the write lock, so two staff cannot overfill
            self.orders.save_progress(uow.conn, order)
        return (f"Order {order_id} accepted. "
                f"Hub workload is now {hub.active_workload + 1}/{hub.capacity_limit}.")

    def reject(self, staff_id: str, order_id: str, reason: str) -> str:
        self._cancel_overdue_at_staff_hub(staff_id)
        with UnitOfWork() as uow:
            order = load_order_for_staff(uow.conn, staff_id, order_id)
            order.reject(reason)
            self.orders.save_progress(uow.conn, order)
            refunded = refund_online_payment(uow.conn, order_id)  # FR-30
        if refunded:
            return f"Order {order_id} rejected. Online payment of {refunded:,.0f} VND refunded."
        return f"Order {order_id} rejected."
