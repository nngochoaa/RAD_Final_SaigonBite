"""Database connection (MySQL in Docker, SQLite locally), query helpers and UnitOfWork.

Repositories write SQL once with `?` placeholders and call conn.execute(sql, params);
MySQLConnection gives a PyMySQL connection that same sqlite3-style interface.
"""

from __future__ import annotations

import re
import sqlite3
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set

from infrastructure.config import settings
from infrastructure.config.settings import DB_PATH, SCHEMA_PATH, SEED_PATH

DEFAULT_DB_PATH = DB_PATH  # module-level so tests can point it at a temporary database
# None -> SQLite. Module-level so tests can point it at a test database.
MYSQL: Optional[Dict] = dict(
    host=settings.MYSQL_HOST, port=settings.MYSQL_PORT, user=settings.MYSQL_USER,
    password=settings.MYSQL_PASSWORD, database=settings.MYSQL_DATABASE,
) if settings.MYSQL_HOST else None


class MySQLConnection:
    """Wraps a PyMySQL connection so repositories can use conn.execute(sql, params) as with sqlite3."""

    def __init__(self, **config) -> None:
        import pymysql  # only needed when MySQL is configured

        self.raw = pymysql.connect(
            **config, charset="utf8mb4", cursorclass=pymysql.cursors.DictCursor,
            client_flag=pymysql.constants.CLIENT.FOUND_ROWS,  # rowcount = rows matched, as in SQLite
        )

    def execute(self, sql: str, params: Sequence = ()):
        cur = self.raw.cursor()
        # None (not ()) so PyMySQL skips %-formatting when there are no parameters.
        cur.execute(sql.replace("?", "%s"), tuple(params) or None)
        return cur

    def commit(self) -> None:
        self.raw.commit()

    def rollback(self) -> None:
        self.raw.rollback()

    def close(self) -> None:
        self.raw.close()


