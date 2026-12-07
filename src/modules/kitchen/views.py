"""Views (HTML) - Kitchen (prepare an order and mark it ready)."""

from __future__ import annotations

from typing import Dict, Optional

from shared.layout import Markup, esc, render_notice, render_page, render_table, staff_picker


class OrderPreparationView:
    def render(self, data: Dict, notice: Optional[Dict] = None) -> str:
        staff = data["staff"]
        body = f"""
        <h1>Prepare Orders</h1>
        {render_notice(notice)}
        {staff_picker("/kitchen", data["staff_list"], staff["staff_id"] if staff else "")}
        """
        if staff:
            hub = data["hub"]
            rows = [
                [
                    o["order_id"],
                    Markup(f'{esc(o["status"])}' + (' <span class="badge" style="background:#fee2e2;color:#991b1b;">Paused</span>' if o["paused"] else "")),
                    ", ".join(f'{i["quantity"]} x {i["item_name_at_order"]}' for i in o["items"]),
                    o["placed_at"],
                    Markup(self._action(o, staff["staff_id"])),
                ]
                for o in data["orders"]
            ]
            issue_rows = [
                [i["order_id"], i["item_name_at_order"], i["staff_name"], i["reason"], i["reported_at"]]
                for i in data["open_stock_issues"]
            ]
            body += f"""
            <p><strong>{esc(hub["name"])}</strong> · workload {hub["active_workload"]}/{hub["capacity_limit"]}</p>
            <div class="card"><h3 style="margin-top:0;">Kitchen queue (Accepted / Preparing)</h3>
              {render_table(["Order", "Status", "Items", "Placed at", "Action"], rows)}</div>
            <div class="card"><h3 style="margin-top:0;">Open stock issues (preparation paused until office review)</h3>
              {render_table(["Order", "Item", "Reported by", "Reason", "Reported at"], issue_rows)}</div>
            """
        return render_page("Kitchen Prep", "/kitchen", body)

    def _action(self, o: Dict, staff_id: str) -> str:
        if o["status"] == "Accepted":
            path, label = "/kitchen/start", "Start preparation"
        else:
            path, label = "/kitchen/ready", "Mark ready"
        disabled = " disabled" if o["paused"] else ""
        return (
            f'<form class="inline" method="post" action="{path}">'
            f'<input type="hidden" name="staff_id" value="{esc(staff_id)}">'
            f'<input type="hidden" name="order_id" value="{esc(o["order_id"])}">'
            f'<button class="btn" type="submit"{disabled}>{label}</button></form>'
        )
