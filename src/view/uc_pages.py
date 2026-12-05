"""View layer classes corresponding to UC1-UC6 View boundaries."""

from __future__ import annotations

import html
from typing import Dict, List

from .layout import render_page


def _esc(val: object) -> str:
    return html.escape("" if val is None else str(val))


def _render_table(headers: List[str], rows: List[List[object]]) -> str:
    if not rows:
        return "<p>No records found.</p>"
    th_html = "".join(f"<th>{_esc(h)}</th>" for h in headers)
    tr_html = "".join(
        "<tr>" + "".join(f"<td>{_esc(cell)}</td>" for cell in row) + "</tr>"
        for row in rows
    )
    return f"<table><thead><tr>{th_html}</tr></thead><tbody>{tr_html}</tbody></table>"


class HomeView:
    def render(self, overview: Dict) -> str:
        status_badges = " ".join(
            f'<span class="badge">{_esc(status)}: {cnt}</span>'
            for status, cnt in overview["orders_by_status"].items()
        )
        uc_cards = []
        for uc in overview["use_cases"]:
            uc_cards.append(
                f"""
                <div class="card">
                  <span class="badge">{_esc(uc.subsystem)}</span>
                  <h3 style="margin:8px 0 4px;">{_esc(uc.code)}: {_esc(uc.title)}</h3>
                  <div style="font-size:0.85rem;color:#475569;">Owner: {_esc(uc.owner)}</div>
                  <div style="font-size:0.85rem;color:#475569;">Controller: <code>{_esc(uc.controller_name)}</code></div>
                  <p style="margin:8px 0 4px;font-size:0.9rem;">{_esc(uc.summary)}</p>
                  <a class="btn" href="{_esc(uc.route)}">Open {_esc(uc.code)} Skeleton</a>
                </div>
                """
            )

        order_rows = [
            [
                o["order_id"],
                o["status"],
                o["customer_name"],
                o["hub_name"],
                f"{o['payment_method']} ({o['payment_status']})",
                f"{o['total_amount']:,.0f} VND",
            ]
            for o in overview["recent_orders"]
        ]

        body = f"""
        <h1>SaigonBite System Overview</h1>
        <p>Architecture: <code>view</code> → <code>controller</code> → <code>domain</code> → <code>dataaccess</code> (SQLite seeded from <code>database/schema.sql</code> &amp; <code>database/seed.sql</code>).</p>
        <div class="stats">
          <div class="card"><div class="stat-label">Hubs</div><div class="stat-value">{overview['hub_count']}</div></div>
          <div class="card"><div class="stat-label">Active Brands</div><div class="stat-value">{overview['brand_count']}</div></div>
          <div class="card"><div class="stat-label">Active Menu Items</div><div class="stat-value">{overview['menu_item_count']}</div></div>
          <div class="card"><div class="stat-label">Available Hub Offerings</div><div class="stat-value">{overview['available_offerings']}</div></div>
          <div class="card"><div class="stat-label">Seeded Orders</div><div class="stat-value">{overview['total_orders']}</div></div>
        </div>
        <div class="card">
          <h3 style="margin-top:0;">Order State Machine Coverage</h3>
          <div>{status_badges}</div>
          <p style="margin-bottom:0;font-size:0.88rem;color:#475569;">
            Item refunds seeded for UC6: <strong>{overview['refunds']['item_refund_count']}</strong>
            (Total: <strong>{overview['refunds']['total_item_refunds']:,.0f} VND</strong>)
          </p>
        </div>
        <h2>Use Case Modules</h2>
        <div class="grid">{"".join(uc_cards)}</div>
        <div class="card">
          <h3 style="margin-top:0;">Seeded Orders Snapshot</h3>
          {_render_table(["Order ID", "Status", "Customer", "Hub", "Payment", "Total"], order_rows)}
        </div>
        """
        return render_page("Home", "/", body)


class PlaceOrderView:
    def render(self, data: Dict) -> str:
        hub_rows = [
            [h["hub_id"], h["name"], h["active_workload"], h["capacity_limit"], f"{h['max_delivery_distance_km']} km"]
            for h in data["hubs"]
        ]
        voucher_rows = [
            [v["code"], v["discount_type"], v["discount_value"], v["min_item_subtotal"], v["valid_until"]]
            for v in data["vouchers"]
        ]
        body = f"""
        <h1>UC1: Place an Order</h1>
        <p>Boundary: <code>PlaceOrderView</code> → Controller: <code>PlaceOrderController</code> · Subsystem: <strong>Ordering</strong></p>
        <div class="card"><h3>Available Hubs</h3>{_render_table(["ID", "Name", "Active Workload", "Capacity", "Max Radius"], hub_rows)}</div>
        <div class="card"><h3>Active Vouchers</h3>{_render_table(["Code", "Type", "Value", "Min Subtotal", "Valid Until"], voucher_rows)}</div>
        """
        return render_page("UC1 Place Order", "/uc1", body)


