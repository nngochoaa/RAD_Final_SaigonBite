"""Scenario tests for Iteration 2 (ordering -> kitchen) and Iteration 3 (catalogue + full ordering rules).

Run from the project folder:  python -m unittest discover -s src/tests -v
Each test gets a fresh SQLite database built from src/infrastructure/database/schema.sql + seed.sql.
To run them on MySQL instead (docker compose up db), set MYSQL_HOST=127.0.0.1, MYSQL_USER=root,
MYSQL_PASSWORD=root: each test then rebuilds a separate database named saigonbite_test.
"""

from __future__ import annotations

import http.cookiejar
import re
import socket
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # src/

import main  # noqa: E402
import uvicorn  # noqa: E402
import modules.ordering.service as ordering_service  # noqa: E402
import infrastructure.database.connection as db  # noqa: E402
from modules.auth.dependencies import SESSION_COOKIE  # noqa: E402
from modules.auth.navigation import MENU  # noqa: E402
from modules.auth.passwords import hash_password, verify_password  # noqa: E402
from modules.auth.session import make_token, read_token  # noqa: E402
from modules.auth.models import CRUD_CHECK, ROLE_LABELS, Role, UseCase, is_allowed  # noqa: E402
from modules.catalogue.service import CatalogueManagementController  # noqa: E402
from modules.kitchen.service import OrderPreparationController  # noqa: E402
from modules.ordering.service import IncomingOrderController, PlaceOrderController  # noqa: E402
from modules.catalogue.crud import HubMenuItemRepository  # noqa: E402
from modules.ordering.crud import PaymentRepository  # noqa: E402
from infrastructure.database.connection import ensure_database_initialized  # noqa: E402
from shared.common import DomainError  # noqa: E402

NOW = "2026-12-07 12:00:00"
# Usernames of seeded accounts, one per role (seed.sql); every demo account has this password
PASSWORD = "SaigonBite@2026"
CUSTOMER, KITCHEN, SHIPPER = "anh.nguyen", "hung.le", "phuoc.nguyen"
ADMIN, MANAGER, OFFICE = "khai.tran", "linh.hoang", "truc.ngo"


class SeededDatabaseTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        path = Path(self._tmp.name) / "test.db"
        patches = [
            mock.patch.object(db, "DEFAULT_DB_PATH", path),
            mock.patch.object(ordering_service, "vn_now", return_value=NOW),  # voucher dates are time-dependent
            # the seed's Pending orders were placed days before NOW; tests of the A-10 timeout set it themselves
            mock.patch.object(ordering_service.settings, "ORDER_CONFIRMATION_TIMEOUT_MINUTES", 10 ** 6),
        ]
        if db.MYSQL is not None:
            patches.append(mock.patch.object(db, "MYSQL", {**db.MYSQL, "database": "saigonbite_test"}))
            server = db.MySQLConnection(**{k: v for k, v in db.MYSQL.items() if k != "database"})
            server.execute("DROP DATABASE IF EXISTS saigonbite_test")
            server.execute("CREATE DATABASE saigonbite_test")
            server.close()
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        ensure_database_initialized(path)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def query(self, sql: str, params=()):
        return db.query_all(sql, params)

    def order_form(self, **overrides):
        form = {
            "customer_id": "cust-local-01",
            "hub_id": "hub-q1",
            "address_id": "addr-01",
            "contact": "0901234567",
            "payment_method": "COD",
            "online_option": "",
            "voucher_code": "",
            "qty_hmi-q1-01": "2",  # Pho Tai Lan Dac Biet, 85,000
        }
        form.update(overrides)
        return form

    def place(self, **overrides) -> str:
        controller_ = PlaceOrderController()
        form = self.order_form(**overrides)
        form["quoted_total"] = f"{controller_.quote(form)['total_amount']:.0f}"
        return controller_.place_order(form)


