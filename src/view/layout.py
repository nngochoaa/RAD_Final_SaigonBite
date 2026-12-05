"""Shared HTML layout and styling for SaigonBite View layer."""

from __future__ import annotations

import html


def render_page(title: str, active_path: str, body_html: str) -> str:
    nav_items = [
        ("/", "Home"),
        ("/uc1", "UC1 Place Order"),
        ("/uc2", "UC2 Confirm/Reject"),
        ("/uc3", "UC3 Kitchen Prep"),
        ("/uc4", "UC4 Deliver"),
        ("/uc5", "UC5 Catalogue"),
        ("/uc6", "UC6 Reports"),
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
  </style>
</head>
<body>
  <header>
    <div class="brand">Saigon<span>Bite</span> · 4-Layer Skeleton</div>
    <nav>{"".join(nav_links)}</nav>
  </header>
  <main>
    {body_html}
  </main>
</body>
</html>
"""
