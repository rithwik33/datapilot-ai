"""FastAPI application factory and entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import api_v1_router
from app.core.config import Settings, get_settings
from app.core.database import engine
from app.core.logging import configure_logging
from app.schemas.health import RootResponse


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
