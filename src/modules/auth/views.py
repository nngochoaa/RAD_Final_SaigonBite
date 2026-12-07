"""Views (HTML) - Auth: sign-in page, the signed-in user's permissions, access denied."""

from __future__ import annotations

from typing import Dict, List, Optional

from modules.auth.models import CRUD_CHECK, OPERATIONS, ROLE_LABELS, SignedInUser
from shared.layout import Markup, esc, render_notice, render_page, render_table


class LoginView:
    def render(self, accounts: Dict[str, List[Dict]], user: Optional[SignedInUser], notice: Optional[Dict] = None) -> str:
        body = f"<h1>Account</h1>{render_notice(notice)}"
        if user:
            body += f"""
            <div class="card">Signed in as <strong>{esc(user.full_name)}</strong> ({esc(user.role_label)})
              <form class="inline" method="post" action="/logout"><button class="btn" type="submit">Sign out</button></form>
              <h3>What you may do (CRUD Check)</h3>{self._permissions(user.role)}
            </div>"""
        body += '<p class="muted">Demo sign-in: choose an account. Each page then only allows what that role may do.</p>'
        for role, rows in accounts.items():
            buttons = [
                [
                    row["full_name"],
                    row["user_id"],
                    Markup(
                        '<form class="inline" method="post" action="/login">'
                        f'<input type="hidden" name="role" value="{esc(role)}">'
                        f'<input type="hidden" name="user_id" value="{esc(row["user_id"])}">'
                        f'<button class="btn" type="submit">Sign in</button></form>'
                    ),
                ]
                for row in rows
            ]
            body += f'<div class="card"><h3 style="margin-top:0;">{esc(ROLE_LABELS[role])}</h3>{render_table(["Name", "ID", ""], buttons)}</div>'
        return render_page("Account", "/login", body)

    @staticmethod
    def _permissions(role: str) -> str:
        rows = [
            [entity] + ["; ".join(sorted(cell[op])) or "—" for op in OPERATIONS]
            for (row_role, entity), cell in CRUD_CHECK.items()
            if row_role == role
        ]
        return render_table(["Entity", "Create", "Read", "Update", "Delete / archive"], rows)


class AccessDeniedView:
    def render(self, status_code: int, message: str) -> str:
        title = "Please sign in" if status_code == 401 else "Not allowed"
        body = f"""
        <h1>{esc(title)}</h1>
        <div class="notice error">{esc(message)}</div>
        <p><a class="btn" href="/login">{"Sign in" if status_code == 401 else "Switch account"}</a></p>
        """
        return render_page(title, "", body)