class Iteration2OrderingToKitchenTest(SeededDatabaseTest):
    def test_full_scenario_place_accept_prepare_ready(self):
        order_id = self.place()
        order = self.query("SELECT * FROM orders WHERE order_id = ?", (order_id,))[0]
        self.assertEqual(order["status"], "Pending")
        self.assertEqual(order["item_subtotal"], 170000)
        payment = PaymentRepository().find_by_order(order_id)
        self.assertEqual((payment["method"], payment["status"]), ("COD", "Unpaid"))
        item = self.query("SELECT * FROM order_items WHERE order_id = ?", (order_id,))[0]
        self.assertEqual((item["item_name_at_order"], item["unit_price_at_order"], item["quantity"]),
                         ("Pho Tai Lan Dac Biet", 85000, 2))

        IncomingOrderController().accept("staff-q1-01", order_id)
        OrderPreparationController().start_preparation("staff-q1-01", order_id)
        message = OrderPreparationController().mark_ready("staff-q1-01", order_id)
        order = self.query("SELECT * FROM orders WHERE order_id = ?", (order_id,))[0]
        self.assertEqual(order["status"], "Ready")
        self.assertTrue(order["accepted_at"] and order["preparation_started_at"] and order["ready_at"])
        self.assertIn("workload", message)

    def test_online_order_is_paid(self):
        order_id = self.place(customer_id="cust-tour-01", address_id="addr-03", contact="+1-415-555-0192",
                              payment_method="Online", online_option="Visa/Mastercard")
        payment = PaymentRepository().find_by_order(order_id)
        self.assertEqual(payment["status"], "Paid")
        self.assertTrue(payment["transaction_ref"].startswith("VISA-"))

    def test_reject_requires_reason(self):
        with self.assertRaisesRegex(DomainError, "reason is required"):
            IncomingOrderController().reject("staff-q1-01", "ord-001", "  ")
        self.assertEqual(self.query("SELECT status FROM orders WHERE order_id = 'ord-001'")[0]["status"], "Pending")

    def test_reject_online_paid_order_refunds(self):
        message = IncomingOrderController().reject("staff-q1-01", "ord-002", "Out of beef")
        self.assertIn("refunded", message)
        order = self.query("SELECT status, rejection_reason FROM orders WHERE order_id = 'ord-002'")[0]
        self.assertEqual((order["status"], order["rejection_reason"]), ("Rejected", "Out of beef"))
        payment = PaymentRepository().find_by_order("ord-002")
        self.assertEqual((payment["status"], payment["refunded_amount"]), ("Refunded", 179000))

    def test_reject_cod_order_has_no_refund(self):
        IncomingOrderController().reject("staff-q1-01", "ord-001", "Hub closing")
        self.assertEqual(PaymentRepository().find_by_order("ord-001")["status"], "Unpaid")

    def test_staff_cannot_act_on_another_hubs_order(self):
        with self.assertRaisesRegex(DomainError, "not found at your hub"):
            IncomingOrderController().accept("staff-q3-01", "ord-001")

    def test_only_pending_orders_can_be_accepted(self):
        with self.assertRaisesRegex(DomainError, "cannot be changed to Accepted"):
            IncomingOrderController().accept("staff-q3-01", "ord-003")  # already Accepted

    def test_invalid_kitchen_transition(self):
        with self.assertRaisesRegex(DomainError, "cannot be changed to Ready"):
            OrderPreparationController().mark_ready("staff-q3-01", "ord-003")  # Accepted, not Preparing

    def test_paused_order_cannot_be_marked_ready(self):
        with self.assertRaisesRegex(DomainError, "paused"):
            OrderPreparationController().mark_ready("staff-q1-01", "ord-005")
        queue = OrderPreparationController().get_queue("staff-q1-01")
        self.assertTrue(next(o for o in queue["orders"] if o["order_id"] == "ord-005")["paused"])


