"""Dataset file validation and deterministic metadata extraction for CSV and XLSX."""

import csv
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import defusedxml.ElementTree as DefusedET
import numpy as np
import openpyxl
import pandas as pd

from app.core.config import Settings
from app.core.exceptions import DatasetValidationError, UnsupportedFormatError

ALLOWED_EXTENSIONS = {"csv", "xlsx"}
OLE_ENCRYPTED_SIGNATURE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
ZIP_SIGNATURES = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")


@dataclass(frozen=True)
class ParsedDatasetMetadata:
    """Validated structural metadata extracted from a CSV or XLSX dataset."""

    file_format: str
    row_count: int
    column_count: int
    worksheet_name: str | None
    columns: list[dict[str, str]]


def sanitize_filename(raw_filename: str | None) -> tuple[str, str, str]:
    """Return (safe_display_name, safe_original_filename, lower_extension)."""
    if not raw_filename:
        raise UnsupportedFormatError("Filename is required.")
    # Strip any directory components from Windows or POSIX paths
    name = Path(raw_filename.replace("\\", "/")).name.strip()
    if not name or name in {".", ".."} or "\x00" in name:
        raise DatasetValidationError("Invalid filename.")
    suffix = Path(name).suffix.lower().lstrip(".")
    if suffix not in ALLOWED_EXTENSIONS:
        raise UnsupportedFormatError(
            "Unsupported file format. Only .csv and .xlsx files are allowed.",
            details={"allowed_formats": sorted(ALLOWED_EXTENSIONS)},
        )
    display_name = Path(name).stem.strip()[:255] or "dataset"
    return display_name, name[:255], suffix


