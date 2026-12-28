"""Typed domain exceptions mapped to consistent JSON API responses."""

from typing import Any


class AppError(Exception):
    """Base application error carrying HTTP status code and safe error details."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}


class DatasetNotFoundError(AppError):
    def __init__(self, dataset_id: str) -> None:
        super().__init__(
            code="DATASET_NOT_FOUND",
            message="Dataset not found.",
            status_code=404,
            details={"dataset_id": dataset_id},
        )


class DuplicateDatasetError(AppError):
    def __init__(self, existing_dataset: dict[str, Any]) -> None:
        super().__init__(
            code="DUPLICATE_DATASET",
            message="A dataset with identical file content already exists.",
            status_code=409,
            details={"existing_dataset": existing_dataset},
        )


class DatasetTooLargeError(AppError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            code="DATASET_TOO_LARGE",
            message=message,
            status_code=413,
            details=details,
        )


class UnsupportedFormatError(AppError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            code="UNSUPPORTED_FORMAT",
            message=message,
            status_code=415,
            details=details,
        )


class DatasetValidationError(AppError):
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            code="DATASET_VALIDATION_ERROR",
            message=message,
            status_code=422,
            details=details,
        )
