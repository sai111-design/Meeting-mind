"""PostgreSQL connection pool and schema migration via psycopg v3."""

import logging
import os
from contextlib import contextmanager
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from dotenv import load_dotenv

load_dotenv()

log = logging.getLogger(__name__)

DATABASE_URL: str = os.getenv("DATABASE_URL", "")

_pool: ConnectionPool | None = None


def _get_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        if not DATABASE_URL:
            raise RuntimeError(
                "DATABASE_URL is not set. "
                "Copy .env.example to .env and fill in the connection string."
            )
        _pool = ConnectionPool(
            conninfo=DATABASE_URL,
            min_size=2,
            max_size=10,
            kwargs={"row_factory": dict_row},
        )
        log.info("Connection pool created (min=2, max=10)")
    return _pool


@contextmanager
def get_conn():
    """Yield a connection from the pool with dict_row factory."""
    pool = _get_pool()
    with pool.connection() as conn:
        yield conn


def init_db() -> None:
    """Read schema.sql and execute it — idempotent via IF NOT EXISTS."""
    schema_path = Path(__file__).parent / "schema.sql"
    sql = schema_path.read_text(encoding="utf-8")
    with get_conn() as conn:
        conn.execute(sql)
        conn.commit()
    log.info("Database schema applied successfully")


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
    """Shut down the connection pool."""
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None
        log.info("Connection pool closed")
