"""REST API endpoints for dataset upload, listing, detail, preview, versions, and deletion."""

import uuid

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.schemas.dataset import (
    DatasetDetailResponse,
    DatasetListResponse,
    DatasetPreviewResponse,
    DatasetVersionResponse,
)
from app.services.dataset_service import DatasetService
from app.services.storage import StorageService

router = APIRouter(prefix="/datasets")


def get_dataset_service(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> DatasetService:
    storage = StorageService(settings.STORAGE_ROOT)
    return DatasetService(db=db, storage=storage, settings=settings)


@router.post(
    "",
    response_model=DatasetDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_dataset(
    file: UploadFile = File(...),
    name: str | None = Form(default=None),
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetDetailResponse:
    """Upload and validate a CSV or XLSX dataset, storing an immutable raw version."""
    return await service.upload_dataset(upload_file=file, display_name=name)


@router.get("", response_model=DatasetListResponse)
def list_datasets(
    search: str | None = Query(default=None, max_length=255),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetListResponse:
    """Return paginated dataset metadata plus global dataset count and storage totals."""
    return service.list_datasets(search=search, limit=limit, offset=offset)


@router.get("/{dataset_id}", response_model=DatasetDetailResponse)
def get_dataset(
    dataset_id: uuid.UUID,
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetDetailResponse:
    """Return dataset details, inferred column metadata, and version history."""
    return service.get_dataset(dataset_id)


@router.get("/{dataset_id}/preview", response_model=DatasetPreviewResponse)
def preview_dataset(
    dataset_id: uuid.UUID,
    version_number: int | None = Query(default=None, ge=1),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetPreviewResponse:
    """Return paginated rows from a dataset version with missing-value safe serialization."""
    return service.preview_dataset(
        dataset_id=dataset_id,
        version_number=version_number,
        limit=limit,
        offset=offset,
    )


@router.get("/{dataset_id}/versions", response_model=list[DatasetVersionResponse])
def list_dataset_versions(
    dataset_id: uuid.UUID,
    service: DatasetService = Depends(get_dataset_service),
) -> list[DatasetVersionResponse]:
    """Return immutable version history for a dataset."""
    return service.list_versions(dataset_id)


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset(
    dataset_id: uuid.UUID,
    service: DatasetService = Depends(get_dataset_service),
) -> None:
    """Delete a dataset record and clean up managed artifact directories."""
    service.delete_dataset(dataset_id)