def _infer_basic_dtype(series: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(series):
        return "boolean"
    if pd.api.types.is_integer_dtype(series):
        return "integer"
    if pd.api.types.is_float_dtype(series):
        return "float"
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"
    # Detect numeric strings only if sample values look purely numeric without leading zeros
    non_null = series.dropna()
    if len(non_null) > 0:
        sample = non_null.astype(str).str.strip()
        # Preserve leading-zero identifiers as string
        has_leading_zero_id = sample.str.match(r"^0\d+$").any()
        if not has_leading_zero_id:
            coerced = pd.to_numeric(sample, errors="coerce")
            if coerced.notna().all():
                if (coerced % 1 == 0).all():
                    return "integer"
                return "float"
    return "string"


def _validate_headers(headers: list[Any], settings: Settings) -> list[str]:
    if not headers:
        raise DatasetValidationError("Dataset contains no columns or header row.")
    if len(headers) > settings.MAX_DATASET_COLUMNS:
        raise DatasetValidationError(
            f"Dataset exceeds maximum column limit of {settings.MAX_DATASET_COLUMNS}.",
            details={"column_count": len(headers), "max_columns": settings.MAX_DATASET_COLUMNS},
        )
    normalized: list[str] = []
    seen: set[str] = set()
    for idx, raw in enumerate(headers):
        col = "" if raw is None else str(raw).strip()
        if not col or col.startswith("Unnamed:"):
            raise DatasetValidationError(
                f"Column {idx + 1} is missing a header name.",
                details={"column_index": idx + 1},
            )
        if col in seen:
            raise DatasetValidationError(
                f"Duplicate column header detected: '{col}'.",
                details={"column_name": col},
            )
        seen.add(col)
        normalized.append(col)
    return normalized


def _check_cell_length(value: Any, max_len: int, row_idx: int, col_name: str) -> None:
    if value is not None and isinstance(value, str) and len(value) > max_len:
        raise DatasetValidationError(
            f"Cell value exceeds maximum allowed length of {max_len} characters.",
            details={"row": row_idx, "column": col_name},
        )


def _validate_csv(path: Path, settings: Settings) -> ParsedDatasetMetadata:
    # Reject binary/OLE/ZIP disguised as CSV
    with path.open("rb") as fh:
        prefix = fh.read(8)
    if prefix.startswith(OLE_ENCRYPTED_SIGNATURE) or prefix.startswith(ZIP_SIGNATURES):
        raise UnsupportedFormatError("File contents do not match CSV format.")

    try:
        with path.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.reader(fh)
            try:
                raw_header = next(reader)
            except StopIteration as exc:
                raise DatasetValidationError("CSV file contains no header row.") from exc

            headers = _validate_headers(raw_header, settings)
            row_count = 0
            for row in reader:
                if not row:
                    continue
                if len(row) != len(headers):
                    raise DatasetValidationError(
                        "Malformed CSV row: column count does not match header.",
                        details={"row": row_count + 2, "expected": len(headers), "got": len(row)},
                    )
                for col_name, cell in zip(headers, row, strict=True):
                    _check_cell_length(cell, settings.MAX_CELL_LENGTH, row_count + 2, col_name)
                row_count += 1
                if row_count > settings.MAX_DATASET_ROWS:
                    raise DatasetValidationError(
                        f"Dataset exceeds maximum row limit of {settings.MAX_DATASET_ROWS}.",
                        details={"max_rows": settings.MAX_DATASET_ROWS},
                    )
    except UnicodeDecodeError as exc:
        raise DatasetValidationError("CSV file must be valid UTF-8 or UTF-8 BOM encoded.") from exc
    except csv.Error as exc:
        raise DatasetValidationError(f"Malformed CSV file: {exc}") from exc

    # Infer basic types from a bounded sample while preserving leading-zero strings
    sample_df = pd.read_csv(
        path,
        encoding="utf-8-sig",
        dtype=str,
        keep_default_na=True,
        nrows=min(max(row_count, 1), 1000),
    )
    columns = [{"name": col, "dtype": _infer_basic_dtype(sample_df[col])} for col in headers]
    return ParsedDatasetMetadata(
        file_format="csv",
        row_count=row_count,
        column_count=len(headers),
        worksheet_name=None,
        columns=columns,
    )


def _validate_xlsx_archive(path: Path, settings: Settings) -> None:
    with path.open("rb") as fh:
        prefix = fh.read(8)
    if prefix.startswith(OLE_ENCRYPTED_SIGNATURE):
        raise DatasetValidationError(
            "Encrypted or password-protected Excel workbooks are not supported."
        )
    if not prefix.startswith(ZIP_SIGNATURES):
        raise UnsupportedFormatError("File contents do not match XLSX format.")

    try:
        with zipfile.ZipFile(path, "r") as zf:
            infos = zf.infolist()
            if len(infos) > settings.MAX_XLSX_ARCHIVE_ENTRIES:
                raise DatasetValidationError("XLSX archive exceeds maximum entry count limit.")
            total_uncompressed = 0
            total_compressed = 0
            for info in infos:
                # Guard against zip-slip paths inside archive
                if info.filename.startswith("/") or ".." in Path(info.filename).parts:
                    raise DatasetValidationError("Unsafe path detected inside XLSX archive.")
                total_uncompressed += info.file_size
                total_compressed += max(info.compress_size, 1)
                if total_uncompressed > settings.MAX_XLSX_UNCOMPRESSED_BYTES:
                    raise DatasetValidationError(
                        "XLSX archive exceeds maximum uncompressed size limit."
                    )
            if total_uncompressed / max(total_compressed, 1) > settings.MAX_XLSX_COMPRESSION_RATIO:
                raise DatasetValidationError("XLSX archive compression ratio exceeds safe limit.")
            # Verify key XML parts are safe against XXE/entity expansion via defusedxml
            for name in ("xl/workbook.xml", "[Content_Types].xml"):
                if name not in zf.namelist():
                    raise DatasetValidationError("Corrupted XLSX workbook structure.")
                raw_xml = zf.read(name)
                try:
                    DefusedET.fromstring(raw_xml)
                except Exception as exc:
                    raise DatasetValidationError(
                        "Unsafe or corrupted XML inside XLSX file."
                    ) from exc
    except zipfile.BadZipFile as exc:
        raise DatasetValidationError("Corrupted XLSX file: invalid archive.") from exc


def _validate_xlsx(path: Path, settings: Settings) -> ParsedDatasetMetadata:
    _validate_xlsx_archive(path, settings)

    try:
        wb = openpyxl.load_workbook(filename=path, read_only=True, data_only=True)
    except Exception as exc:
        raise DatasetValidationError("Unable to read XLSX workbook.") from exc

    try:
        if not wb.sheetnames:
            raise DatasetValidationError("XLSX workbook contains no worksheets.")
        worksheet_name = wb.sheetnames[0]
        ws = wb[worksheet_name]

        row_iter = ws.iter_rows(values_only=True)
        try:
            raw_header = list(next(row_iter))
        except StopIteration as exc:
            raise DatasetValidationError("Selected worksheet is empty.") from exc

        headers = _validate_headers(raw_header, settings)
        row_count = 0
        sample_rows: list[list[Any]] = []
        for row in row_iter:
            if row is None or all(v is None for v in row):
                continue
            row_values = list(row[: len(headers)])
            if len(row_values) < len(headers):
                row_values.extend([None] * (len(headers) - len(row_values)))
            for col_name, cell in zip(headers, row_values, strict=True):
                _check_cell_length(cell, settings.MAX_CELL_LENGTH, row_count + 2, col_name)
            row_count += 1
            if row_count > settings.MAX_DATASET_ROWS:
                raise DatasetValidationError(
                    f"Dataset exceeds maximum row limit of {settings.MAX_DATASET_ROWS}.",
                    details={"max_rows": settings.MAX_DATASET_ROWS},
                )
            if len(sample_rows) < 1000:
                sample_rows.append(row_values)
    finally:
        wb.close()

    sample_df = (
        pd.DataFrame(sample_rows, columns=headers)
        if sample_rows
        else pd.DataFrame(columns=headers)
    )
    columns = [{"name": col, "dtype": _infer_basic_dtype(sample_df[col])} for col in headers]
    return ParsedDatasetMetadata(
        file_format="xlsx",
        row_count=row_count,
        column_count=len(headers),
        worksheet_name=worksheet_name,
        columns=columns,
    )


def validate_and_parse_dataset(
    path: Path, file_format: str, settings: Settings
) -> ParsedDatasetMetadata:
    """Validate uploaded file contents and extract deterministic metadata."""
    if file_format == "csv":
        return _validate_csv(path, settings)
    if file_format == "xlsx":
        return _validate_xlsx(path, settings)
    raise UnsupportedFormatError("Unsupported file format.")


def serialize_cell_value(value: Any) -> Any:
    """Convert NumPy/Pandas/datetime/NaN/Inf values into safe JSON-compatible primitives."""
    if value is None:
        return None
    if isinstance(value, (float, np.floating)):
        if np.isnan(value) or np.isinf(value):
            return None
        return float(value)
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if pd.isna(value):
        return None
    if isinstance(value, (bytes, bytearray)):
        return value.decode("utf-8", errors="replace")
    return value


def read_preview_rows(
    path: Path, file_format: str, offset: int, limit: int, expected_columns: list[str]
) -> list[list[Any]]:
    """Read a bounded slice of rows for paginated preview safely."""
    rows: list[list[Any]] = []
    if file_format == "csv":
        with path.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.reader(fh)
            next(reader, None)  # skip header
            skipped = 0
            for raw in reader:
                if not raw:
                    continue
                if skipped < offset:
                    skipped += 1
                    continue
                rows.append([None if v == "" else v for v in raw[: len(expected_columns)]])
                if len(rows) >= limit:
                    break
        return rows

    if file_format == "xlsx":
        wb = openpyxl.load_workbook(filename=path, read_only=True, data_only=True)
        try:
            ws = wb[wb.sheetnames[0]]
            row_iter = ws.iter_rows(values_only=True)
            next(row_iter, None)  # skip header
            skipped = 0
            for raw in row_iter:
                if raw is None or all(v is None for v in raw):
                    continue
                if skipped < offset:
                    skipped += 1
                    continue
                values = list(raw[: len(expected_columns)])
                if len(values) < len(expected_columns):
                    values.extend([None] * (len(expected_columns) - len(values)))
                rows.append([serialize_cell_value(v) for v in values])
                if len(rows) >= limit:
                    break
        finally:
            wb.close()
        return rows

    raise UnsupportedFormatError("Unsupported file format.")
