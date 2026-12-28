"""Schemas for root and health check endpoints."""

from typing import Literal

from pydantic import BaseModel


class RootResponse(BaseModel):
    """Application metadata returned at GET /."""

    application: str
    version: str
    environment: str
    docs_url: str | None


class LivenessResponse(BaseModel):
    """Liveness probe response independent of database state."""

    status: Literal["alive"]


class ReadinessResponse(BaseModel):
    """Readiness probe response reflecting database availability."""

    status: Literal["ready", "unavailable"]
    database: Literal["connected", "unavailable"]


class HealthResponse(BaseModel):
    """Overall application and database health response."""

    application: str
    version: str
    status: Literal["healthy", "degraded"]
    database: Literal["connected", "unavailable"]
