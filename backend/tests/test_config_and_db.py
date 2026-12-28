"""Tests for configuration loading, database connectivity checks, and session cleanup."""

from unittest.mock import MagicMock

from sqlalchemy.exc import OperationalError

from app.core.config import Settings
from app.core.database import check_database_connection, get_db


def test_settings_load_from_env(monkeypatch) -> None:
    monkeypatch.setenv("APP_NAME", "DataPilot Test")
    monkeypatch.setenv("APP_VERSION", "0.1.0")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")

    cfg = Settings(_env_file=None)
    assert cfg.APP_NAME == "DataPilot Test"
    assert cfg.APP_VERSION == "0.1.0"
    assert cfg.LOG_LEVEL == "DEBUG"


def test_check_database_connection_success() -> None:
    mock_conn = MagicMock()
    mock_engine = MagicMock()
    mock_engine.connect.return_value.__enter__.return_value = mock_conn

    ok, status = check_database_connection(mock_engine)
    assert ok is True
    assert status == "connected"
    mock_conn.execute.assert_called_once()


def test_check_database_connection_failure_returns_safe_status() -> None:
    mock_engine = MagicMock()
    mock_engine.connect.side_effect = OperationalError(
        "SELECT 1", {}, Exception("secret_password_should_not_leak")
    )

    ok, status = check_database_connection(mock_engine)
    assert ok is False
    assert status == "unavailable"


def test_get_db_closes_session_on_exit(monkeypatch) -> None:
    mock_session = MagicMock()
    monkeypatch.setattr("app.core.database.SessionLocal", lambda: mock_session)

    gen = get_db()
    yielded = next(gen)
    assert yielded is mock_session
    gen.close()
    mock_session.close.assert_called_once()
