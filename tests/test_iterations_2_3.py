"""Scenario tests for Iteration 2 (ordering -> kitchen) and Iteration 3 (catalogue + full ordering rules).

Run from the project folder:  python -m unittest discover -s tests -v
Each test gets a fresh SQLite database built from src/infrastructure/database/schema.sql + seed.sql.
To run them on MySQL instead (docker compose up db), set MYSQL_HOST=127.0.0.1, MYSQL_USER=root,
MYSQL_PASSWORD=root: each test then rebuilds a separate database named saigonbite_test.
"""

from __future__ import annotations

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

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import main  # noqa: E402
import uvicorn  # noqa: E402
import modules.ordering.service as ordering_service  # noqa: E402
import infrastructure.database.connection as db  # noqa: E402
from modules.catalogue.service import CatalogueManagementController  # noqa: E402
from modules.kitchen.service import OrderPreparationController  # noqa: E402
from modules.ordering.service import IncomingOrderController, PlaceOrderController  # noqa: E402
from modules.catalogue.crud import HubMenuItemRepository  # noqa: E402
from modules.ordering.crud import PaymentRepository  # noqa: E402
from infrastructure.database.connection import ensure_database_initialized  # noqa: E402
from shared.common import DomainError  # noqa: E402

NOW = "2026-12-07 12:00:00"


class SeededDatabaseTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        path = Path(self._tmp.name) / "test.db"
        patches = [
            mock.patch.object(db, "DEFAULT_DB_PATH", path),
            mock.patch.object(ordering_service, "vn_now", return_value=NOW),  # voucher dates are time-dependent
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


class HttpSmokeTest(SeededDatabaseTest):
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

    def get(self, path: str) -> str:
        with urllib.request.urlopen(self.base + path) as response:
            return response.read().decode("utf-8")

    def test_pages_render(self):
        for path in ["/", "/place-order?customer_id=cust-local-01&hub_id=hub-q1", "/incoming-orders?staff_id=staff-q1-01",
                     "/kitchen?staff_id=staff-q1-01", "/catalogue", "/deliveries", "/reports", "/health"]:
            with self.subTest(path=path):
                self.assertTrue(self.get(path))

    def test_post_action_redirects_with_message(self):
        data = urllib.parse.urlencode({"staff_id": "staff-q1-01", "order_id": "ord-001"}).encode()
        page = urllib.request.urlopen(self.base + "/incoming-orders/accept", data=data).read().decode("utf-8")
        self.assertIn("Order ord-001 accepted.", page)

    def test_preview_then_confirm_through_http(self):
        fields = self.order_form(action="preview")
        page = urllib.request.urlopen(self.base + "/place-order", data=urllib.parse.urlencode(fields).encode()).read().decode()
        self.assertIn("Price breakdown", page)
        self.assertIn('name="quoted_total" value="182000"', page)
        fields.update(action="confirm", quoted_total="182000")
        page = urllib.request.urlopen(self.base + "/place-order", data=urllib.parse.urlencode(fields).encode()).read().decode()
        self.assertIn("placed and sent to the hub", page)


if __name__ == "__main__":
    unittest.main()