class Iteration3OrderingRulesTest(SeededDatabaseTest):
    def test_price_breakdown(self):
        quote = PlaceOrderController().quote(self.order_form(address_id="addr-01"))
        self.assertEqual(quote["item_subtotal"], 170000)
        self.assertEqual(quote["delivery_fee"], 12000)  # ~0.44 km -> first fee band
        self.assertEqual(quote["total_amount"], 170000 + 12000 + quote["surcharge"])

    def test_fee_grows_with_distance(self):
        quote = PlaceOrderController().quote(
            self.order_form(customer_id="cust-tour-02", address_id="addr-04", contact="+81")
        )
        self.assertGreater(quote["distance_km"], 3)
        self.assertEqual(quote["delivery_fee"], 20000)

    def test_out_of_range_address_is_blocked(self):
        form = self.order_form(customer_id="cust-tour-02", hub_id="hub-bt", address_id="addr-04", contact="+81",
                               **{"qty_hmi-q1-01": "", "qty_hmi-bt-01": "1"})
        with self.assertRaisesRegex(DomainError, "delivery range"):
            PlaceOrderController().quote(form)

    def test_address_must_belong_to_customer(self):
        with self.assertRaisesRegex(DomainError, "delivery address"):
            PlaceOrderController().quote(self.order_form(address_id="addr-02"))

    def test_new_address_is_saved_with_the_order(self):
        order_id = self.place(new_address="Room 512, Hotel Majestic, 1 Dong Khoi, District 1")
        order = self.query("SELECT delivery_address_id, delivery_address, distance_km FROM orders WHERE order_id = ?", (order_id,))[0]
        saved = self.query("SELECT * FROM delivery_addresses WHERE address_id = ?", (order["delivery_address_id"],))[0]
        self.assertEqual(saved["customer_id"], "cust-local-01")
        self.assertEqual(saved["full_address"], order["delivery_address"])
        self.assertEqual(saved["is_default"], 0)  # the customer already had a default address
        self.assertEqual(order["distance_km"], 0)  # no geocoding yet: the hub's own coordinates
        with self.assertRaisesRegex(DomainError, "too long"):
            PlaceOrderController().quote(self.order_form(new_address="x" * 301))

    def test_unavailable_or_foreign_item_is_rejected(self):
        with self.assertRaisesRegex(DomainError, "no longer available"):
            PlaceOrderController().quote(self.order_form(**{"qty_hmi-q1-07": "1"}))  # Unavailable at hub-q1

    def test_percentage_voucher(self):
        quote = PlaceOrderController().quote(self.order_form(voucher_code="saigon10"))
        self.assertIsNone(quote["voucher_error"])
        self.assertEqual(quote["voucher_discount"], 17000)

    def test_voucher_below_minimum_is_reported_not_applied(self):
        quote = PlaceOrderController().quote(self.order_form(voucher_code="SAIGON10", **{"qty_hmi-q1-01": "1"}))
        self.assertIn("at least 100,000", quote["voucher_error"])
        self.assertEqual(quote["voucher_discount"], 0)

    def test_per_customer_limit(self):
        quote = PlaceOrderController().quote(
            self.order_form(customer_id="cust-tour-01", address_id="addr-03", voucher_code="WELCOME20K",
                            **{"qty_hmi-q1-01": "2"})
        )
        self.assertIn("maximum number of times", quote["voucher_error"])

    def test_hub_scoped_voucher(self):
        quote = PlaceOrderController().quote(self.order_form(voucher_code="QUIETBT"))
        self.assertIn("not valid at this hub", quote["voucher_error"])

    def test_brand_voucher_discounts_only_that_brand(self):
        # 1 x Pho (85,000, brand-pho) + 1 x Banh Mi (65,000, other brand); PHO15 = 15% of pho only
        quote = PlaceOrderController().quote(self.order_form(voucher_code="PHO15",
                                                             **{"qty_hmi-q1-01": "1", "qty_hmi-q1-05": "1"}))
        self.assertIsNone(quote["voucher_error"])
        self.assertEqual(quote["voucher_discount"], 12750)
        shares = {line["name"]: line["allocated_discount"] for line in quote["lines"]}
        self.assertEqual(shares["Banh Mi Thap Cam"], 0)

    def test_voucher_usage_recorded_and_limit_enforced(self):
        order_id = self.place(voucher_code="SAIGON10")  # cust-local-01's 3rd use, limit 3
        self.assertEqual(len(self.query("SELECT * FROM voucher_usages WHERE order_id = ?", (order_id,))), 1)
        items = self.query("SELECT SUM(allocated_discount) AS d FROM order_items WHERE order_id = ?", (order_id,))
        self.assertEqual(items[0]["d"], 17000)
        quote = PlaceOrderController().quote(self.order_form(voucher_code="SAIGON10"))
        self.assertIn("maximum number of times", quote["voucher_error"])

    def test_confirm_blocked_by_invalid_voucher(self):
        with self.assertRaisesRegex(DomainError, "Remove the code"):
            self.place(voucher_code="EXPIRED50")

    def test_confirm_blocked_when_price_changed_after_review(self):
        form = self.order_form(quoted_total="1")
        with self.assertRaisesRegex(DomainError, "price changed"):
            PlaceOrderController().place_order(form)


