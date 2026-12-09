"""UC1 6.1a: a full hub blocks the order and suggests a quieter hub with its incentive (FR-09, FR-13).
UC4 3.2a: COD cash that differs from the amount due keeps the payment in Discrepancy status (FR-20, A-06).

Run from the project folder:  python -m unittest discover -s src/tests -v
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # src/

import test_iterations_2_3 as base  # noqa: E402  (imported as a module so its tests are not collected twice)
from modules.delivery.service import DeliverOrderController  # noqa: E402
from modules.ordering.service import PlaceOrderController  # noqa: E402
from shared.common import DomainError  # noqa: E402

# Seed: hub-q1 (capacity 10, workload 2); hub-bt is the quiet hub with the hub-only voucher QUIETBT.
# ord-006 is Ready + COD 162,000 and assigned to shipper-02.


def fill_hub_q1() -> None:
    conn = base.db.get_connection()
    conn.execute("UPDATE hubs SET capacity_limit = 2 WHERE hub_id = 'hub-q1'")  # = seeded workload
    conn.commit()
    conn.close()


class FullHubOrderTest(base.SeededDatabaseTest):
    def test_full_hub_blocks_the_order_and_suggests_the_quiet_hub(self):
        orders_before = self.query("SELECT COUNT(*) AS n FROM orders")[0]["n"]
        fill_hub_q1()
        with self.assertRaisesRegex(DomainError, "full capacity.*Binh Thanh Quiet Hub.*QUIETBT"):
            self.place()
        self.assertEqual(self.query("SELECT COUNT(*) AS n FROM orders")[0]["n"], orders_before)

    def test_quieter_hubs_put_the_quiet_hub_with_an_incentive_first(self):
        hubs = PlaceOrderController().quieter_hubs("hub-q1")
        self.assertEqual([h["hub_id"] for h in hubs], ["hub-bt", "hub-q3"])
        self.assertEqual(hubs[0]["incentive"]["code"], "QUIETBT")
        self.assertIsNone(hubs[1]["incentive"])


class CodDiscrepancyTest(base.SeededDatabaseTest):
    def payment(self):
        return self.query("SELECT * FROM payments WHERE order_id = 'ord-006'")[0]

    def test_cash_difference_keeps_the_payment_in_discrepancy(self):
        controller = DeliverOrderController()
        controller.confirm_pickup("shipper-02", "ord-006")
        message = controller.confirm_delivery("shipper-02", "ord-006", "150000", "Customer had no change")
        self.assertIn("Discrepancy", message)
        payment = self.payment()
        self.assertEqual((payment["status"], payment["paid_at"], payment["amount_collected"],
                          payment["office_review_required"]), ("Discrepancy", None, 150000, 1))
        self.assertEqual(self.query("SELECT status FROM orders WHERE order_id = 'ord-006'")[0]["status"], "Delivered")

    @unittest.skipIf(base.db.MYSQL is not None, "rebuilds a SQLite table")
    def test_older_database_is_upgraded_to_allow_discrepancy(self):
        conn = base.db.get_connection()
        old = conn.execute("SELECT sql FROM sqlite_master WHERE name = 'payments'").fetchone()[0]
        conn.execute("ALTER TABLE payments RENAME TO payments_new")
        conn.execute(old.replace("'Discrepancy', ", ""))  # payments as it was before UC4 3.2a
        conn.execute("INSERT INTO payments SELECT * FROM payments_new")
        conn.execute("DROP TABLE payments_new")
        conn.commit()
        conn.close()
        rows = len(self.query("SELECT * FROM payments"))
        base.db.ensure_database_initialized(base.db.DEFAULT_DB_PATH)
        self.assertEqual(len(self.query("SELECT * FROM payments")), rows)
        self.test_cash_difference_keeps_the_payment_in_discrepancy()


class FullHubPageTest(base.LiveServerTest):
    def test_order_page_shows_the_quieter_hub_and_its_code(self):
        fill_hub_q1()
        page = self.call("/place-order?hub_id=hub-q1", as_user=base.CUSTOMER)[1]
        self.assertIn("is at full capacity and is not taking new orders", page)
        self.assertIn('href="/place-order?hub_id=hub-bt"', page)
        self.assertIn("QUIETBT", page)
        self.assertIn("Use code <strong>QUIETBT</strong>", self.call("/place-order?hub_id=hub-bt", as_user=base.CUSTOMER)[1])


if __name__ == "__main__":
    unittest.main()
