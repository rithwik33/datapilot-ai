"""Pydantic request and response schemas for dataset management."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ColumnMetadata(BaseModel):
    """Basic inferred metadata for a dataset column."""

    name: str
    dtype: str


class DatasetVersionResponse(BaseModel):
    """Serialized immutable dataset version snapshot."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    dataset_id: uuid.UUID
    version_number: int
    file_checksum: str
    row_count: int
    column_count: int
    version_type: str
    created_at: datetime


class DatasetSummary(BaseModel):
    """Dataset metadata returned in list and upload responses."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    original_filename: str
    file_format: str
    file_size_bytes: int
    sha256_checksum: str
    row_count: int
    column_count: int
    worksheet_name: str | None = None
    status: str
    current_version: int = 1
    created_at: datetime
    updated_at: datetime


class DatasetDetailResponse(DatasetSummary):
    """Detailed dataset metadata including column schemas and version history."""

    columns: list[ColumnMetadata] = Field(default_factory=list)
    versions: list[DatasetVersionResponse] = Field(default_factory=list)


class DatasetListResponse(BaseModel):
    """Paginated dataset list plus global aggregate statistics across all datasets."""

    items: list[DatasetSummary]
    total: int
    total_storage_bytes: int
    limit: int
    offset: int


class DatasetPreviewResponse(BaseModel):
    """Paginated row preview with column metadata and missing-value safe serialization."""

    dataset_id: uuid.UUID
    version_number: int
    worksheet_name: str | None = None
    columns: list[ColumnMetadata]
    rows: list[list[Any]]
    total_rows: int
    limit: int
    offset: int
