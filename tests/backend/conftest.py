"""Shared pytest fixtures for backend tests.

DATABASE_URL is overridden at module level (before any backend imports) so that
the psycopg connection pool is always created against the test database.
"""

import os
import struct
from pathlib import Path
from unittest.mock import patch

import pytest

# Override DATABASE_URL before any backend modules are imported so the lazy
# pool picks up the test database on its first call.
_TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql://postgres:postgres@localhost:15432/meetingmind_test",
)
os.environ["DATABASE_URL"] = _TEST_DATABASE_URL

# Never seed the demo meeting during tests — the empty-DB assertions depend on
# a truly empty database. (Startup seeding is opt-out via SEED_DEMO=0.)
os.environ["SEED_DEMO"] = "0"

import backend.db.connection as _conn_mod  # noqa: E402

# ---------------------------------------------------------------------------
# Database fixtures
# ---------------------------------------------------------------------------

def _apply_schema() -> None:
    """Execute schema.sql against the test database (idempotent)."""
    schema = (Path(__file__).parent.parent.parent / "backend" / "db" / "schema.sql").read_text()
    with _conn_mod.get_conn() as conn:
        conn.execute(schema)
        conn.commit()


@pytest.fixture(scope="session")
def test_database():
    """Apply schema to the test database once per session.

    Calls pytest.skip() (skipping all dependent tests) if the test database
    is unreachable — keeps the suite green in environments without PostgreSQL.
    """
    try:
        _apply_schema()
    except Exception as exc:
        pytest.skip(f"Test database unavailable — skipping DB tests: {exc}")

    yield

    _conn_mod.close_pool()


@pytest.fixture
def clean_db(test_database):
    """Truncate every table before and after each test for full isolation."""
    def _truncate() -> None:
        with _conn_mod.get_conn() as conn:
            conn.execute("TRUNCATE meetings CASCADE")
            conn.commit()

    _truncate()
    yield
    _truncate()


# ---------------------------------------------------------------------------
# HTTP client fixture (FastAPI TestClient)
# ---------------------------------------------------------------------------

@pytest.fixture
def client(clean_db, tmp_path, monkeypatch):
    """Return a TestClient with:
    - a clean database (via clean_db)
    - process_meeting mocked out so no background AI work is triggered
    - UPLOAD_DIR pointed at a temporary directory per test
    """
    from fastapi.testclient import TestClient

    from backend.main import app

    # Redirect file uploads to the per-test temp directory.
    monkeypatch.setattr("backend.api.meetings.UPLOAD_DIR", str(tmp_path))

    # Mock the heavy background task; we're only testing the HTTP layer.
    with patch("backend.api.meetings.process_meeting"):
        with TestClient(app, raise_server_exceptions=True) as c:
            yield c


# ---------------------------------------------------------------------------
# Audio helper fixture
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_wav() -> bytes:
    """Return bytes of a minimal valid WAV file (100 ms, 16 kHz, mono, 16-bit PCM)."""
    sample_rate = 16000
    num_channels = 1
    bits_per_sample = 16
    num_samples = 1600  # 100 ms
    data_size = num_samples * num_channels * (bits_per_sample // 8)
    byte_rate = sample_rate * num_channels * (bits_per_sample // 8)
    block_align = num_channels * (bits_per_sample // 8)

    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        36 + data_size,
        b"WAVE",
        b"fmt ",
        16,
        1,  # PCM
        num_channels,
        sample_rate,
        byte_rate,
        block_align,
        bits_per_sample,
        b"data",
        data_size,
    )
    return header + b"\x00" * data_size
