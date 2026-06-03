"""Database connection layer.

Two backends are supported:

- **PostgreSQL** (default) — production setup, via psycopg v3 + ConnectionPool.
- **SQLite** (fallback) — selected automatically when DATABASE_URL is unset or
  starts with `sqlite://`. Used by Hugging Face Spaces deployments where a
  separate Postgres service is not available.

The public surface (`get_conn`, `init_db`, `check_connection`, `close_pool`)
is identical for both backends so the rest of the codebase doesn't care which
one is active.
"""

import json
import logging
import os
import re
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

load_dotenv()

log = logging.getLogger(__name__)

DATABASE_URL: str = os.getenv("DATABASE_URL", "")

# ---------------------------------------------------------------------------
# Backend selection
# ---------------------------------------------------------------------------

def _is_sqlite_backend() -> bool:
    """Return True if we should use SQLite (no Postgres URL configured)."""
    return not DATABASE_URL or DATABASE_URL.startswith("sqlite://")


def _sqlite_path() -> str:
    """Resolve the SQLite database file path.

    - `sqlite:///path/to/file.db`  → `/path/to/file.db`
    - `sqlite://` or unset         → `./data/meetingmind.db`
    """
    if DATABASE_URL.startswith("sqlite:///"):
        return DATABASE_URL[len("sqlite:///"):]
    fallback = Path(os.getenv("SQLITE_PATH", "./data/meetingmind.db"))
    fallback.parent.mkdir(parents=True, exist_ok=True)
    return str(fallback)


_USE_SQLITE = _is_sqlite_backend()


# ---------------------------------------------------------------------------
# PostgreSQL pool (only initialised when needed)
# ---------------------------------------------------------------------------

_pg_pool: Any = None


def _get_pg_pool() -> Any:
    """Lazily create the psycopg connection pool."""
    global _pg_pool
    if _pg_pool is None:
        # Import lazily so SQLite-only environments don't need psycopg installed
        # with full features.
        from psycopg.rows import dict_row  # noqa: WPS433
        from psycopg_pool import ConnectionPool  # noqa: WPS433

        _pg_pool = ConnectionPool(
            conninfo=DATABASE_URL,
            min_size=2,
            max_size=10,
            kwargs={"row_factory": dict_row},
        )
        log.info("PostgreSQL connection pool created (min=2, max=10)")
    return _pg_pool


# ---------------------------------------------------------------------------
# SQLite connection (single connection guarded by a lock — single-user demos)
# ---------------------------------------------------------------------------

_sqlite_conn: sqlite3.Connection | None = None
_sqlite_lock = threading.RLock()