class Iteration3CatalogueTest(SeededDatabaseTest):
    def test_create_assign_and_order_new_item(self):
        catalogue = CatalogueManagementController()
        catalogue.save_brand("", "Bun Rieu Co Lan")
        brand_id = self.query("SELECT brand_id FROM brands WHERE name = 'Bun Rieu Co Lan'")[0]["brand_id"]
        catalogue.save_menu_item("", brand_id, "Bun Rieu Cua", "Crab noodle soup", "60000")
        item_id = self.query("SELECT menu_item_id FROM menu_items WHERE name = 'Bun Rieu Cua'")[0]["menu_item_id"]
        catalogue.assign_to_hub("hub-q1", item_id)
        menu = HubMenuItemRepository().find_orderable_for_hub("hub-q1")
        self.assertIn(item_id, [m["menu_item_id"] for m in menu])

    def test_validation(self):
        catalogue = CatalogueManagementController()
        with self.assertRaisesRegex(DomainError, "greater than 0"):
            catalogue.save_menu_item("", "brand-pho", "Free Pho", "", "0")
        with self.assertRaisesRegex(DomainError, "required"):
            catalogue.save_brand("", "   ")
        with self.assertRaisesRegex(DomainError, "already exists"):
            catalogue.save_brand("", "pho thin 13 lo duc")
        with self.assertRaisesRegex(DomainError, "already exists"):
            catalogue.save_menu_item("", "brand-pho", "PHO GA TA", "", "50000")
        with self.assertRaisesRegex(DomainError, "archived"):
            catalogue.save_menu_item("", "brand-legacy", "New Che", "", "30000")

    def test_unused_item_is_deleted(self):
        message = CatalogueManagementController().delete_menu_item("item-com-ga")
        self.assertIn("deleted", message)
        self.assertEqual(self.query("SELECT * FROM menu_items WHERE menu_item_id = 'item-com-ga'"), [])

    def test_ordered_item_is_archived_and_history_kept(self):
        catalogue = CatalogueManagementController()
        catalogue.save_menu_item("item-pho-bo", "brand-pho", "Pho Bo Moi", "renamed", "99000")
        message = catalogue.delete_menu_item("item-pho-bo")
        self.assertIn("archived", message)
        self.assertEqual(self.query("SELECT is_archived FROM menu_items WHERE menu_item_id = 'item-pho-bo'")[0]["is_archived"], 1)
        self.assertNotIn("item-pho-bo", [m["menu_item_id"] for m in HubMenuItemRepository().find_orderable_for_hub("hub-q1")])
        offerings = self.query("SELECT DISTINCT availability FROM hub_menu_items WHERE menu_item_id = 'item-pho-bo'")
        self.assertEqual(offerings, [{"availability": "Unavailable"}])
        history = self.query("SELECT DISTINCT item_name_at_order, unit_price_at_order FROM order_items WHERE menu_item_id = 'item-pho-bo'")
        self.assertEqual(history, [{"item_name_at_order": "Pho Tai Lan Dac Biet", "unit_price_at_order": 85000}])
        with self.assertRaisesRegex(DomainError, "no longer available"):
            PlaceOrderController().quote(self.order_form())  # hmi-q1-01 is the archived pho

    def test_brand_delete_vs_archive(self):
        catalogue = CatalogueManagementController()
        catalogue.save_brand("", "Temporary Brand")
        brand_id = self.query("SELECT brand_id FROM brands WHERE name = 'Temporary Brand'")[0]["brand_id"]
        self.assertIn("deleted", catalogue.delete_brand(brand_id))
        self.assertIn("archived", catalogue.delete_brand("brand-banhmi"))
        self.assertEqual(
            self.query("SELECT DISTINCT is_archived FROM menu_items WHERE brand_id = 'brand-banhmi'"), [{"is_archived": 1}]
        )

    def test_unassign_removes_item_from_hub_menu(self):
        CatalogueManagementController().unassign_from_hub("hub-q1", "item-banh-mi")
        menu = HubMenuItemRepository().find_orderable_for_hub("hub-q1")
        self.assertNotIn("item-banh-mi", [m["menu_item_id"] for m in menu])


class DatabaseUpgradeTest(SeededDatabaseTest):
    def test_columns_added_later_are_added_and_filled(self):
        conn = db.get_connection()  # rebuild foreign_tourists as it was before the email column existed
        conn.execute("CREATE TABLE ft_old AS SELECT customer_id, nationality, passport_number, hotel_name, "
                     "preferred_currency FROM foreign_tourists")
        conn.execute("DROP TABLE foreign_tourists")
        conn.execute("ALTER TABLE ft_old RENAME TO foreign_tourists")
        conn.commit()
        conn.close()
        ensure_database_initialized(db.DEFAULT_DB_PATH)
        self.assertEqual(self.query("SELECT email FROM foreign_tourists WHERE customer_id = 'cust-tour-01'")[0]["email"],
                         "emily.carter@example.com")

    def test_tables_added_later_are_created_with_their_seed_rows(self):
        conn = db.get_connection()
        conn.execute("DROP TABLE managers")  # as in a database made before managers existed
        conn.execute("UPDATE orders SET status = 'Accepted' WHERE order_id = 'ord-001'")
        conn.commit()
        conn.close()
        ensure_database_initialized(db.DEFAULT_DB_PATH)
        self.assertEqual(self.query("SELECT manager_id FROM managers"), [{"manager_id": "manager-01"}])
        # existing tables keep their data and are not seeded again
        self.assertEqual(self.query("SELECT status FROM orders WHERE order_id = 'ord-001'")[0]["status"], "Accepted")


