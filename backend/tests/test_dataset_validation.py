"""Unit tests for dataset validation, filename sanitization, XLSX safety, and storage guards."""

import io
import zipfile
from pathlib import Path

import openpyxl
import pytest

from app.core.config import Settings
from app.core.exceptions import DatasetValidationError, UnsupportedFormatError
from app.services.storage import StorageService
from app.services.validation import (
    read_preview_rows,
    sanitize_filename,
    serialize_cell_value,
    validate_and_parse_dataset,
)


def _settings(tmp_path: Path, **overrides) -> Settings:
    return Settings(
        _env_file=None,
        STORAGE_ROOT=str(tmp_path / "storage"),
        **overrides,
    )


def test_sanitize_filename_strips_paths_and_accepts_csv_xlsx() -> None:
    name, orig, ext = sanitize_filename(r"..\..\evil\sales_data.CSV")
    assert name == "sales_data"
    assert orig == "sales_data.CSV"
    assert ext == "csv"

    name2, orig2, ext2 = sanitize_filename("report/q1_metrics.xlsx")
    assert name2 == "q1_metrics"
    assert orig2 == "q1_metrics.xlsx"
    assert ext2 == "xlsx"


def test_sanitize_filename_rejects_unsupported_extension() -> None:
    with pytest.raises(UnsupportedFormatError):
        sanitize_filename("malware.exe")


def test_csv_utf8_bom_and_leading_zero_preservation(tmp_path: Path) -> None:
    csv_file = tmp_path / "bom.csv"
    csv_file.write_bytes(b"\xef\xbb\xbfid,score\n00123,98.5\n00456,\n")
    meta = validate_and_parse_dataset(csv_file, "csv", _settings(tmp_path))
    assert meta.row_count == 2
    assert meta.column_count == 2
    assert meta.columns[0] == {"name": "id", "dtype": "string"}
    rows = read_preview_rows(csv_file, "csv", 0, 10, ["id", "score"])
    assert rows == [["00123", "98.5"], ["00456", None]]


def test_csv_rejects_duplicate_and_missing_headers(tmp_path: Path) -> None:
    dup = tmp_path / "dup.csv"
    dup.write_text("a,a\n1,2\n", encoding="utf-8")
    with pytest.raises(DatasetValidationError, match="Duplicate column header"):
        validate_and_parse_dataset(dup, "csv", _settings(tmp_path))

    missing = tmp_path / "missing.csv"
    missing.write_text("a,,c\n1,2,3\n", encoding="utf-8")
    with pytest.raises(DatasetValidationError, match="missing a header name"):
        validate_and_parse_dataset(missing, "csv", _settings(tmp_path))


def test_csv_rejects_malformed_row_and_row_column_limits(tmp_path: Path) -> None:
    malformed = tmp_path / "bad.csv"
    malformed.write_text("a,b\n1,2,3\n", encoding="utf-8")
    with pytest.raises(DatasetValidationError, match="Malformed CSV row"):
        validate_and_parse_dataset(malformed, "csv", _settings(tmp_path))

    many_rows = tmp_path / "rows.csv"
    many_rows.write_text("a\n1\n2\n3\n", encoding="utf-8")
    with pytest.raises(DatasetValidationError, match="maximum row limit"):
        validate_and_parse_dataset(many_rows, "csv", _settings(tmp_path, MAX_DATASET_ROWS=2))

    many_cols = tmp_path / "cols.csv"
    many_cols.write_text("a,b,c\n1,2,3\n", encoding="utf-8")
    with pytest.raises(DatasetValidationError, match="maximum column limit"):
        validate_and_parse_dataset(many_cols, "csv", _settings(tmp_path, MAX_DATASET_COLUMNS=2))


def test_csv_rejects_binary_disguised_as_csv(tmp_path: Path) -> None:
    fake_csv = tmp_path / "fake.csv"
    fake_csv.write_bytes(b"PK\x03\x04not a csv")
    with pytest.raises(UnsupportedFormatError):
        validate_and_parse_dataset(fake_csv, "csv", _settings(tmp_path))


def test_xlsx_valid_and_multi_sheet_uses_first(tmp_path: Path) -> None:
    xlsx = tmp_path / "sample.xlsx"
    wb = openpyxl.Workbook()
    ws1 = wb.active
    ws1.title = "Primary"
    ws1.append(["id", "val"])
    ws1.append(["001", 10.5])
    ws1.append(["002", None])
    ws2 = wb.create_sheet("Secondary")
    ws2.append(["other"])
    wb.save(xlsx)

    meta = validate_and_parse_dataset(xlsx, "xlsx", _settings(tmp_path))
    assert meta.file_format == "xlsx"
    assert meta.worksheet_name == "Primary"
    assert meta.row_count == 2
    assert meta.column_count == 2
    rows = read_preview_rows(xlsx, "xlsx", 0, 10, ["id", "val"])
    assert rows == [["001", 10.5], ["002", None]]


def test_xlsx_rejects_corrupted_and_archive_limit(tmp_path: Path) -> None:
    bad = tmp_path / "corrupt.xlsx"
    bad.write_bytes(b"PK\x03\x04corruptedbytes")
    with pytest.raises(DatasetValidationError):
        validate_and_parse_dataset(bad, "xlsx", _settings(tmp_path))

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("xl/workbook.xml", "<workbook/>")
        zf.writestr("[Content_Types].xml", "<Types/>")
        zf.writestr("xl/big.txt", "A" * 10000)
    bomb = tmp_path / "bomb.xlsx"
    bomb.write_bytes(buf.getvalue())
    with pytest.raises(DatasetValidationError, match="uncompressed size|compression ratio"):
        validate_and_parse_dataset(
            bomb,
            "xlsx",
            _settings(tmp_path, MAX_XLSX_UNCOMPRESSED_BYTES=1000, MAX_XLSX_COMPRESSION_RATIO=5.0),
        )


def test_storage_prevents_path_traversal(tmp_path: Path) -> None:
    storage = StorageService(tmp_path / "storage")
    with pytest.raises(DatasetValidationError):
        storage.resolve_relative_path("../../etc/passwd")


def test_serialize_cell_value_handles_nan_and_inf() -> None:
    assert serialize_cell_value(float("nan")) is None
    assert serialize_cell_value(float("inf")) is None
    assert serialize_cell_value(None) is None
    assert serialize_cell_value(42) == 42
