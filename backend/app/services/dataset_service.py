"""Dataset management service handling upload, duplicate checks, listing, preview, and deletion."""

import uuid

from fastapi import UploadFile
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import DatasetNotFoundError, DuplicateDatasetError
from app.models.dataset import Dataset, DatasetVersion
from app.schemas.dataset import (
    ColumnMetadata,
    DatasetDetailResponse,
    DatasetListResponse,
    DatasetPreviewResponse,
    DatasetSummary,
    DatasetVersionResponse,
)
from app.services.storage import StorageService
from app.services.validation import (
    read_preview_rows,
    sanitize_filename,
    validate_and_parse_dataset,
)


def _to_summary(dataset: Dataset, current_version: int = 1) -> DatasetSummary:
    return DatasetSummary(
        id=dataset.id,
        name=dataset.name,
        original_filename=dataset.original_filename,
        file_format=dataset.file_format,
        file_size_bytes=dataset.file_size_bytes,
        sha256_checksum=dataset.sha256_checksum,
        row_count=dataset.row_count,
        column_count=dataset.column_count,
        worksheet_name=dataset.worksheet_name,
        status=dataset.status,
        current_version=current_version,
        created_at=dataset.created_at,
        updated_at=dataset.updated_at,
    )


def _to_detail(dataset: Dataset) -> DatasetDetailResponse:
    versions = [DatasetVersionResponse.model_validate(v) for v in dataset.versions]
    current_version = max((v.version_number for v in versions), default=1)
    columns = [ColumnMetadata(**c) for c in (dataset.column_metadata or [])]
    return DatasetDetailResponse(
        **_to_summary(dataset, current_version=current_version).model_dump(),
        columns=columns,
        versions=versions,
    )


