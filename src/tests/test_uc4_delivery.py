"""UC4 Deliver an Order: tests derived from the post-conditions (pickup, delivery with COD, failed delivery).

Run from the project folder:  python -m unittest discover -s src/tests -v
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # src/

import test_iterations_2_3 as base  # noqa: E402  (imported as a module so its tests are not collected twice)
from modules.delivery.service import DeliverOrderController  # noqa: E402
from modules.kitchen.service import OrderPreparationController  # noqa: E402
from modules.ordering.service import IncomingOrderController  # noqa: E402
from shared.common import DomainError  # noqa: E402

# Seed: ord-006 Ready + COD 162,000, assigned to shipper-02; ord-007 InDelivery + paid online, shipper-01.


class DeliverOrderTest(base.SeededDatabaseTest):
    def row(self, table: str, order_id: str):
        return self.query(f"SELECT * FROM {table} WHERE order_id = ?", (order_id,))[0]

    def test_ready_order_is_assigned_to_the_least_busy_shipper(self):
        message = OrderPreparationController().mark_ready("staff-q1-01", "ord-004")
        delivery = self.row("deliveries", "ord-004")
        self.assertEqual((delivery["shipper_id"], delivery["status"]), ("shipper-03", "Assigned"))  # 0 open deliveries
        self.assertIn("Bui Van Khoa", message)

    def test_pickup_moves_order_and_delivery_to_in_delivery(self):
        DeliverOrderController().confirm_pickup("shipper-02", "ord-006")
        self.assertEqual(self.row("orders", "ord-006")["status"], "InDelivery")
        delivery = self.row("deliveries", "ord-006")
        self.assertEqual(delivery["status"], "InDelivery")
        self.assertTrue(delivery["picked_up_at"])

    def test_cod_delivered_with_the_full_amount(self):
        controller = DeliverOrderController()
        controller.confirm_pickup("shipper-02", "ord-006")
        self.assertEqual(controller.confirm_delivery("shipper-02", "ord-006", "162000"), "Order ord-006 delivered.")
        order, payment = self.row("orders", "ord-006"), self.row("payments", "ord-006")
        self.assertEqual(order["status"], "Delivered")
        self.assertTrue(order["delivered_at"])
        self.assertEqual((payment["status"], payment["amount_collected"], payment["collected_by_shipper_id"],
                          payment["office_review_required"]), ("Paid", 162000, "shipper-02", 0))

    def test_cod_difference_needs_a_reason_and_goes_to_office_review(self):
        controller = DeliverOrderController()
        controller.confirm_pickup("shipper-02", "ord-006")
        with self.assertRaises(DomainError):
            controller.confirm_delivery("shipper-02", "ord-006", "150000")
        self.assertEqual(self.row("orders", "ord-006")["status"], "InDelivery")  # nothing saved
        controller.confirm_delivery("shipper-02", "ord-006", "150000", "Customer had no change")
        payment = self.row("payments", "ord-006")
        self.assertEqual((payment["amount_collected"], payment["discrepancy_reason"], payment["office_review_required"]),
                         (150000, "Customer had no change", 1))

    def test_online_order_is_delivered_without_collecting_cash(self):
        DeliverOrderController().confirm_delivery("shipper-01", "ord-007")
        self.assertEqual(self.row("orders", "ord-007")["status"], "Delivered")
        payment = self.row("payments", "ord-007")
        self.assertEqual((payment["status"], payment["collected_by_shipper_id"]), ("Paid", None))

    def test_failed_delivery_is_recorded_for_office_review(self):
        controller = DeliverOrderController()
        with self.assertRaises(DomainError):
            controller.report_failure("shipper-01", "ord-007", "", "3")
        controller.report_failure("shipper-01", "ord-007", "Customer unreachable", "3")
        self.assertEqual(self.row("orders", "ord-007")["status"], "Failed")
        delivery = self.row("deliveries", "ord-007")
        self.assertEqual((delivery["status"], delivery["failure_reason"], delivery["contact_attempts"],
                          delivery["office_review_required"]), ("Failed", "Customer unreachable", 3, 1))
        self.assertTrue(delivery["failed_at"])

    def test_steps_must_follow_the_order(self):
        controller = DeliverOrderController()
        with self.assertRaises(DomainError):
            controller.confirm_delivery("shipper-02", "ord-006", "162000")  # not picked up yet
        controller.confirm_pickup("shipper-02", "ord-006")
        with self.assertRaises(DomainError):
            controller.confirm_pickup("shipper-02", "ord-006")  # already picked up

    def test_shipper_acts_only_on_their_own_deliveries(self):
        with self.assertRaises(DomainError):
            DeliverOrderController().confirm_pickup("shipper-01", "ord-006")
        self.assertEqual(self.row("orders", "ord-006")["status"], "Ready")

    def test_full_order_from_placing_to_delivery(self):
        order_id = self.place()
        IncomingOrderController().accept("staff-q1-01", order_id)
        OrderPreparationController().start_preparation("staff-q1-01", order_id)
        OrderPreparationController().mark_ready("staff-q1-01", order_id)
        shipper = self.row("deliveries", order_id)["shipper_id"]
        amount = self.row("payments", order_id)["amount_due"]
        DeliverOrderController().confirm_pickup(shipper, order_id)
        DeliverOrderController().confirm_delivery(shipper, order_id, str(int(amount)))
        self.assertEqual(self.row("orders", order_id)["status"], "Delivered")
        self.assertEqual(self.row("payments", order_id)["status"], "Paid")


class DeliveriesPageTest(base.LiveServerTest):
    def test_shipper_sees_only_their_deliveries(self):
        page = self.call("/deliveries", as_user=base.SHIPPER)[1]  # phuoc.nguyen = shipper-01
        self.assertIn("ord-007", page)
        self.assertNotIn("ord-006", page)

    def test_pickup_through_the_page(self):
        self.call("/deliveries/pickup", {"order_id": "ord-006"}, "nam.dang")  # shipper-02
        self.assertIn("msg=", self.last_url)
        self.assertEqual(self.query("SELECT status FROM orders WHERE order_id = 'ord-006'")[0]["status"], "InDelivery")

    def test_other_roles_and_other_shippers_are_refused(self):
        self.assertEqual(self.call("/deliveries/pickup", {"order_id": "ord-006"}, base.MANAGER)[0], 403)
        self.call("/deliveries/pickup", {"order_id": "ord-006"}, base.SHIPPER)  # shipper-01, not theirs
        self.assertIn("err=", self.last_url)
        self.assertEqual(self.query("SELECT status FROM orders WHERE order_id = 'ord-006'")[0]["status"], "Ready")


if __name__ == "__main__":
    unittest.main()
