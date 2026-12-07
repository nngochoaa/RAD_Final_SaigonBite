"""Views (HTML) - Ordering (place an order; confirm or reject an incoming order)."""

from __future__ import annotations

from typing import Dict, Optional

from shared.layout import Markup, esc, options, render_notice, render_page, render_table, staff_picker, vnd


class PlaceOrderView:
    def render(
        self, data: Dict, notice: Optional[Dict] = None, form: Optional[Dict] = None, quote: Optional[Dict] = None
    ) -> str:
        form = form or {}
        customer, hub = data["customer"], data["hub"]
        customer_id = customer["customer_id"] if customer else ""
        hub_id = hub["hub_id"] if hub else ""
        hub_pairs = [
            (h["hub_id"], f'{h["name"]} (workload {h["active_workload"]}/{h["capacity_limit"]}, '
                          f'up to {h["max_delivery_distance_km"]} km)')
            for h in data["hubs"]
        ]
        customer_pairs = [
            (c["customer_id"], f'{c["full_name"]} ({"Local" if c["customer_type"] == "LOCAL" else "Tourist"})')
            for c in data["customers"]
        ]
        body = f"""
        <h1>Place an Order</h1>
        {render_notice(notice)}
        <form class="card" method="get" action="/place-order">
          <div class="field"><label for="customer_id">Customer</label>
            <select id="customer_id" name="customer_id">{options(customer_pairs, customer_id, "Choose customer")}</select></div>
          <div class="field"><label for="hub_id">Hub</label>
            <select id="hub_id" name="hub_id">{options(hub_pairs, hub_id, "Choose hub")}</select></div>
          <div class="field"><label>&nbsp;</label><button class="btn" type="submit">Show menu</button></div>
        </form>
        """
        if customer and hub:
            body += self._order_form(data, form, quote)
        if quote:
            body += self._breakdown(quote)
        voucher_rows = [
            [v["code"], v["discount_type"], v["discount_value"], vnd(v["min_item_subtotal"]), v["valid_until"][:10],
             v["hub_id"] or "All hubs", v["brand_id"] or "All brands"]
            for v in data["vouchers"]
        ]
        body += f"""<div class="card"><h3>Active vouchers</h3>
          {render_table(["Code", "Type", "Value", "Min subtotal", "Valid until", "Hub", "Brand"], voucher_rows)}</div>"""
        return render_page("Place Order", "/place-order", body)

    def _order_form(self, data: Dict, form: Dict, quote: Optional[Dict]) -> str:
        customer, hub = data["customer"], data["hub"]
        rows = [
            [
                m["brand_name"],
                Markup(f'<strong>{esc(m["name"])}</strong><div class="muted">{esc(m["description"])}</div>'),
                vnd(m["base_price"]),
                Markup(
                    f'<input type="number" min="0" max="50" style="width:70px" aria-label="Quantity of {esc(m["name"])}" '
                    f'name="qty_{esc(m["hub_menu_item_id"])}" value="{esc(form.get("qty_" + m["hub_menu_item_id"], ""))}">'
                ),
            ]
            for m in data["menu"]
        ]
        address_pairs = [(a["address_id"], a["full_address"]) for a in data["addresses"]]
        default_address = data["addresses"][0]["address_id"] if data["addresses"] else ""
        method_pairs = [(m, "Cash on delivery" if m == "COD" else "Online") for m in data["payment_methods"]]
        busy = "" if hub["active_workload"] < hub["capacity_limit"] else (
            '<div class="notice error">This hub is at full kitchen capacity right now; it may not accept new orders quickly.</div>'
        )
        confirm = ""
        if quote and not quote["voucher_error"]:
            confirm = (
                f'<input type="hidden" name="quoted_total" value="{quote["total_amount"]:.0f}">'
                '<button class="btn" type="submit" name="action" value="confirm">Confirm order</button>'
            )
        return f"""
        <form class="card" method="post" action="/place-order">
          <input type="hidden" name="customer_id" value="{esc(customer["customer_id"])}">
          <input type="hidden" name="hub_id" value="{esc(hub["hub_id"])}">
          <h3 style="margin-top:0;">Menu at {esc(hub["name"])}</h3>
          {busy}
          {render_table(["Brand", "Item", "Price", "Quantity"], rows)}
          <h3>Delivery &amp; payment</h3>
          <div class="field"><label for="address_id">Delivery address</label>
            <select id="address_id" name="address_id">{options(address_pairs, form.get("address_id", default_address))}</select></div>
          <div class="field"><label for="contact">Contact phone</label>
            <input id="contact" name="contact" value="{esc(form.get("contact", customer.get("phone_number") or ""))}"></div>
          <div class="field"><label for="voucher_code">Voucher code (optional)</label>
            <input id="voucher_code" name="voucher_code" value="{esc(form.get("voucher_code", ""))}"></div>
          <div class="field"><label for="payment_method">Payment method</label>
            <select id="payment_method" name="payment_method">{options(method_pairs, form.get("payment_method", ""), "Choose")}</select></div>
          <div class="field"><label for="online_option">Online option</label>
            <select id="online_option" name="online_option">{options([(o, o) for o in data["online_options"]], form.get("online_option", ""))}</select></div>
          <div>
            <button class="btn secondary" type="submit" name="action" value="preview">Review price</button>
            {confirm}
          </div>
        </form>
        """

    def _breakdown(self, q: Dict) -> str:
        line_rows = [
            [l["name"], l["quantity"], vnd(l["base_price"]), vnd(l["line_total"]),
             vnd(l["allocated_discount"]) if l["allocated_discount"] else "-"]
            for l in q["lines"]
        ]
        voucher = (
            f'<div class="notice error">{esc(q["voucher_error"])} The price below has no discount.</div>'
            if q["voucher_error"] else ""
        )
        payment = "Cash on delivery" if q["payment_method"] == "COD" else f'Online ({q["online_option"]})'
        return f"""
        <div class="card">
          <h3 style="margin-top:0;">Price breakdown</h3>
          {voucher}
          {render_table(["Item", "Qty", "Unit price", "Line total", "Voucher share"], line_rows)}
          <table style="max-width:420px;margin-top:12px;"><tbody>
            <tr><td>Item subtotal</td><td>{vnd(q["item_subtotal"])}</td></tr>
            <tr><td>Delivery fee ({q["distance_km"]} km)</td><td>{vnd(q["delivery_fee"])}</td></tr>
            <tr><td>Surcharge</td><td>{vnd(q["surcharge"])}</td></tr>
            <tr><td>Voucher discount {esc(q["voucher_code"]) if q["voucher_id"] else ""}</td><td>-{vnd(q["voucher_discount"])}</td></tr>
            <tr class="total-row"><td>Total</td><td>{vnd(q["total_amount"])}</td></tr>
          </tbody></table>
          <p class="muted">Deliver to {esc(q["address"]["full_address"])} · Payment: {esc(payment)}</p>
        </div>
        """