class DatasetService:
    """Coordinates dataset validation, immutable storage, and PostgreSQL persistence."""

    def __init__(self, db: Session, storage: StorageService, settings: Settings) -> None:
        self.db = db
        self.storage = storage
        self.settings = settings

    async def upload_dataset(
        self, upload_file: UploadFile, display_name: str | None = None
    ) -> DatasetDetailResponse:
        inferred_name, safe_filename, file_format = sanitize_filename(upload_file.filename)
        final_name = (display_name or "").strip()[:255] or inferred_name

        temp = await self.storage.stream_to_temp(
            upload_file=upload_file,
            max_size_bytes=self.settings.max_upload_size_bytes,
            extension=file_format,
        )
        dataset_id = uuid.uuid4()
        promoted = False

        try:
            # Fast duplicate check before expensive parsing
            existing = self.db.execute(
                select(Dataset).where(Dataset.sha256_checksum == temp.sha256_checksum)
            ).scalar_one_or_none()
            if existing is not None:
                self.storage.remove_file(temp.temp_path)
                raise DuplicateDatasetError(_to_summary(existing).model_dump(mode="json"))

            parsed = validate_and_parse_dataset(temp.temp_path, file_format, self.settings)

            storage_ref = self.storage.promote_temp_to_raw(
                temp.temp_path, dataset_id=dataset_id, file_format=file_format
            )
            promoted = True

            dataset = Dataset(
                id=dataset_id,
                name=final_name,
                original_filename=safe_filename,
                file_format=parsed.file_format,
                file_size_bytes=temp.size_bytes,
                sha256_checksum=temp.sha256_checksum,
                row_count=parsed.row_count,
                column_count=parsed.column_count,
                worksheet_name=parsed.worksheet_name,
                column_metadata=parsed.columns,
                status="active",
            )
            version_1 = DatasetVersion(
                dataset_id=dataset_id,
                version_number=1,
                storage_reference=storage_ref,
                file_checksum=temp.sha256_checksum,
                row_count=parsed.row_count,
                column_count=parsed.column_count,
                version_type="raw",
            )
            self.db.add(dataset)
            self.db.add(version_1)
            self.db.commit()
            self.db.refresh(dataset)
            return _to_detail(dataset)
        except IntegrityError as exc:
            self.db.rollback()
            if promoted:
                self.storage.delete_dataset_artifacts(dataset_id)
            else:
                self.storage.remove_file(temp.temp_path)
            existing = self.db.execute(
                select(Dataset).where(Dataset.sha256_checksum == temp.sha256_checksum)
            ).scalar_one_or_none()
            if existing is not None:
                raise DuplicateDatasetError(_to_summary(existing).model_dump(mode="json")) from exc
            raise
        except Exception:
            self.db.rollback()
            if promoted:
                self.storage.delete_dataset_artifacts(dataset_id)
            else:
                self.storage.remove_file(temp.temp_path)
            raise

    def list_datasets(
        self, search: str | None = None, limit: int = 20, offset: int = 0
    ) -> DatasetListResponse:
        # Global totals across ALL datasets (independent of pagination/search)
        total_all, total_storage = self.db.execute(
            select(
                func.count(Dataset.id),
                func.coalesce(func.sum(Dataset.file_size_bytes), 0),
            )
        ).one()

        query = select(Dataset)
        if search and search.strip():
            term = f"%{search.strip()}%"
            query = query.where(Dataset.name.ilike(term))
        total_filtered = (
            self.db.execute(select(func.count()).select_from(query.subquery())).scalar_one()
        )
        datasets = (
            self.db.execute(
                query.order_by(Dataset.created_at.desc()).limit(limit).offset(offset)
            )
            .scalars()
            .all()
        )

        items = [
            _to_summary(ds, current_version=max((v.version_number for v in ds.versions), default=1))
            for ds in datasets
        ]
        return DatasetListResponse(
            items=items,
            total=int(total_filtered if (search and search.strip()) else total_all),
            total_storage_bytes=int(total_storage),
            limit=limit,
            offset=offset,
        )

    def get_dataset(self, dataset_id: uuid.UUID) -> DatasetDetailResponse:
        dataset = self.db.get(Dataset, dataset_id)
        if dataset is None:
            raise DatasetNotFoundError(str(dataset_id))
        return _to_detail(dataset)

    def list_versions(self, dataset_id: uuid.UUID) -> list[DatasetVersionResponse]:
        dataset = self.db.get(Dataset, dataset_id)
        if dataset is None:
            raise DatasetNotFoundError(str(dataset_id))
        return [DatasetVersionResponse.model_validate(v) for v in dataset.versions]

    def preview_dataset(
        self,
        dataset_id: uuid.UUID,
        version_number: int | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> DatasetPreviewResponse:
        dataset = self.db.get(Dataset, dataset_id)
        if dataset is None:
            raise DatasetNotFoundError(str(dataset_id))
        if not dataset.versions:
            raise DatasetNotFoundError(str(dataset_id))

        if version_number is not None:
            version = next(
                (v for v in dataset.versions if v.version_number == version_number), None
            )
            if version is None:
                raise DatasetNotFoundError(f"{dataset_id}@v{version_number}")
        else:
            version = max(dataset.versions, key=lambda v: v.version_number)

        file_path = self.storage.resolve_relative_path(version.storage_reference)
        columns = [ColumnMetadata(**c) for c in (dataset.column_metadata or [])]
        col_names = [c.name for c in columns]
        rows = read_preview_rows(file_path, dataset.file_format, offset, limit, col_names)
        return DatasetPreviewResponse(
            dataset_id=dataset.id,
            version_number=version.version_number,
            worksheet_name=dataset.worksheet_name,
            columns=columns,
            rows=rows,
            total_rows=version.row_count,
            limit=limit,
            offset=offset,
        )

    def delete_dataset(self, dataset_id: uuid.UUID) -> None:
        dataset = self.db.get(Dataset, dataset_id)
        if dataset is None:
            raise DatasetNotFoundError(str(dataset_id))
        self.db.delete(dataset)
        self.db.commit()
        self.storage.delete_dataset_artifacts(dataset_id)
