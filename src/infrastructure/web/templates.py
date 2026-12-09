"""Jinja2 setup: each module's templates/ folder plus shared/templates, addressed as "<folder>/<file>.html".

    render("ordering/place_order.html", data=...)  ->  src/modules/ordering/templates/place_order.html
    {% extends "shared/base.html" %}               ->  src/shared/templates/base.html
"""

from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, PrefixLoader, StrictUndefined, select_autoescape

SRC_DIR = Path(__file__).resolve().parents[2]

_folders = {"shared": SRC_DIR / "shared" / "templates"}
_folders.update({folder.parent.name: folder for folder in sorted((SRC_DIR / "modules").glob("*/templates"))})

env = Environment(
    loader=PrefixLoader({name: FileSystemLoader(str(path)) for name, path in _folders.items()}),
    autoescape=select_autoescape(["html"]),  # every {{ value }} is HTML-escaped unless marked safe
    undefined=StrictUndefined,  # a typo in a template fails loudly instead of printing nothing
    trim_blocks=True,
    lstrip_blocks=True,
)
env.filters["vnd"] = lambda amount: f"{amount:,.0f} VND"


def duration(minutes: int) -> str:
    """45 -> "45m", 80 -> "1h 20m", 3182 -> "2d 5h"."""
    days, rest = divmod(minutes, 1440)
    hours, mins = divmod(rest, 60)
    return f"{days}d {hours}h" if days else f"{hours}h {mins}m" if hours else f"{mins}m"


env.filters["duration"] = duration


def render(template: str, **context) -> str:
    return env.get_template(template).render(**context)
