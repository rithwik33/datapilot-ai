"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings loaded from environment or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "DataPilot AI"
    APP_ENV: str = "development"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    DATABASE_URL: str = (
        "postgresql+psycopg://datapilot_user:CHANGE_ME@127.0.0.1:5432/datapilot_ai"
    )
    TEST_DATABASE_URL: str | None = None
    FRONTEND_URL: str = "http://127.0.0.1:5173"
    LOG_LEVEL: str = "INFO"
    CORS_ORIGINS: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )
    DB_CONNECT_TIMEOUT_SECONDS: int = 3


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
