"""Views (HTML) - Home."""

from __future__ import annotations

from typing import Dict

from shared.layout import esc, render_page, render_table


class HomeView:
    def render(self, overview: Dict) -> str:
        status_badges = " ".join(
            f'<span class="badge">{esc(status)}: {cnt}</span>'
            for status, cnt in overview["orders_by_status"].items()
        )
        uc_cards = []
        for uc in overview["use_cases"]:
            uc_cards.append(
                f"""
                <div class="card">
                  <span class="badge">{esc(uc.subsystem)}</span>
                  <h3 style="margin:8px 0 4px;">{esc(uc.title)}</h3>
                  <div style="font-size:0.85rem;color:#475569;">Controller: <code>{esc(uc.controller_name)}</code></div>
                  <p style="margin:8px 0 4px;font-size:0.9rem;">{esc(uc.summary)}</p>
                  <a class="btn" href="{esc(uc.route)}">Open</a>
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
        <p>Architecture: modular monolith — each module has UI → Business Logic → Data Access, sharing one database (SQLite seeded from <code>src/infrastructure/database/</code>).</p>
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
            Item refunds seeded: <strong>{overview['refunds']['item_refund_count']}</strong>
            (Total: <strong>{overview['refunds']['total_item_refunds']:,.0f} VND</strong>)
          </p>
        </div>
        <h2>Modules</h2>
        <div class="grid">{"".join(uc_cards)}</div>
        <div class="card">
          <h3 style="margin-top:0;">Seeded Orders Snapshot</h3>
          {render_table(["Order ID", "Status", "Customer", "Hub", "Payment", "Total"], order_rows)}
        </div>
        """
        return render_page("Home", "/", body)
