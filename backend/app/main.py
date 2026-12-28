"""FastAPI application factory and entrypoint."""

import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import api_v1_router
from app.core.config import Settings, get_settings
from app.core.database import engine
from app.core.exceptions import AppError
from app.core.logging import configure_logging
from app.schemas.health import RootResponse

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Manage application startup and shutdown resources."""
    yield
    engine.dispose()


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    cfg = settings or get_settings()
    configure_logging(cfg.LOG_LEVEL)

    docs_url = "/docs" if cfg.APP_ENV != "production" or cfg.DEBUG else None
    redoc_url = "/redoc" if docs_url else None

    application = FastAPI(
        title=cfg.APP_NAME,
        version=cfg.APP_VERSION,
        docs_url=docs_url,
        redoc_url=redoc_url,
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        request_id = f"req_{uuid.uuid4().hex[:12]}"
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                    "request_id": request_id,
                }
            },
        )

    @application.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        request_id = f"req_{uuid.uuid4().hex[:12]}"
        logger.exception("Unhandled error (%s): %s", request_id, type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected internal error occurred.",
                    "details": {},
                    "request_id": request_id,
                }
            },
        )

    @application.get("/", response_model=RootResponse, tags=["root"])
    def read_root() -> RootResponse:
        """Return basic application metadata."""
        return RootResponse(
            application=cfg.APP_NAME,
            version=cfg.APP_VERSION,
            environment=cfg.APP_ENV,
            docs_url=docs_url,
        )

    application.include_router(api_v1_router)
    return application


app = create_app()
