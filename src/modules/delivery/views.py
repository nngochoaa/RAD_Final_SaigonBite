"""Views (HTML) - Delivery."""

from __future__ import annotations

from typing import Dict

from shared.layout import render_page, render_table


class DeliverOrderView:
    def render(self, data: Dict) -> str:
        rows = [
            [d["delivery_id"], d["order_id"], d["shipper_name"], d["status"], d["order_status"], d["contact_attempts"], d["failure_reason"] or "-"]
            for d in data["deliveries"]
        ]
        body = f"""
        <h1>Deliver an Order</h1>
        <p>Boundary: <code>DeliverOrderView</code> → Controller: <code>DeliverOrderController</code> · Subsystem: <strong>Delivery</strong></p>
        <div class="card"><h3>Deliveries</h3>{render_table(["Delivery ID", "Order ID", "Shipper", "Delivery Status", "Order Status", "Attempts", "Failure Reason"], rows)}</div>
        """
        return render_page("Deliver Order", "/deliveries", body)