class IncomingOrderView:
    def render(self, data: Dict) -> str:
        rows = [
            [o["order_id"], o["hub_name"], o["customer_name"], o["placed_at"], f"{o['payment_method']} ({o['payment_status']})", f"{o['total_amount']:,.0f}"]
            for o in data["pending_orders"]
        ]
        body = f"""
        <h1>UC2: Confirm or Reject an Incoming Order</h1>
        <p>Boundary: <code>IncomingOrderView</code> → Controller: <code>IncomingOrderController</code> · Subsystem: <strong>Ordering</strong></p>
        <div class="card"><h3>Pending Orders Queue</h3>{_render_table(["Order ID", "Hub", "Customer", "Placed At", "Payment", "Total"], rows)}</div>
        """
        return render_page("UC2 Confirm/Reject", "/uc2", body)


class OrderPreparationView:
    def render(self, data: Dict) -> str:
        order_rows = [
            [o["order_id"], o["status"], o["hub_name"], o["customer_name"], o["placed_at"]]
            for o in data["active_orders"]
        ]
        issue_rows = [
            [i["issue_id"], i["order_id"], i["item_name_at_order"], i["staff_name"], i["reason"], i["review_status"]]
            for i in data["open_stock_issues"]
        ]
        body = f"""
        <h1>UC3: Prepare an Order and Mark It Ready</h1>
        <p>Boundary: <code>OrderPreparationView</code> → Controller: <code>OrderPreparationController</code> · Subsystem: <strong>Kitchen</strong></p>
        <div class="card"><h3>Active Kitchen Queue (Accepted / Preparing)</h3>{_render_table(["Order ID", "Status", "Hub", "Customer", "Placed At"], order_rows)}</div>
        <div class="card"><h3>Open Stock Issues (Pauses Preparation)</h3>{_render_table(["Issue ID", "Order ID", "Item", "Reported By", "Reason", "Status"], issue_rows)}</div>
        """
        return render_page("UC3 Kitchen Prep", "/uc3", body)


class DeliverOrderView:
    def render(self, data: Dict) -> str:
        rows = [
            [d["delivery_id"], d["order_id"], d["shipper_name"], d["status"], d["order_status"], d["contact_attempts"], d["failure_reason"] or "-"]
            for d in data["deliveries"]
        ]
        body = f"""
        <h1>UC4: Deliver an Order</h1>
        <p>Boundary: <code>DeliverOrderView</code> → Controller: <code>DeliverOrderController</code> · Subsystem: <strong>Delivery</strong></p>
        <div class="card"><h3>Deliveries</h3>{_render_table(["Delivery ID", "Order ID", "Shipper", "Delivery Status", "Order Status", "Attempts", "Failure Reason"], rows)}</div>
        """
        return render_page("UC4 Deliver Order", "/uc4", body)


class CatalogueManagementView:
    def render(self, data: Dict) -> str:
        brand_rows = [
            [b["brand_id"], b["name"], "Yes" if b["is_archived"] else "No"]
            for b in data["brands"]
        ]
        item_rows = [
            [m["menu_item_id"], m["brand_name"], m["name"], f"{m['base_price']:,.0f} VND", "Yes" if m["is_archived"] else "No"]
            for m in data["menu_items"]
        ]
        body = f"""
        <h1>UC5: Manage Brands and Menu Items</h1>
        <p>Boundary: <code>CatalogueManagementView</code> → Controller: <code>CatalogueManagementController</code> · Subsystem: <strong>Catalogue</strong></p>
        <div class="card"><h3>Brands</h3>{_render_table(["Brand ID", "Name", "Archived"], brand_rows)}</div>
        <div class="card"><h3>Menu Items</h3>{_render_table(["Item ID", "Brand", "Name", "Base Price", "Archived"], item_rows)}</div>
        """
        return render_page("UC5 Manage Catalogue", "/uc5", body)


class ManagementReportView:
    def render(self, data: Dict) -> str:
        status_rows = [[k, v] for k, v in data["orders_by_status"].items()]
        hub_rows = [
            [h["name"], h["active_workload"], h["capacity_limit"], "Accepting" if h["active_workload"] < h["capacity_limit"] else "Full"]
            for h in data["hubs"]
        ]
        body = f"""
        <h1>UC6: Produce Management Reports</h1>
        <p>Boundary: <code>ManagementReportView</code> → Controller: <code>ManagementReportController</code> · Subsystem: <strong>Reporting</strong> (Read-Only)</p>
        <div class="card"><h3>Orders by Status</h3>{_render_table(["Order Status", "Count"], status_rows)}</div>
        <div class="card"><h3>Hub Workload Snapshot</h3>{_render_table(["Hub", "Active Workload", "Capacity Limit", "Status"], hub_rows)}</div>
        <div class="card">
          <h3>Refund Summary</h3>
          <p>Recorded Item Refunds: <strong>{data['refunds']['item_refund_count']}</strong> · Total Refunded: <strong>{data['refunds']['total_item_refunds']:,.0f} VND</strong></p>
        </div>
        """
        return render_page("UC6 Management Reports", "/uc6", body)
