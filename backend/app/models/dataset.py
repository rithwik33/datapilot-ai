"""SQLAlchemy ORM models for datasets and immutable dataset versions."""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(UTC)


class Dataset(Base):
    """Metadata record for an uploaded CSV or Excel dataset."""

    __tablename__ = "datasets"
    __table_args__ = (
        CheckConstraint("file_size_bytes > 0", name="ck_datasets_file_size_positive"),
        CheckConstraint("row_count >= 0", name="ck_datasets_row_count_non_negative"),
        CheckConstraint("column_count >= 1", name="ck_datasets_column_count_positive"),
        CheckConstraint("file_format IN ('csv', 'xlsx')", name="ck_datasets_file_format"),
        Index("ix_datasets_name", "name"),
        Index("ix_datasets_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_format: Mapped[str] = mapped_column(String(16), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256_checksum: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True
    )
    row_count: Mapped[int] = mapped_column(Integer, nullable=False)
    column_count: Mapped[int] = mapped_column(Integer, nullable=False)
    worksheet_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    column_metadata: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, nullable=False, default=list
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    versions: Mapped[list["DatasetVersion"]] = relationship(
        back_populates="dataset",
        cascade="all, delete-orphan",
        order_by="DatasetVersion.version_number",
    )


class DatasetVersion(Base):
    """Immutable version snapshot of a dataset (version 1 is always the original upload)."""

    __tablename__ = "dataset_versions"
    __table_args__ = (
        UniqueConstraint("dataset_id", "version_number", name="uq_dataset_versions_number"),
        CheckConstraint("version_number >= 1", name="ck_dataset_versions_number_positive"),
        CheckConstraint("row_count >= 0", name="ck_dataset_versions_row_count_non_negative"),
        CheckConstraint("column_count >= 1", name="ck_dataset_versions_column_count_positive"),
        Index("ix_dataset_versions_dataset_id", "dataset_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    storage_reference: Mapped[str] = mapped_column(String(512), nullable=False)
    file_checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, nullable=False)
    column_count: Mapped[int] = mapped_column(Integer, nullable=False)
    version_type: Mapped[str] = mapped_column(String(32), nullable=False, default="raw")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    dataset: Mapped[Dataset] = relationship(back_populates="versions")
