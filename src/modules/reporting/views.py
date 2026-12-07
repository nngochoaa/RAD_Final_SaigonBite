"""Views (HTML) - Reporting."""

from __future__ import annotations

from typing import Dict

from shared.layout import render_page, render_table


class ManagementReportView:
    def render(self, data: Dict) -> str:
        status_rows = [[k, v] for k, v in data["orders_by_status"].items()]
        hub_rows = [
            [h["name"], h["active_workload"], h["capacity_limit"], "Accepting" if h["active_workload"] < h["capacity_limit"] else "Full"]
            for h in data["hubs"]
        ]
        body = f"""
        <h1>Produce Management Reports</h1>
        <p>Boundary: <code>ManagementReportView</code> → Controller: <code>ManagementReportController</code> · Subsystem: <strong>Reporting</strong> (Read-Only)</p>
        <div class="card"><h3>Orders by Status</h3>{render_table(["Order Status", "Count"], status_rows)}</div>
        <div class="card"><h3>Hub Workload Snapshot</h3>{render_table(["Hub", "Active Workload", "Capacity Limit", "Status"], hub_rows)}</div>
        <div class="card">
          <h3>Refund Summary</h3>
          <p>Recorded Item Refunds: <strong>{data['refunds']['item_refund_count']}</strong> · Total Refunded: <strong>{data['refunds']['total_item_refunds']:,.0f} VND</strong></p>
        </div>
        """
        return render_page("Management Reports", "/reports", body)
