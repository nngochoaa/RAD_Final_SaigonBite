"""Runtime settings, overridable with environment variables (docker-compose.yml sets them)."""

from __future__ import annotations

import os
import secrets
from pathlib import Path

HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8000"))
MAX_FORM_BYTES = 100_000
# A-10: a Pending order nobody accepts or rejects within this many minutes is cancelled (team value, not confirmed).
ORDER_CONFIRMATION_TIMEOUT_MINUTES = int(os.environ.get("ORDER_CONFIRMATION_TIMEOUT_MINUTES", "15"))

# Signs the sign-in cookie. Unset -> a random key per start, so everyone is signed out when the app restarts.
SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
SESSION_HOURS = 12

DATABASE_DIR = Path(__file__).resolve().parent.parent / "database"
DB_PATH = DATABASE_DIR / "saigonbite.db"
SCHEMA_PATH = DATABASE_DIR / "schema.sql"
SEED_PATH = DATABASE_DIR / "seed.sql"

# MySQL is used when MYSQL_HOST is set (Docker); otherwise the local SQLite file above.
MYSQL_HOST = os.environ.get("MYSQL_HOST", "")
MYSQL_PORT = int(os.environ.get("MYSQL_PORT", "3306"))
MYSQL_USER = os.environ.get("MYSQL_USER", "saigonbite")
MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "saigonbite")
MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "saigonbite")
