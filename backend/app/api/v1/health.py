"""Health check endpoints for liveness, readiness, and general status."""

from fastapi import APIRouter, Response, status

from app.core.config import get_settings
from app.core.database import check_database_connection
from app.schemas.health import HealthResponse, LivenessResponse, ReadinessResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    """Return application metadata and live database connectivity status."""
    settings = get_settings()
    db_ok, db_status = check_database_connection()
    return HealthResponse(
        application=settings.APP_NAME,
        version=settings.APP_VERSION,
        status="healthy" if db_ok else "degraded",
        database="connected" if db_status == "connected" else "unavailable",
    )


@router.get("/health/live", response_model=LivenessResponse)
def get_liveness() -> LivenessResponse:
    """Confirm the application process is running (independent of database)."""
    return LivenessResponse(status="alive")


@router.get("/health/ready", response_model=ReadinessResponse)
def get_readiness(response: Response) -> ReadinessResponse:
    """Confirm the application and PostgreSQL database are ready to serve traffic."""
    db_ok, _ = check_database_connection()
    if not db_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return ReadinessResponse(status="unavailable", database="unavailable")
    return ReadinessResponse(status="ready", database="connected")