class IncomingOrderView:
    def render(self, data: Dict, notice: Optional[Dict] = None) -> str:
        staff = data["staff"]
        body = f"""
        <h1>Confirm or Reject Incoming Orders</h1>
        {render_notice(notice)}
        {staff_picker("/incoming-orders", data["staff_list"], staff["staff_id"] if staff else "")}
        """
        if staff:
            hub = data["hub"]
            body += f"""<p><strong>{esc(hub["name"])}</strong> · workload {hub["active_workload"]}/{hub["capacity_limit"]}
              · delivery range {hub["max_delivery_distance_km"]} km</p>"""
            if not data["orders"]:
                body += '<div class="card">No pending orders at this hub.</div>'
            for order in data["orders"]:
                body += self._order_card(order, staff["staff_id"])
        return render_page("Confirm/Reject", "/incoming-orders", body)

    def _order_card(self, o: Dict, staff_id: str) -> str:
        item_rows = [[i["item_name_at_order"], i["quantity"]] for i in o["items"]]
        hidden = f'<input type="hidden" name="staff_id" value="{esc(staff_id)}"><input type="hidden" name="order_id" value="{esc(o["order_id"])}">'
        return f"""
        <div class="card">
          <h3 style="margin:0 0 4px;">{esc(o["order_id"])} · {esc(o["customer_name"])}</h3>
          <div class="muted">Placed {esc(o["placed_at"])} · {esc(o["delivery_address"])} ({o["distance_km"]} km)
            · {esc(o["payment_method"])} ({esc(o["payment_status"])}) · Total {vnd(o["total_amount"])}</div>
          {render_table(["Item", "Qty"], item_rows)}
          <div style="margin-top:10px;display:flex;gap:16px;flex-wrap:wrap;">
            <form class="inline" method="post" action="/incoming-orders/accept">{hidden}
              <button class="btn" type="submit">Accept</button></form>
            <form class="inline" method="post" action="/incoming-orders/reject">{hidden}
              <input name="reason" required placeholder="Rejection reason" aria-label="Rejection reason for {esc(o["order_id"])}">
              <button class="btn danger" type="submit">Reject</button></form>
          </div>
        </div>
        """
