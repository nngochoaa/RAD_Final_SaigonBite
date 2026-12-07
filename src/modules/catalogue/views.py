"""Views (HTML) - Catalogue (manage brands, menu items and hub offerings)."""

from __future__ import annotations

from typing import Dict, Optional

from shared.layout import Markup, esc, options, render_notice, render_page, render_table, vnd

_DELETE_CONFIRM = "onclick=\"return confirm('Delete this record? If it is used by past orders it will be archived instead.')\""


def _post_button(action: str, fields: Dict[str, str], label: str, css: str = "btn", extra: str = "") -> str:
    hidden = "".join(f'<input type="hidden" name="{esc(k)}" value="{esc(v)}">' for k, v in fields.items())
    return f'<form class="inline" method="post" action="{action}">{hidden}<button class="{css}" type="submit" {extra}>{label}</button></form>'


class CatalogueManagementView:
    def render(self, data: Dict, notice: Optional[Dict] = None) -> str:
        active_brands = [(b["brand_id"], b["name"]) for b in data["brands"] if not b["is_archived"]]
        body = f"""
        <h1>Manage Brands and Menu Items</h1>
        {render_notice(notice)}
        {self._brands(data)}
        <div class="card">
          <h3 style="margin-top:0;">Menu items</h3>
          <form method="post" action="/catalogue/item/save" style="margin-bottom:12px;">
            <div class="field"><label for="new-item-brand">Brand</label>
              <select id="new-item-brand" name="brand_id">{options(active_brands, "", "Choose brand")}</select></div>
            <div class="field"><label for="new-item-name">Name</label><input id="new-item-name" name="name" required></div>
            <div class="field"><label for="new-item-desc">Description</label><input id="new-item-desc" name="description"></div>
            <div class="field"><label for="new-item-price">Base price (VND)</label>
              <input id="new-item-price" name="base_price" type="number" min="1" step="1000" required style="width:120px"></div>
            <div class="field"><label>&nbsp;</label><button class="btn" type="submit">Add item</button></div>
          </form>
          {self._items(data, active_brands)}
        </div>
        {self._assignments(data)}
        """
        return render_page("Manage Catalogue", "/catalogue", body)

    def _brands(self, data: Dict) -> str:
        rows = []
        for b in data["brands"]:
            if b["is_archived"]:
                rows.append([b["name"], Markup('<span class="badge">Archived</span>'), ""])
                continue
            form_id = f'brand-{b["brand_id"]}'
            rows.append([
                Markup(f'<form id="{esc(form_id)}" method="post" action="/catalogue/brand/save">'
                       f'<input type="hidden" name="brand_id" value="{esc(b["brand_id"])}"></form>'
                       f'<input form="{esc(form_id)}" name="name" value="{esc(b["name"])}" required aria-label="Brand name">'),
                "Active",
                Markup(f'<button class="btn" form="{esc(form_id)}" type="submit">Save</button> '
                       + _post_button("/catalogue/brand/delete", {"brand_id": b["brand_id"]}, "Delete", "btn danger", _DELETE_CONFIRM)),
            ])
        return f"""
        <div class="card">
          <h3 style="margin-top:0;">Brands</h3>
          <form class="inline" method="post" action="/catalogue/brand/save" style="margin-bottom:12px;">
            <label for="new-brand">New brand</label><input id="new-brand" name="name" required>
            <button class="btn" type="submit">Add brand</button>
          </form>
          {render_table(["Name", "Status", "Actions"], rows)}
        </div>"""

    def _items(self, data: Dict, active_brands) -> str:
        rows = []
        for m in data["menu_items"]:
            history = "Yes" if m["has_order_history"] else "No"
            if m["is_archived"]:
                rows.append([m["brand_name"], m["name"], vnd(m["base_price"]), history, Markup('<span class="badge">Archived</span>')])
                continue
            fid = esc(f'item-{m["menu_item_id"]}')
            rows.append([
                Markup(f'<form id="{fid}" method="post" action="/catalogue/item/save">'
                       f'<input type="hidden" name="menu_item_id" value="{esc(m["menu_item_id"])}"></form>'
                       f'<select form="{fid}" name="brand_id" aria-label="Brand">{options(active_brands, m["brand_id"])}</select>'),
                Markup(f'<input form="{fid}" name="name" value="{esc(m["name"])}" required aria-label="Name">'
                       f'<input form="{fid}" name="description" value="{esc(m["description"])}" aria-label="Description" '
                       f'style="margin-top:4px;width:100%;">'),
                Markup(f'<input form="{fid}" name="base_price" type="number" min="1" step="1000" required style="width:110px" '
                       f'value="{m["base_price"]:.0f}" aria-label="Base price">'),
                history,
                Markup(f'<button class="btn" form="{fid}" type="submit">Save</button> '
                       + _post_button("/catalogue/item/delete", {"menu_item_id": m["menu_item_id"]}, "Delete", "btn danger", _DELETE_CONFIRM)),
            ])
        return render_table(["Brand", "Name / description", "Base price", "On past orders", "Actions"], rows)

    def _assignments(self, data: Dict) -> str:
        hubs = data["hubs"]
        rows = []
        for m in data["menu_items"]:
            if m["is_archived"]:
                continue
            cells = [f'{m["brand_name"]} · {m["name"]}']
            for h in hubs:
                fields = {"hub_id": h["hub_id"], "menu_item_id": m["menu_item_id"]}
                availability = data["assignments"].get((h["hub_id"], m["menu_item_id"]))
                if availability:
                    cells.append(Markup(f'{esc(availability)} '
                                        + _post_button("/catalogue/hub-item/unassign", fields, "Remove", "btn secondary")))
                else:
                    cells.append(Markup(_post_button("/catalogue/hub-item/assign", fields, "Offer here")))
            rows.append(cells)
        return f"""<div class="card"><h3 style="margin-top:0;">Hub menus</h3>
          <p class="muted">Which shared menu items each hub offers. All hubs use the item's base price.</p>
          {render_table(["Menu item"] + [h["name"] for h in hubs], rows)}</div>"""