def get_connection(db_path: Optional[Path] = None):
    if MYSQL is not None:
        return MySQLConnection(**MYSQL)
    conn = sqlite3.connect(str(db_path or DEFAULT_DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _statements(path: Path) -> List[str]:
    """Split a .sql file into statements: drop comment lines, split on ';' at the end of a line."""
    text = "\n".join(line for line in path.read_text(encoding="utf-8").splitlines() if not line.lstrip().startswith("--"))
    return [s.strip() for s in re.split(r";\s*$", text, flags=re.MULTILINE) if s.strip()]


def _existing_tables(conn) -> Set[str]:
    if MYSQL is not None:
        return {next(iter(row.values())) for row in conn.execute("SHOW TABLES").fetchall()}
    return {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()}


def _table_of(statement: str) -> str:
    """The table a CREATE TABLE / CREATE INDEX ... ON / INSERT INTO statement writes to."""
    match = re.match(r"(?:CREATE TABLE IF NOT EXISTS|CREATE INDEX \w+ ON|INSERT INTO)\s+(\w+)", statement, re.IGNORECASE)
    return match.group(1) if match else ""


# Columns added to schema.sql after databases were already made: (table, column, definition, backfill).
# Added as nullable, since old rows have no value; the app checks the rule for new rows.
ADDED_COLUMNS = [
    ("foreign_tourists", "email", "VARCHAR(255)", [
        ("UPDATE foreign_tourists SET email = ? WHERE customer_id = ?", ("emily.carter@example.com", "cust-tour-01")),
        ("UPDATE foreign_tourists SET email = ? WHERE customer_id = ?", ("kenji.takahashi@example.com", "cust-tour-02")),
    ]),
]


def _columns(conn, table: str) -> Set[str]:
    if MYSQL is not None:
        return {row["Field"] for row in conn.execute(f"SHOW COLUMNS FROM {table}").fetchall()}
    return {row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}


def _allow_discrepancy_payments(conn) -> None:
    """UC4 3.2a added the 'Discrepancy' payment status; widen the status CHECK of payments tables made before it."""
    if MYSQL is not None:
        checks = conn.execute(
            """
            SELECT cc.CONSTRAINT_NAME AS name FROM information_schema.CHECK_CONSTRAINTS cc
            JOIN information_schema.TABLE_CONSTRAINTS tc
              ON tc.CONSTRAINT_SCHEMA = cc.CONSTRAINT_SCHEMA AND tc.CONSTRAINT_NAME = cc.CONSTRAINT_NAME
            WHERE cc.CONSTRAINT_SCHEMA = DATABASE() AND tc.TABLE_NAME = 'payments'
              AND cc.CHECK_CLAUSE LIKE '%Refunded%' AND cc.CHECK_CLAUSE NOT LIKE '%Discrepancy%'
            """
        ).fetchall()
        for check in checks:
            conn.execute(f"ALTER TABLE payments DROP CHECK `{check['name']}`")
            conn.execute("ALTER TABLE payments ADD CHECK (status IN ('Unpaid', 'Paid', 'Discrepancy', 'Refunded'))")
        return
    if "Discrepancy" in conn.execute("SELECT sql FROM sqlite_master WHERE name = 'payments'").fetchone()[0]:
        return
    # SQLite cannot alter a CHECK: rebuild the table from schema.sql and copy the rows (no table references payments).
    statements = [s for s in _statements(SCHEMA_PATH) if _table_of(s) == "payments"]
    columns = ", ".join(row[1] for row in conn.execute("PRAGMA table_info(payments)").fetchall())
    conn.execute("ALTER TABLE payments RENAME TO payments_before_discrepancy")
    conn.execute(statements[0])  # CREATE TABLE
    conn.execute(f"INSERT INTO payments ({columns}) SELECT {columns} FROM payments_before_discrepancy")
    conn.execute("DROP TABLE payments_before_discrepancy")
    for statement in statements[1:]:  # its indexes went with the old table
        conn.execute(statement)


def ensure_database_initialized(db_path: Optional[Path] = None) -> None:
    """Create every table from schema.sql that the database lacks, with its rows from seed.sql.

    A new database gets everything; an older one also gets tables added to schema.sql since it was made.
    Columns listed in ADDED_COLUMNS are added to older tables that lack them.
    shortcut: other column changes are not applied (reset the database for those);
    switch to a migration tool such as Alembic once the schema changes often.
    """
    path = db_path or DEFAULT_DB_PATH
    if MYSQL is None:
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = get_connection(path)
    try:
        existing = _existing_tables(conn)
        for statement in _statements(SCHEMA_PATH) + _statements(SEED_PATH):
            if _table_of(statement) not in existing:
                conn.execute(statement)
        for table, column, definition, backfill in ADDED_COLUMNS:
            if table in existing and column not in _columns(conn, table):
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
                for sql, params in backfill:
                    conn.execute(sql, params)
        if "payments" in existing:
            _allow_discrepancy_payments(conn)
        conn.commit()
    finally:
        conn.close()


def _plain(value):
    # MySQL returns SUM()/AVG() as Decimal; the app works with int/float like SQLite gives.
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    return value


def query_all(sql: str, params: Sequence = (), conn=None) -> List[Dict]:
    """Run a SELECT on the given transaction connection, or on a short-lived one."""
    c = conn or get_connection()
    try:
        return [{k: _plain(v) for k, v in dict(r).items()} for r in c.execute(sql, params).fetchall()]
    finally:
        if conn is None:
            c.close()


def query_one(sql: str, params: Sequence = (), conn=None) -> Optional[Dict]:
    rows = query_all(sql, params, conn)
    return rows[0] if rows else None


def insert_row(conn, table: str, values: Dict) -> None:
    """INSERT one row. table and keys are always code constants, never user input."""
    columns = ", ".join(values)
    marks = ", ".join("?" * len(values))
    conn.execute(f"INSERT INTO {table} ({columns}) VALUES ({marks})", tuple(values.values()))


class UnitOfWork:
    """Transaction boundary matching the Data Access <<interface>> UnitOfWork.

    Write transactions run one at a time, so check-then-update (e.g. "order still Pending?") is atomic:
    SQLite takes its write lock with BEGIN IMMEDIATE; MySQL takes a named lock.
    """

    LOCK = "saigonbite_unit_of_work"

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self._db_path = db_path or DEFAULT_DB_PATH
        self.conn = None

    def begin(self) -> None:
        self.conn = get_connection(self._db_path)
        if MYSQL is None:
            self.conn.execute("BEGIN IMMEDIATE")
        elif self.conn.execute("SELECT GET_LOCK(?, 10) AS ok", (self.LOCK,)).fetchone()["ok"] != 1:
            self.conn.close()
            self.conn = None
            raise TimeoutError("Database is busy, please try again.")

    def _finish(self, commit: bool) -> None:
        if self.conn is None:
            return
        try:
            self.conn.commit() if commit else self.conn.rollback()
        finally:
            if MYSQL is not None:
                self.conn.execute("SELECT RELEASE_LOCK(?)", (self.LOCK,))
            self.conn.close()
            self.conn = None

    def commit(self) -> None:
        self._finish(commit=True)

    def rollback(self) -> None:
        self._finish(commit=False)

    def __enter__(self) -> "UnitOfWork":
        self.begin()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self._finish(commit=exc_type is None)
