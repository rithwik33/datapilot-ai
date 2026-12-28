"""Tests for root, health, liveness, readiness, and CORS behavior."""

from fastapi.testclient import TestClient


def test_root_endpoint(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["application"] == "DataPilot AI"
    assert data["version"] == "0.1.0"
    assert data["environment"] == "test"
    assert data["docs_url"] == "/docs"


def test_liveness_endpoint_independent_of_db(
    client: TestClient, monkeypatch
) -> None:
    monkeypatch.setattr(
        "app.api.v1.health.check_database_connection",
        lambda: (False, "unavailable"),
    )
    response = client.get("/api/v1/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


def test_health_endpoint_connected(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(
        "app.api.v1.health.check_database_connection",
        lambda: (True, "connected"),
    )
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {
        "application": "DataPilot AI",
        "version": "0.1.0",
        "status": "healthy",
        "database": "connected",
    }


def test_health_endpoint_degraded_without_leaking_secrets(
    client: TestClient, monkeypatch
) -> None:
    monkeypatch.setattr(
        "app.api.v1.health.check_database_connection",
        lambda: (False, "unavailable"),
    )
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body == {
        "application": "DataPilot AI",
        "version": "0.1.0",
        "status": "degraded",
        "database": "unavailable",
    }
    raw_text = response.text.lower()
    assert "traceback" not in raw_text
    assert "password" not in raw_text


def test_readiness_endpoint_ready(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(
        "app.api.v1.health.check_database_connection",
        lambda: (True, "connected"),
    )
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "connected"}


def test_readiness_endpoint_returns_503_when_db_unavailable(
    client: TestClient, monkeypatch
) -> None:
    monkeypatch.setattr(
        "app.api.v1.health.check_database_connection",
        lambda: (False, "unavailable"),
    )
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "database": "unavailable"}


def test_cors_allows_configured_frontend_origins(client: TestClient) -> None:
    for origin in ("http://localhost:5174", "http://127.0.0.1:5174"):
        response = client.options(
            "/api/v1/health",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
            },
        )
        assert response.status_code == 200
        assert response.headers.get("access-control-allow-origin") == origin


def test_cors_blocks_unconfigured_origin(client: TestClient) -> None:
    response = client.options(
        "/api/v1/health",
        headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert "access-control-allow-origin" not in response.headers
