"""NFR-04: committed orders, payment records and order-status updates survive an application restart.

The test commits changes through the controllers, stops the running app, starts it again on the same
database (startup runs ensure_database_initialized, as in production) and checks that no committed
row is missing or altered.

Run from the project folder:  python -m unittest discover -s src/tests -v
"""

from __future__ import annotations

import socket
import sys
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # src/

import test_iterations_2_3 as base  # noqa: E402
import main  # noqa: E402
import uvicorn  # noqa: E402
from modules.kitchen.service import OrderPreparationController  # noqa: E402
from modules.ordering.service import IncomingOrderController  # noqa: E402

TABLES = {"orders": "order_id", "order_items": "order_item_id", "payments": "payment_id", "deliveries": "delivery_id"}


class RestartKeepsCommittedRecordsTest(base.SeededDatabaseTest):
    def start_app(self) -> tuple:
        with socket.socket() as probe:  # pick a free port
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=port, log_level="warning"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        deadline = time.time() + 10
        while not server.started:
            self.assertLess(time.time(), deadline, "uvicorn did not start")
            time.sleep(0.05)
        return server, thread

    def stop_app(self, server, thread) -> None:
        server.should_exit = True
        thread.join(10)
        self.assertFalse(thread.is_alive(), "uvicorn did not stop")

    def snapshot(self) -> dict:
        return {table: [dict(row) for row in self.query(f"SELECT * FROM {table} ORDER BY {key}")]
                for table, key in TABLES.items()}

    def test_committed_records_are_unchanged_after_restart(self):
        app = self.start_app()
        cod_order = self.place()  # COD, Unpaid
        IncomingOrderController().accept("staff-q1-01", cod_order)
        OrderPreparationController().start_preparation("staff-q1-01", cod_order)
        OrderPreparationController().mark_ready("staff-q1-01", cod_order)  # also assigns a shipper
        online_order = self.place(customer_id="cust-tour-01", address_id="addr-03", contact="+1-415-555-0192",
                                  payment_method="Online", online_option="Visa/Mastercard")  # Paid
        IncomingOrderController().reject("staff-q1-01", "ord-002", "Out of beef")  # Rejected, Refunded
        before = self.snapshot()
        self.stop_app(*app)

        app = self.start_app()  # restart on the same database
        self.addCleanup(self.stop_app, *app)
        after = self.snapshot()

        for table in TABLES:
            with self.subTest(table=table):
                self.assertEqual(len(after[table]), len(before[table]), "rows missing or added")
                self.assertEqual(after[table], before[table], "committed rows altered")
        orders = {row["order_id"]: row for row in after["orders"]}
        payments = {row["order_id"]: row for row in after["payments"]}
        self.assertEqual(orders[cod_order]["status"], "Ready")
        self.assertTrue(orders[cod_order]["ready_at"])
        self.assertEqual(payments[online_order]["status"], "Paid")
        self.assertEqual((orders["ord-002"]["status"], payments["ord-002"]["status"]), ("Rejected", "Refunded"))


if __name__ == "__main__":
    unittest.main()
