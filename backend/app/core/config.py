"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path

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
    FRONTEND_URL: str = "http://127.0.0.1:5174"
    LOG_LEVEL: str = "INFO"
    CORS_ORIGINS: list[str] = Field(
        default_factory=lambda: ["http://localhost:5174", "http://127.0.0.1:5174"]
    )
    DB_CONNECT_TIMEOUT_SECONDS: int = 3

    # Phase 2: Dataset storage & validation limits
    STORAGE_ROOT: str = str(Path(__file__).resolve().parents[3] / "data")
    MAX_UPLOAD_SIZE_MB: int = 20
    MAX_DATASET_ROWS: int = 100_000
    MAX_DATASET_COLUMNS: int = 200
    MAX_CELL_LENGTH: int = 10_000
    MAX_XLSX_UNCOMPRESSED_BYTES: int = 100 * 1024 * 1024
    MAX_XLSX_ARCHIVE_ENTRIES: int = 500
    MAX_XLSX_COMPRESSION_RATIO: float = 100.0

    @property
    def max_upload_size_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