def _get_sqlite_conn() -> sqlite3.Connection:
    """Lazily create the shared sqlite3 connection."""
    global _sqlite_conn
    if _sqlite_conn is None:
        path = _sqlite_path()
        _sqlite_conn = sqlite3.connect(
            path,
            check_same_thread=False,
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        _sqlite_conn.row_factory = sqlite3.Row
        _sqlite_conn.execute("PRAGMA foreign_keys = ON")
        log.info("SQLite database opened at %s", path)
    return _sqlite_conn


class _SqliteCursor:
    """Wraps sqlite3.Cursor to expose `.fetchone()`/`.fetchall()` returning dicts."""

    def __init__(self, cursor: sqlite3.Cursor) -> None:
        self._cursor = cursor

    def fetchone(self) -> dict | None:
        row = self._cursor.fetchone()
        return dict(row) if row is not None else None

    def fetchall(self) -> list[dict]:
        return [dict(r) for r in self._cursor.fetchall()]

    @property
    def rowcount(self) -> int:
        return self._cursor.rowcount


# Maps Postgres %s placeholders to SQLite ? placeholders, and rewrites a few
# Postgres-specific clauses to their SQLite equivalents.
_PG_PLACEHOLDER = re.compile(r"%s")


def _translate_sql(sql: str) -> str:
    """Adapt PostgreSQL SQL strings to SQLite syntax."""
    # %s → ?
    sql = _PG_PLACEHOLDER.sub("?", sql)
    # SERIAL → INTEGER (SQLite auto-increments INTEGER PRIMARY KEY columns).
    sql = re.sub(r"\bSERIAL\b", "INTEGER", sql)
    # TIMESTAMPTZ → TEXT (ISO8601 strings).
    sql = re.sub(r"\bTIMESTAMPTZ\b", "TEXT", sql)
    # NOW() → CURRENT_TIMESTAMP — note: \b does not work next to '(' so we
    # match the literal call form here.
    sql = re.sub(r"NOW\s*\(\s*\)", "CURRENT_TIMESTAMP", sql, flags=re.IGNORECASE)
    # JSONB → TEXT (json.dumps/loads in Python).
    sql = re.sub(r"\bJSONB\b", "TEXT", sql)
    # REAL is already valid in SQLite — no rewrite needed.
    return sql


class _SqliteConnectionAdapter:
    """Connection wrapper exposing a psycopg-like interface for SQLite."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def execute(self, sql: str, params: tuple | list | None = None) -> _SqliteCursor:
        translated = _translate_sql(sql)
        with _sqlite_lock:
            if params is None:
                cursor = self._conn.execute(translated)
            else:
                cursor = self._conn.execute(translated, params)
            return _SqliteCursor(cursor)

    def executescript(self, sql: str) -> None:
        with _sqlite_lock:
            self._conn.executescript(_translate_sql(sql))

    def commit(self) -> None:
        with _sqlite_lock:
            self._conn.commit()

    def rollback(self) -> None:
        with _sqlite_lock:
            self._conn.rollback()

    def cursor(self) -> "_SqliteBatchCursor":
        return _SqliteBatchCursor(self._conn)


class _SqliteBatchCursor:
    """Context-managed batch cursor that exposes `executemany`."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        self._cursor: sqlite3.Cursor | None = None

    def __enter__(self) -> "_SqliteBatchCursor":
        self._cursor = self._conn.cursor()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._cursor is not None:
            self._cursor.close()

    def executemany(self, sql: str, seq: list[tuple]) -> None:
        translated = _translate_sql(sql)
        with _sqlite_lock:
            self._cursor.executemany(translated, list(seq))


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

@contextmanager
def get_conn():
    """Yield a connection. Postgres backend returns a psycopg connection from
    the pool; SQLite backend yields a small adapter exposing the same
    `execute`/`commit`/`cursor`/`executescript` surface.
    """
    if _USE_SQLITE:
        yield _SqliteConnectionAdapter(_get_sqlite_conn())
        return

    pool = _get_pg_pool()
    with pool.connection() as conn:
        yield conn


def init_db() -> None:
    """Read schema.sql and execute it — idempotent."""
    schema_path = Path(__file__).parent / "schema.sql"
    sql = schema_path.read_text(encoding="utf-8")

    if _USE_SQLITE:
        with get_conn() as conn:
            conn.executescript(sql)
            conn.commit()
        log.info("SQLite schema applied successfully")
        _apply_post_migrations()
        return

    with get_conn() as conn:
        conn.execute(sql)
        conn.commit()
    log.info("PostgreSQL schema applied successfully")
    _apply_post_migrations()


def _apply_post_migrations() -> None:
    """Idempotent ALTER-style migrations for columns added after the initial
    schema landed. `CREATE TABLE IF NOT EXISTS` won't update an existing
    table, so columns added later have to be patched in separately.

    Each statement is tried in its own transaction and silently skipped if it
    fails — typically because the column already exists on this database.
    """
    statements = [
        # action_items.done — persists action-item checkbox state from the UI.
        "ALTER TABLE action_items ADD COLUMN done BOOLEAN NOT NULL DEFAULT FALSE",
        # meetings.fail_reason — exception text from the pipeline so the UI
        # can surface why a meeting failed instead of a hardcoded placeholder.
        "ALTER TABLE meetings ADD COLUMN fail_reason TEXT",
    ]
    for stmt in statements:
        try:
            with get_conn() as conn:
                conn.execute(stmt)
                conn.commit()
        except Exception as exc:
            log.debug("Skipping migration (likely already applied): %s — %s", stmt, exc)


def check_connection() -> bool:
    """Return True if we can reach the database, False otherwise."""
    try:
        with get_conn() as conn:
            conn.execute("SELECT 1")
        return True
    except Exception:
        log.exception("Database connection check failed")
        return False


def close_pool() -> None:
    """Shut down the connection pool / close the SQLite handle."""
    global _pg_pool, _sqlite_conn
    if _pg_pool is not None:
        _pg_pool.close()
        _pg_pool = None
        log.info("PostgreSQL connection pool closed")
    if _sqlite_conn is not None:
        _sqlite_conn.close()
        _sqlite_conn = None
        log.info("SQLite connection closed")


# ---------------------------------------------------------------------------
# JSON helpers — Postgres uses JSONB (psycopg.types.json.Json); SQLite needs
# explicit json.dumps/loads. Query code calls these helpers so it stays
# backend-agnostic.
# ---------------------------------------------------------------------------

def json_param(value: Any) -> Any:
    """Adapt a JSON-shaped value for the active database backend."""
    if _USE_SQLITE:
        return json.dumps(value if value is not None else [])
    # Lazy import to keep SQLite-only deploys lightweight.
    from psycopg.types.json import Json  # noqa: WPS433
    return Json(value)


def json_load(value: Any) -> Any:
    """Decode a JSON column read from the active backend into Python data."""
    if value is None:
        return []
    if isinstance(value, (list, dict)):
        return value  # Postgres JSONB is returned as native Python.
    if isinstance(value, (bytes, bytearray)):
        value = value.decode("utf-8")
    return json.loads(value)


def is_sqlite() -> bool:
    """Return True if SQLite is the active backend."""
    return _USE_SQLITE
