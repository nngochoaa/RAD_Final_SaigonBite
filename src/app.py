"""Runnable local HTTP server entrypoint for the SaigonBite 4-layer skeleton."""

from __future__ import annotations

import json
import os
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from controller import (  # noqa: E402
    CatalogueManagementController,
    DashboardController,
    DeliverOrderController,
    IncomingOrderController,
    ManagementReportController,
    OrderPreparationController,
    PlaceOrderController,
)
from dataaccess import ensure_database_initialized  # noqa: E402
from view import (  # noqa: E402
    CatalogueManagementView,
    DeliverOrderView,
    HomeView,
    IncomingOrderView,
    ManagementReportView,
    OrderPreparationView,
    PlaceOrderView,
)


class SaigonBiteHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]

        if path == "/health":
            overview = DashboardController().get_overview()
            payload = {
                "status": "ok",
                "hubs": overview["hub_count"],
                "orders": overview["total_orders"],
            }
            self._send_response(HTTPStatus.OK, "application/json; charset=utf-8", json.dumps(payload))
            return

        routes = {
            "/": lambda: HomeView().render(DashboardController().get_overview()),
            "/uc1": lambda: PlaceOrderView().render(PlaceOrderController().get_skeleton_data()),
            "/uc2": lambda: IncomingOrderView().render(IncomingOrderController().get_skeleton_data()),
            "/uc3": lambda: OrderPreparationView().render(OrderPreparationController().get_skeleton_data()),
            "/uc4": lambda: DeliverOrderView().render(DeliverOrderController().get_skeleton_data()),
            "/uc5": lambda: CatalogueManagementView().render(CatalogueManagementController().get_skeleton_data()),
            "/uc6": lambda: ManagementReportView().render(ManagementReportController().get_skeleton_data()),
        }

        handler = routes.get(path)
        if handler is None:
            self._send_response(HTTPStatus.NOT_FOUND, "text/plain; charset=utf-8", "404 Not Found")
            return

        html_body = handler()
        self._send_response(HTTPStatus.OK, "text/html; charset=utf-8", html_body)

    def _send_response(self, status: HTTPStatus, content_type: str, body: str) -> None:
        encoded = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


def run_server() -> None:
    db_path = ensure_database_initialized()
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer((host, port), SaigonBiteHandler)
    print(f"SaigonBite skeleton running at http://{host}:{port} (DB: {db_path})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down SaigonBite server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
