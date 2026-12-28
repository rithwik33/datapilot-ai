"""Synchronous SQLAlchemy 2.0 database engine, session factory, and health check."""

import logging
from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def create_db_engine(settings: Settings | None = None) -> Engine:
    """Create a configured SQLAlchemy engine with connection timeout handling."""
    cfg = settings or get_settings()
    connect_args: dict[str, object] = {}
    if cfg.DATABASE_URL.startswith("postgresql"):
        connect_args["connect_timeout"] = cfg.DB_CONNECT_TIMEOUT_SECONDS

    return create_engine(
        cfg.DATABASE_URL,
        pool_pre_ping=True,
        pool_recycle=1800,
        connect_args=connect_args,
    )


engine = create_db_engine()
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, class_=Session)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and ensure it is always closed."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_connection(db_engine: Engine | None = None) -> tuple[bool, str]:
    """Validate PostgreSQL connectivity without exposing credentials or stack traces."""
    target_engine = db_engine or engine
    try:
        with target_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, "connected"
    except SQLAlchemyError as exc:
        logger.warning("Database connectivity check failed: %s", type(exc).__name__)
        return False, "unavailable"
    except Exception as exc:  # pragma: no cover - defensive guard
        logger.warning("Unexpected database check error: %s", type(exc).__name__)
        return False, "unavailable"
