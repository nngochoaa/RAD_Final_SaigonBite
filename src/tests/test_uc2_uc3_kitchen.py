"""UC2 and UC3 exception flows: a full hub blocks acceptance (2.1a), an unanswered order times out (A-10),
a stock issue pauses the order (3.1).

Run from the project folder:  python -m unittest discover -s src/tests -v
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # src/

import test_iterations_2_3 as base  # noqa: E402  (imported as a module so its tests are not collected twice)
from modules.kitchen.service import OrderPreparationController  # noqa: E402
from modules.ordering.service import IncomingOrderController  # noqa: E402
from unittest import mock  # noqa: E402

import modules.ordering.service as ordering_service  # noqa: E402
from shared.common import DomainError  # noqa: E402

# Seed: hub-q1 (capacity 10) has ord-001 Pending, ord-004 Preparing (oi-004b = Com Tam Suon, hmi-q1-03),
# ord-005 Preparing and paused by an open stock issue. staff-q1-01 / hung.le works at hub-q1.


class KitchenRulesTest(base.SeededDatabaseTest):
    def status(self, order_id: str) -> str:
        return self.query("SELECT status FROM orders WHERE order_id = ?", (order_id,))[0]["status"]

    def workload(self) -> int:
        return self.query("SELECT COUNT(*) AS n FROM orders WHERE hub_id = 'hub-q1' "
                          "AND status IN ('Accepted', 'Preparing')")[0]["n"]

    def set_capacity(self, limit: int) -> None:
        conn = base.db.get_connection()
        conn.execute("UPDATE hubs SET capacity_limit = ? WHERE hub_id = 'hub-q1'", (limit,))
        conn.commit()
        conn.close()

    # UC2 2.1a (FR-13, A-03)
    def test_full_hub_blocks_acceptance_and_the_order_stays_pending(self):
        self.set_capacity(self.workload())
        with self.assertRaisesRegex(DomainError, "at capacity"):
            IncomingOrderController().accept("staff-q1-01", "ord-001")
        self.assertEqual(self.status("ord-001"), "Pending")

    def test_hub_with_a_free_slot_accepts_and_reports_the_new_workload(self):
        before = self.workload()
        second = self.place()  # placed while the hub still takes orders (UC1 6.1a blocks it once full)
        self.set_capacity(before + 1)
        message = IncomingOrderController().accept("staff-q1-01", "ord-001")
        self.assertEqual(self.status("ord-001"), "Accepted")
        self.assertIn(f"{before + 1}/{before + 1}", message)
        with self.assertRaisesRegex(DomainError, "at capacity"):  # that order took the last slot
            IncomingOrderController().accept("staff-q1-01", second)

    # UC2 temporal event (A-10): seed ord-001 (COD) and ord-002 (paid online) were placed two days before NOW
    def timeout(self, minutes: int = 15):
        return mock.patch.object(ordering_service.settings, "ORDER_CONFIRMATION_TIMEOUT_MINUTES", minutes)

    def test_unanswered_orders_are_cancelled_and_online_payment_refunded(self):
        recent = self.place()  # placed at NOW, still inside the timeout
        with self.timeout():
            queue = IncomingOrderController().get_queue("staff-q1-01")
        self.assertEqual(sorted(queue["timed_out"]), ["ord-001", "ord-002"])
        self.assertEqual([o["order_id"] for o in queue["orders"]], [recent])
        for order_id in ("ord-001", "ord-002"):
            row = self.query("SELECT status, rejection_reason FROM orders WHERE order_id = ?", (order_id,))[0]
            self.assertEqual(row["status"], "Cancelled")
            self.assertIn("within 15 minutes (timeout)", row["rejection_reason"])
        payments = {r["order_id"]: r for r in self.query("SELECT * FROM payments WHERE order_id IN ('ord-001', 'ord-002')")}
        self.assertEqual((payments["ord-002"]["status"], payments["ord-002"]["refunded_amount"]), ("Refunded", 179000))
        self.assertEqual(payments["ord-001"]["status"], "Unpaid")  # COD: nothing to give back

    def test_order_past_the_timeout_can_no_longer_be_accepted(self):
        with self.timeout(), self.assertRaisesRegex(DomainError, "Cancelled"):
            IncomingOrderController().accept("staff-q1-01", "ord-001")
        self.assertEqual(self.status("ord-001"), "Cancelled")

    # UC3 3.1 (FR-15, FR-16, A-04)
    def test_stock_issue_pauses_the_order_and_sells_out_the_dish(self):
        message = OrderPreparationController().report_stock_issue("staff-q1-01", "ord-004", "oi-004b", "Pork ran out")
        self.assertIn("paused", message)
        issue = self.query("SELECT * FROM stock_issues WHERE order_item_id = 'oi-004b'")[0]
        self.assertEqual((issue["review_status"], issue["reason"], issue["reported_by_staff_id"]),
                         ("Open", "Pork ran out", "staff-q1-01"))
        availability = self.query("SELECT availability FROM hub_menu_items WHERE hub_menu_item_id = 'hmi-q1-03'")
        self.assertEqual(availability[0]["availability"], "Unavailable")
        with self.assertRaisesRegex(DomainError, "paused"):
            OrderPreparationController().mark_ready("staff-q1-01", "ord-004")
        queue = OrderPreparationController().get_queue("staff-q1-01")
        self.assertTrue(next(o for o in queue["orders"] if o["order_id"] == "ord-004")["paused"])
        self.assertEqual(self.status("ord-004"), "Preparing")  # still counts toward the hub workload (FR-28)

    def test_stock_issue_is_refused_when_the_rules_are_broken(self):
        controller = OrderPreparationController()
        cases = [
            (("staff-q1-01", "ord-004", "oi-004b", "  "), "Say what ran out"),
            (("staff-q1-01", "ord-004", "oi-005a", "Out"), "Choose an item of order ord-004"),
            (("staff-q3-01", "ord-004", "oi-004b", "Out"), "not found at your hub"),
            (("staff-q1-01", "ord-001", "oi-001a", "Out"), "only accepted or preparing"),
            (("staff-q1-01", "ord-005", "oi-005a", "Out"), "already waiting for office review"),
        ]
        for args, error in cases:
            with self.subTest(error=error), self.assertRaisesRegex(DomainError, error):
                controller.report_stock_issue(*args)
        self.assertEqual(len(self.query("SELECT * FROM stock_issues")), 2)  # only the two seeded issues


class KitchenPagesTest(base.LiveServerTest):
    def test_kitchen_staff_report_a_stock_issue_from_the_board(self):
        self.assertIn("Report an item out of stock", self.call("/kitchen", as_user=base.KITCHEN)[1])
        status, page = self.call("/kitchen/stock-issue",
                                 {"order_id": "ord-004", "order_item_id": "oi-004b", "reason": "Pork ran out"}, base.KITCHEN)
        self.assertEqual(status, 200)
        self.assertIn("Order ord-004 is paused", page)
        self.assertEqual(self.call("/kitchen/stock-issue",
                                   {"order_id": "ord-004", "order_item_id": "oi-004a", "reason": "x"}, base.MANAGER)[0], 403)

    def test_incoming_page_reports_orders_cancelled_by_the_timeout(self):
        with mock.patch.object(ordering_service.settings, "ORDER_CONFIRMATION_TIMEOUT_MINUTES", 15):
            page = self.call("/incoming-orders", as_user=base.KITCHEN)[1]
        self.assertIn("Cancelled after 15 minutes without a decision", page)
        self.assertIn("ord-001, ord-002", page)

    def test_accept_button_is_disabled_when_the_hub_is_full(self):
        conn = base.db.get_connection()
        conn.execute("UPDATE hubs SET capacity_limit = 2 WHERE hub_id = 'hub-q1'")  # seeded workload is 2
        conn.commit()
        conn.close()
        page = self.call("/incoming-orders?order_id=ord-001", as_user=base.KITCHEN)[1]
        self.assertIn('disabled title="The hub is at capacity"', page)


if __name__ == "__main__":
    unittest.main()
