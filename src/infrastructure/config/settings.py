"""Runtime settings, overridable with environment variables (docker-compose.yml sets them)."""

from __future__ import annotations

import os
from pathlib import Path

HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8000"))
MAX_FORM_BYTES = 100_000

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
