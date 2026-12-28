"""Shared pytest fixtures for backend unit and API integration tests."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


@pytest.fixture
def test_settings() -> Settings:
    """Return isolated test settings without reading local .env secrets."""
    return Settings(
        APP_NAME="DataPilot AI",
        APP_ENV="test",
        APP_VERSION="0.1.0",
        DEBUG=True,
        DATABASE_URL="postgresql+psycopg://test:test@127.0.0.1:5432/datapilot_test",
        FRONTEND_URL="http://127.0.0.1:5174",
        LOG_LEVEL="WARNING",
        CORS_ORIGINS=["http://localhost:5174", "http://127.0.0.1:5174"],
    )


@pytest.fixture
def client(test_settings: Settings) -> TestClient:
    """Create a FastAPI TestClient using test settings."""
    app = create_app(settings=test_settings)
    with TestClient(app) as test_client:
        yield test_client
