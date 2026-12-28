"""Optional real PostgreSQL integration test (runs when TEST_DATABASE_URL is configured)."""

import os

import pytest
from sqlalchemy import create_engine, text

from app.core.config import get_settings


def _resolve_test_db_url() -> str | None:
    url = os.getenv("TEST_DATABASE_URL") or get_settings().TEST_DATABASE_URL
    if not url or "CHANGE_ME" in url:
        return None
    return url


TEST_DATABASE_URL = _resolve_test_db_url()


@pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="TEST_DATABASE_URL not configured; skipping live PostgreSQL integration test.",
)
def test_real_postgres_connectivity() -> None:
    assert TEST_DATABASE_URL is not None
    engine = create_engine(TEST_DATABASE_URL, pool_pre_ping=True)
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1")).scalar_one()
        assert result == 1
    finally:
        engine.dispose()