class LiveServerTest(SeededDatabaseTest):
    """Runs the real app with uvicorn; requests can carry the signed session cookie of a seeded account."""

    def setUp(self) -> None:
        super().setUp()
        with socket.socket() as probe:  # pick a free port
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        self.server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=port, log_level="warning"))
        thread = threading.Thread(target=self.server.run, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(setattr, self.server, "should_exit", True)
        deadline = time.time() + 10
        while not self.server.started:
            self.assertLess(time.time(), deadline, "uvicorn did not start")
            time.sleep(0.05)
        self.base = f"http://127.0.0.1:{port}"

    def call(self, path: str, data=None, as_user: str = "", cookie: str = ""):
        """GET (or POST when data is given) as a signed-in username, following redirects.

        Returns (status, page); the final URL after redirects is left in self.last_url.
        """
        request = urllib.request.Request(self.base + path, urllib.parse.urlencode(data).encode() if data is not None else None)
        cookie = cookie or (make_token(as_user) if as_user else "")
        if cookie:
            request.add_header("Cookie", f"{SESSION_COOKIE}={cookie}")
        try:
            with urllib.request.urlopen(request) as response:
                self.last_url = response.url
                return response.status, response.read().decode("utf-8")
        except urllib.error.HTTPError as error:
            self.last_url = error.url
            return error.code, error.read().decode("utf-8")

    def browser(self):
        """A client that keeps cookies, like a real browser."""
        return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def sign_in(self, browser, username: str, password: str = PASSWORD, next_page: str = ""):
        form = urllib.parse.urlencode({"username": username, "password": password, "next": next_page}).encode()
        try:
            return browser.open(self.base + "/login", form)
        except urllib.error.HTTPError as error:
            return error


class HttpSmokeTest(LiveServerTest):
    def test_pages_render(self):
        for path, user in [("/", ""), ("/health", ""), ("/login", ""), ("/signup", ""), ("/place-order?hub_id=hub-q1", CUSTOMER),
                           ("/incoming-orders", KITCHEN), ("/kitchen", KITCHEN), ("/kitchen/menu", KITCHEN), ("/catalogue", ADMIN),
                           ("/deliveries", SHIPPER), ("/reports", MANAGER), ("/account", OFFICE)]:
            with self.subTest(path=path, user=user):
                self.assertEqual(self.call(path, as_user=user)[0], 200)

    def test_post_action_redirects_with_message(self):
        status, page = self.call("/incoming-orders/accept", {"order_id": "ord-001"}, KITCHEN)
        self.assertEqual(status, 200)
        self.assertIn("Order ord-001 accepted.", page)

    def test_preview_then_confirm_through_http(self):
        fields = self.order_form(action="preview")
        page = self.call("/place-order", fields, CUSTOMER)[1]
        self.assertIn("Price breakdown", page)
        self.assertIn('name="quoted_total" value="182000"', page)
        fields.update(action="confirm", quoted_total="182000")
        self.assertIn("placed and sent to the hub", self.call("/place-order", fields, CUSTOMER)[1])

    def test_landing_page_for_visitors_and_start_page_for_users(self):
        page = self.call("/")[1]
        for text in ("Sign in to order", 'href="/signup"', "Pho Ga Ta", "SaigonBite Binh Thanh Quiet Hub"):
            self.assertIn(text, page)
        self.assertNotIn("Che Thai Sau Rieng", page)  # archived dishes are not on the menu preview
        self.call("/", as_user=KITCHEN)
        self.assertTrue(self.last_url.endswith("/incoming-orders"))
        self.call("/", as_user=OFFICE)  # no pages for this role yet
        self.assertTrue(self.last_url.endswith("/account"))


class PermissionMatrixTest(unittest.TestCase):
    """The CRUD Check sheet: an operation is allowed only for the listed role and use case."""

    def test_cells_from_the_sheet(self):
        cases = [
            (Role.KITCHEN_STAFF, UseCase.CONFIRM_REJECT, "Order", "U", True),
            (Role.KITCHEN_STAFF, UseCase.REPORTS, "Order", "R", False),  # same entity, wrong use case
            (Role.KITCHEN_STAFF, UseCase.CONFIRM_REJECT, "Order", "C", False),
            (Role.MANAGER, UseCase.REPORTS, "Order", "R", True),
            (Role.MANAGER, UseCase.REPORTS, "Order", "U", False),  # read-only actor
            (Role.ADMIN, UseCase.MANAGE_CATALOGUE, "Brand", "D", True),
            (Role.CUSTOMER, UseCase.MANAGE_CATALOGUE, "Brand", "R", False),
            (Role.CUSTOMER, UseCase.PLACE_ORDER, "Order", "C", True),
            (Role.SHIPPER, UseCase.DELIVER_ORDER, "Delivery", "C", False),  # created by the system
        ]
        for role, use_case, entity, operation, expected in cases:
            with self.subTest(role=role, use_case=use_case, entity=entity, operation=operation):
                self.assertIs(is_allowed(role, use_case, entity, operation), expected)

    def test_every_actor_in_the_sheet_has_rows(self):
        self.assertEqual({role for role, _ in CRUD_CHECK}, set(ROLE_LABELS))
        self.assertEqual(len(CRUD_CHECK), 22)  # 21 sheet rows, "Order & Payment" split in two


class PasswordAndSessionTest(unittest.TestCase):
    def test_password_hash(self):
        stored = hash_password("secret-1")
        self.assertNotIn("secret-1", stored)
        self.assertTrue(verify_password("secret-1", stored))
        self.assertFalse(verify_password("secret-2", stored))
        self.assertFalse(verify_password("secret-1", "not-a-hash"))

    def test_session_token_is_signed_and_expires(self):
        self.assertEqual(read_token(make_token("khai.tran")), "khai.tran")
        forged = make_token("khai.tran").replace("khai.tran", "linh.hoang")
        self.assertIsNone(read_token(forged))
        self.assertIsNone(read_token(make_token("khai.tran", now=time.time() - 13 * 3600)))  # older than 12 hours
        self.assertIsNone(read_token("khai.tran"))


class AccessControlTest(LiveServerTest):
    """NFR-02: every operation the matrix does not allow is refused."""

    PAGES = {
        "/place-order": CUSTOMER,
        "/incoming-orders": KITCHEN,
        "/kitchen": KITCHEN,
        "/kitchen/menu": KITCHEN,
        "/deliveries": SHIPPER,
        "/catalogue": ADMIN,
        "/reports": MANAGER,
    }

    def test_signed_out_users_are_sent_to_sign_in(self):
        for path in [*self.PAGES, "/account"]:
            with self.subTest(path=path):
                status, page = self.call(path)
                self.assertEqual(status, 200)
                self.assertIn("/login?next=" + urllib.parse.quote(path, safe=""), self.last_url)
                self.assertIn('type="password"', page)

    def test_signed_out_actions_are_refused(self):
        self.assertEqual(self.call("/incoming-orders/accept", {"order_id": "ord-001"})[0], 401)
        self.assertEqual(self.query("SELECT status FROM orders WHERE order_id = 'ord-001'")[0]["status"], "Pending")

    def test_each_page_only_for_its_role(self):
        for path, owner in self.PAGES.items():
            for user in [CUSTOMER, KITCHEN, SHIPPER, ADMIN, MANAGER, OFFICE]:
                with self.subTest(path=path, user=user):
                    self.assertEqual(self.call(path, as_user=user)[0], 200 if user == owner else 403)

    def test_menu_shows_exactly_the_allowed_pages(self):
        for user in [CUSTOMER, KITCHEN, SHIPPER, ADMIN, MANAGER, OFFICE]:
            page = self.call("/account", as_user=user)[1]
            nav = page[page.index("<nav"):page.index("</nav>")]
            for path, _, _ in MENU:
                with self.subTest(user=user, path=path):
                    allowed = self.call(path, as_user=user)[0] == 200
                    self.assertEqual(f'href="{path}"' in nav, allowed)

    def test_refused_actions_change_nothing(self):
        actions = [
            ("/incoming-orders/accept", {"order_id": "ord-001"}, MANAGER),
            ("/incoming-orders/reject", {"order_id": "ord-001", "reason": "x"}, CUSTOMER),
            ("/kitchen/start", {"order_id": "ord-003"}, SHIPPER),
            ("/kitchen/menu/availability", {"hub_menu_item_id": "hmi-q1-01", "available": "0"}, ADMIN),
            ("/catalogue/brand/delete", {"brand_id": "brand-banhmi"}, CUSTOMER),
            ("/catalogue/item/save", {"brand_id": "brand-pho", "name": "New", "base_price": "1000"}, KITCHEN),
            ("/catalogue/hub-item/unassign", {"hub_id": "hub-q1", "menu_item_id": "mi-pho-01"}, MANAGER),
        ]
        before = self.snapshot()
        for path, data, user in actions:
            with self.subTest(path=path, user=user):
                self.assertEqual(self.call(path, data, user)[0], 403)
        self.assertEqual(self.snapshot(), before)

    def snapshot(self):
        return [self.query(f"SELECT * FROM {table}") for table in ("orders", "brands", "menu_items", "hub_menu_items")]

    def test_forged_or_stale_cookies_are_not_signed_in(self):
        for cookie in ["admin:admin-01", make_token(ADMIN)[:-1] + "0", make_token("nobody"),
                       make_token(ADMIN, now=time.time() - 13 * 3600)]:
            with self.subTest(cookie=cookie):
                self.call("/catalogue", cookie=cookie)
                self.assertIn("/login?next=", self.last_url)

    def test_locked_account_is_signed_out_and_cannot_sign_in(self):
        conn = db.get_connection()
        conn.execute("UPDATE user_accounts SET is_active = 0 WHERE username = ?", (ADMIN,))
        conn.commit()
        conn.close()
        self.call("/catalogue", as_user=ADMIN)
        self.assertIn("/login?next=", self.last_url)
        self.assertEqual(self.sign_in(self.browser(), ADMIN).code, 401)

    def test_customer_orders_only_for_themself(self):
        fields = self.order_form(customer_id="cust-local-02", action="preview")
        page = self.call("/place-order", fields, CUSTOMER)[1]
        fields.update(action="confirm", quoted_total=re.search(r'name="quoted_total" value="(\d+)"', page).group(1))
        self.assertIn("placed and sent to the hub", self.call("/place-order", fields, CUSTOMER)[1])
        newest = self.query("SELECT customer_id FROM orders ORDER BY placed_at DESC, order_id DESC LIMIT 1")[0]
        self.assertEqual(newest["customer_id"], "cust-local-01")

    def test_kitchen_staff_act_only_at_their_hub(self):
        self.call("/incoming-orders/accept", {"order_id": "ord-001"}, "mai.pham")  # hub-q3 staff; ord-001 is at hub-q1
        self.assertEqual(self.query("SELECT status FROM orders WHERE order_id = 'ord-001'")[0]["status"], "Pending")


class SignInTest(LiveServerTest):
    def test_sign_in_lands_on_start_page_then_sign_out(self):
        browser = self.browser()
        self.assertTrue(self.sign_in(browser, ADMIN).url.endswith("/catalogue"))
        self.assertIn("Khai", browser.open(self.base + "/catalogue").read().decode())
        self.assertIn("Signed out.", browser.open(self.base + "/logout", b"").read().decode())
        self.assertIn("/login?next=", browser.open(self.base + "/catalogue").url)

    def test_wrong_password_or_unknown_user(self):
        for username, password in [(ADMIN, "wrong"), ("nobody", PASSWORD)]:
            with self.subTest(username=username):
                refused = self.sign_in(self.browser(), username, password)
                self.assertEqual(refused.code, 401)
                self.assertIn("Wrong username, e-mail or password.", refused.read().decode())

    def test_returns_to_the_page_asked_for(self):
        browser = self.browser()
        self.assertIn("next=%2Fkitchen", browser.open(self.base + "/kitchen").url)
        self.assertTrue(self.sign_in(browser, KITCHEN, next_page="/kitchen").url.endswith("/kitchen"))

    def test_never_redirects_to_another_site(self):
        for next_page in ["https://evil.example/", "//evil.example/", "/\\evil.example"]:
            with self.subTest(next_page=next_page):
                self.assertTrue(self.sign_in(self.browser(), KITCHEN, next_page=next_page).url.startswith(self.base + "/"))


class SignUpTest(LiveServerTest):
    LOCAL = {"customer_kind": "local", "full_name": "Pham Thu Ha", "preferred_language": "vi", "phone": "0912 345 678",
             "district": "District 3", "username": "Thu.Ha", "password": "an-8+char-pass", "confirm_password": "an-8+char-pass"}
    TOURIST = {"customer_kind": "tourist", "full_name": "Lena Fischer", "preferred_language": "en", "email": "Lena@Example.com",
               "nationality": "Germany", "passport_number": "c01x 00t47", "username": "lena.f",
               "password": "an-8+char-pass", "confirm_password": "an-8+char-pass"}

    def sign_up(self, browser, base, **changes):
        try:
            return browser.open(self.base + "/signup", urllib.parse.urlencode({**base, **changes}).encode())
        except urllib.error.HTTPError as error:
            return error

    def test_local_customer_signs_up_then_orders_to_a_new_address(self):
        browser = self.browser()
        response = self.sign_up(browser, self.LOCAL)
        self.assertTrue(response.url.endswith("/place-order"))
        self.assertIn("Pham Thu Ha", response.read().decode())
        page = browser.open(self.base + "/place-order?hub_id=hub-q3").read().decode()
        self.assertIn('name="new_address"', page)  # no saved address yet, so they type one
        self.assertIn('value="0912345678"', page)  # their phone is the default contact
        self.assertEqual(self.query("SELECT COUNT(*) AS n FROM delivery_addresses a JOIN user_accounts u "
                                    "ON u.person_id = a.customer_id WHERE u.username = 'thu.ha'")[0]["n"], 0)
        self.assertTrue(self.sign_in(self.browser(), "thu.ha", "an-8+char-pass").url.endswith("/place-order"))

    def test_tourist_signs_up_and_signs_in_with_email_or_username(self):
        self.assertTrue(self.sign_up(self.browser(), self.TOURIST).url.endswith("/place-order"))
        row = self.query("SELECT c.customer_type, c.preferred_language, ft.email, ft.passport_number FROM foreign_tourists ft "
                         "JOIN customers c ON c.customer_id = ft.customer_id WHERE ft.nationality = 'Germany'")[0]
        self.assertEqual(row, {"customer_type": "FOREIGN_TOURIST", "preferred_language": "en",
                               "email": "lena@example.com", "passport_number": "C01X00T47"})
        for login in ("LENA@example.com ", "lena.f"):
            with self.subTest(login=login):
                self.assertTrue(self.sign_in(self.browser(), login, "an-8+char-pass").url.endswith("/place-order"))
        self.assertTrue(self.sign_in(self.browser(), "emily.carter@example.com", PASSWORD).url.endswith("/place-order"))
        self.assertEqual(self.sign_in(self.browser(), "lena@example.com", "wrong-password").code, 401)

    def test_rejects_bad_input_without_creating_anything(self):
        cases = [
            (self.LOCAL, {"username": "anh.nguyen"}, "That username is taken."),
            (self.LOCAL, {"phone": "0901234567"}, "This phone number already has an account."),
            (self.LOCAL, {"phone": "12345"}, "10-digit Vietnamese phone number"),
            (self.LOCAL, {"district": " "}, "Enter your district."),
            (self.LOCAL, {"username": "a@b"}, "Username: 3-30 characters"),
            (self.LOCAL, {"password": "short", "confirm_password": "short"}, "at least 8 characters"),
            (self.LOCAL, {"confirm_password": "something-else"}, "do not match"),
            (self.LOCAL, {"preferred_language": "fr"}, "Choose a language."),
            (self.LOCAL, {"customer_kind": "admin"}, "Choose local customer or foreign tourist."),
            (self.TOURIST, {"email": "emily.carter@example.com"}, "This e-mail already has an account."),
            (self.TOURIST, {"email": "not-an-email"}, "valid e-mail"),
            (self.TOURIST, {"passport_number": "12"}, "passport number"),
            (self.TOURIST, {"nationality": ""}, "Enter your nationality."),
        ]
        for base, changes, message in cases:
            with self.subTest(changes=changes):
                refused = self.sign_up(self.browser(), base, **changes)
                self.assertEqual(refused.code, 400)
                page = refused.read().decode()
                self.assertIn(message, page)
                self.assertNotIn("an-8+char-pass", page)  # passwords are never echoed back
        self.assertEqual(self.query("SELECT COUNT(*) AS n FROM customers")[0]["n"], 4)  # only the seeded ones


class KitchenWorkspaceTest(LiveServerTest):
    def availability(self, hub_menu_item_id):
        return self.query("SELECT availability FROM hub_menu_items WHERE hub_menu_item_id = ?", (hub_menu_item_id,))[0]["availability"]

    def test_sold_out_dish_leaves_the_customer_menu_until_back_in_stock(self):
        menu = lambda: self.call("/place-order?hub_id=hub-q1", as_user=CUSTOMER)[1]
        self.assertIn("Pho Ga Ta", menu())
        status, page = self.call("/kitchen/menu/availability", {"hub_menu_item_id": "hmi-q1-02", "available": "0"}, KITCHEN)
        self.assertIn("is now sold out", page)
        self.assertEqual(self.availability("hmi-q1-02"), "Unavailable")
        self.assertNotIn("Pho Ga Ta", menu())
        self.call("/kitchen/menu/availability", {"hub_menu_item_id": "hmi-q1-02", "available": "1"}, KITCHEN)
        self.assertEqual(self.availability("hmi-q1-02"), "Available")
        self.assertIn("Pho Ga Ta", menu())

    def test_only_own_hub_and_never_archived_dishes(self):
        page = self.call("/kitchen/menu/availability", {"hub_menu_item_id": "hmi-q3-01", "available": "0"}, KITCHEN)[1]
        self.assertIn("not offered at your hub", page)  # hung.le works at hub-q1
        self.assertEqual(self.availability("hmi-q3-01"), "Available")
        conn = db.get_connection()
        conn.execute("UPDATE menu_items SET is_archived = 1 WHERE menu_item_id = 'item-bun-cha'")
        conn.commit()
        conn.close()
        page = self.call("/kitchen/menu/availability", {"hub_menu_item_id": "hmi-q1-07", "available": "1"}, KITCHEN)[1]
        self.assertIn("archived by an administrator", page)
        self.assertEqual(self.availability("hmi-q1-07"), "Unavailable")

    def test_menu_board_lists_every_dish_of_the_hub(self):
        page = self.call("/kitchen/menu", as_user=KITCHEN)[1]
        for text in ("Hub menu availability", "Nem Lui Hue (4 pcs)", 'aria-checked="false"', "1 of 2 dishes available"):
            self.assertIn(text, page)
        self.assertNotIn("Com Tam Ga Nuong", page)  # offered at other hubs only

    def test_incoming_queue_shows_details_and_checks_of_the_chosen_order(self):
        page = self.call("/incoming-orders?order_id=ord-001", as_user=KITCHEN)[1]
        for text in ("Decision queue", "Item checklist", "Quick readiness", "Delivery eligible", "Accept order"):
            self.assertIn(text, page)
        conn = db.get_connection()
        conn.execute("UPDATE hub_menu_items SET availability = 'Unavailable' WHERE hub_id = 'hub-q1'")
        conn.commit()
        conn.close()
        self.assertIn("A check failed.", self.call("/incoming-orders?order_id=ord-001", as_user=KITCHEN)[1])


if __name__ == "__main__":
    unittest.main()
