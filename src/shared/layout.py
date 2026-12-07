"""Shared HTML layout and styling for SaigonBite View layer."""

from __future__ import annotations

import html
from typing import Dict, List, Optional, Tuple


def render_page(title: str, active_path: str, body_html: str) -> str:
    nav_items = [
        ("/", "Home"),
        ("/place-order", "Place Order"),
        ("/incoming-orders", "Confirm/Reject"),
        ("/kitchen", "Kitchen Prep"),
        ("/deliveries", "Deliver"),
        ("/catalogue", "Catalogue"),
        ("/reports", "Reports"),
    ]
    nav_links = []
    for path, label in nav_items:
        cls = "nav-link active" if active_path == path else "nav-link"
        nav_links.append(f'<a class="{cls}" href="{path}">{html.escape(label)}</a>')

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)} — SaigonBite</title>
  <style>
    :root {{
      --bg: #f8fafc;
      --card: #ffffff;
      --border: #e2e8f0;
      --text: #0f172a;
      --muted: #475569;
      --accent: #0f766e;
      --accent-soft: #ccfbf1;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }}
    header {{
      background: #0f172a;
      color: #f8fafc;
      padding: 16px 24px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }}
    .brand {{ font-weight: 700; font-size: 1.15rem; letter-spacing: 0.2px; }}
    .brand span {{ color: #2dd4bf; }}
    nav {{ display: flex; flex-wrap: wrap; gap: 8px; }}
    .nav-link {{
      color: #cbd5e1;
      text-decoration: none;
      padding: 6px 10px;
      border-radius: 6px;
      font-size: 0.9rem;
    }}
    .nav-link:hover, .nav-link.active {{
      background: #1e293b;
      color: #ffffff;
    }}
    main {{ max-width: 1120px; margin: 24px auto; padding: 0 20px 40px; }}
    .stats {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
      gap: 14px;
      margin-bottom: 24px;
    }}
    .card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px;
      margin-bottom: 18px;
    }}
    .stat-label {{ color: var(--muted); font-size: 0.82rem; text-transform: uppercase; }}
    .stat-value {{ font-size: 1.6rem; font-weight: 700; margin-top: 4px; color: var(--accent); }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(310px, 1fr));
      gap: 14px;
      margin-bottom: 24px;
    }}
    .badge {{
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 600;
      background: var(--accent-soft);
      color: #115e59;
    }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; }}
    th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); }}
    th {{ color: var(--muted); font-weight: 600; background: #f1f5f9; }}
    .btn {{
      display: inline-block;
      margin-top: 10px;
      padding: 7px 12px;
      background: var(--accent);
      color: #ffffff;
      text-decoration: none;
      border-radius: 6px;
      font-size: 0.88rem;
      font-weight: 500;
    }}
    code {{ background: #f1f5f9; padding: 2px 5px; border-radius: 4px; font-size: 0.86rem; }}
    button.btn {{ border: 0; cursor: pointer; margin-top: 0; font: inherit; font-size: 0.88rem; }}
    button.btn.secondary {{ background: #64748b; }}
    button.btn.danger {{ background: #b91c1c; }}
    button.btn:disabled {{ background: #cbd5e1; cursor: not-allowed; }}
    input, select {{ font: inherit; font-size: 0.9rem; padding: 5px 8px; border: 1px solid var(--border); border-radius: 6px; }}
    label {{ font-size: 0.85rem; color: var(--muted); display: block; margin-bottom: 2px; }}
    .field {{ display: inline-block; margin: 0 12px 10px 0; vertical-align: top; }}
    .inline {{ display: inline-flex; gap: 6px; align-items: center; flex-wrap: wrap; margin: 0; }}
    .notice {{ padding: 10px 14px; border-radius: 8px; margin-bottom: 16px; background: #dcfce7; color: #166534; }}
    .notice.error {{ background: #fee2e2; color: #991b1b; }}
    .muted {{ color: var(--muted); font-size: 0.88rem; }}
    .total-row td {{ font-weight: 700; }}
  </style>
</head>
<body>
  <header>
    <div class="brand">Saigon<span>Bite</span></div>
    <nav>{"".join(nav_links)}</nav>
  </header>
  <main>
    {body_html}
  </main>
</body>
</html>
"""


class Markup(str):
    """HTML built by a view that must not be escaped again (e.g. a form inside a table cell)."""


def esc(val: object) -> str:
    if isinstance(val, Markup):
        return val
    return html.escape("" if val is None else str(val))


def vnd(amount: float) -> str:
    return f"{amount:,.0f} VND"


def render_notice(notice: Optional[Dict[str, str]]) -> str:
    """Success (msg) or error (err) banner after an action."""
    notice = notice or {}
    if notice.get("err"):
        return f'<div class="notice error">{esc(notice["err"])}</div>'
    if notice.get("msg"):
        return f'<div class="notice">{esc(notice["msg"])}</div>'
    return ""


def options(pairs: List[Tuple[str, str]], selected: str = "", placeholder: str = "") -> str:
    """<option> list from (value, label) pairs."""
    out = [f'<option value="">{esc(placeholder)}</option>'] if placeholder else []
    for value, label in pairs:
        sel = " selected" if value == selected else ""
        out.append(f'<option value="{esc(value)}"{sel}>{esc(label)}</option>')
    return "".join(out)


def staff_picker(action: str, staff_list: List[Dict], staff_id: str) -> str:
    """shortcut: kitchen staff pick who they are; replace with login once authentication exists (NFR-02)."""
    pairs = [(s["staff_id"], f'{s["full_name"]} — {s["hub_name"]}') for s in staff_list]
    return f"""
    <form class="card inline" method="get" action="{esc(action)}">
      <label for="staff_id">Kitchen staff</label>
      <select id="staff_id" name="staff_id">{options(pairs, staff_id, "Choose staff member")}</select>
      <button class="btn" type="submit">Open queue</button>
    </form>"""


def render_table(headers: List[str], rows: List[List[object]]) -> str:
    if not rows:
        return "<p>No records found.</p>"
    th_html = "".join(f"<th>{esc(h)}</th>" for h in headers)
    tr_html = "".join(
        "<tr>" + "".join(f"<td>{esc(cell)}</td>" for cell in row) + "</tr>"
        for row in rows
    )
    return f"<table><thead><tr>{th_html}</tr></thead><tbody>{tr_html}</tbody></table>"

