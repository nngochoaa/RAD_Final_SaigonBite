"""UC6 Produce Management Reports: sales and delivery performance for a period, checked against figures
worked out by hand from seed.sql.

Run from the project folder:  python -m unittest discover -s src/tests -v
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # src/

import test_iterations_2_3 as base  # noqa: E402
import infrastructure.database.connection as db  # noqa: E402
from modules.reporting.service import ManagementReportController  # noqa: E402
from shared.common import DomainError  # noqa: E402

# Delivered and Paid orders in the seed: ord-008 (01/12, 232,000 - voucher 23,200 - refund 58,500),
# ord-009 (02/12, 144,000) and ord-010 (03/12, 167,000).


class SalesReportTest(base.SeededDatabaseTest):
    def test_matches_the_hand_calculation(self):
        report = ManagementReportController().generate_sales_report("2026-12-01", "2026-12-08")
        self.assertEqual(report.orders, 3)
        self.assertEqual((report.gross_sales, report.discounts, report.refunds), (543000, 23200, 58500))
        self.assertEqual(report.net_sales, 461300)
        self.assertEqual([(d["day"], d["net_sales"]) for d in report.by_day()],
                         [("2026-12-01", 150300), ("2026-12-02", 144000), ("2026-12-03", 167000)])

    def test_only_delivered_and_paid_orders_count(self):
        report = ManagementReportController().generate_sales_report("2026-11-01", "2026-12-31")
        orders = {order for line in report.lines for order in line["order_ids"]}
        self.assertEqual(orders, {"ord-008", "ord-009", "ord-010"})  # not Pending/Ready/Failed/Rejected/Cancelled

    def test_one_vietnam_day(self):
        report = ManagementReportController().generate_sales_report("2026-12-02", "2026-12-02")
        self.assertEqual((report.orders, report.net_sales), (1, 144000))

    def test_a_new_refund_lowers_net_sales(self):  # FR-27
        before = ManagementReportController().generate_sales_report("2026-12-01", "2026-12-08").net_sales
        conn = db.get_connection()
        conn.execute("INSERT INTO item_refunds VALUES ('ref-t1', 'oi-010a', 10000, '2026-12-04 09:00:00', 'Cold soup')")
        conn.commit()
        conn.close()
        after = ManagementReportController().generate_sales_report("2026-12-01", "2026-12-08").net_sales
        self.assertEqual(before - after, 10000)

    def test_period_without_orders_gives_zero(self):
        report = ManagementReportController().generate_sales_report("2025-01-01", "2025-01-31")
        self.assertEqual((report.orders, report.net_sales, report.lines), (0, 0, []))

    def test_invalid_period_is_refused(self):
        for start, end in [("", "2026-12-08"), ("2026-12-08", "2026-12-01"), ("08/12/2026", "2026-12-09")]:
            with self.subTest(start=start, end=end), self.assertRaises(DomainError):
                ManagementReportController().generate_sales_report(start, end)


class DeliveryPerformanceTest(base.SeededDatabaseTest):
    def test_counts_and_average_time(self):  # FR-29: del-008 16 min, del-009 20 min, del-010 21 min; del-012 failed
        report = ManagementReportController().generate_delivery_performance("2026-12-01", "2026-12-08")
        self.assertEqual((report.delivered, report.failed, report.average_minutes), (3, 1, 19.0))

    def test_empty_period(self):
        report = ManagementReportController().generate_delivery_performance("2025-01-01", "2025-01-31")
        self.assertEqual((report.delivered, report.failed, report.average_minutes), (0, 0, None))


class ReportsPageTest(base.LiveServerTest):
    def test_report_for_a_period(self):
        status, page = self.call("/reports?start=2026-12-01&end=2026-12-08", as_user=base.MANAGER)
        self.assertEqual(status, 200)
        self.assertIn("461,300 VND", page)
        self.assertIn("Delivery performance", page)

    def test_wrong_period_shows_the_message(self):
        page = self.call("/reports?start=2026-12-08&end=2026-12-01", as_user=base.MANAGER)[1]
        self.assertIn("The start date cannot be later than the end date.", page)

    def test_only_the_manager(self):
        self.assertEqual(self.call("/reports?start=2026-12-01&end=2026-12-08", as_user=base.ADMIN)[0], 403)


if __name__ == "__main__":
    unittest.main()
