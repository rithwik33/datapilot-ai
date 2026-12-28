"""Integration tests for /api/v1/datasets endpoints using isolated PostgreSQL test DB."""

import hashlib
import io
import os
import uuid
from pathlib import Path

import openpyxl
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.api.v1.datasets import get_dataset_service
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.main import create_app
from app.models.dataset import Dataset
from app.services.dataset_service import DatasetService
from app.services.storage import StorageService


def _resolve_test_db_url() -> str | None:
    url = os.getenv("TEST_DATABASE_URL") or get_settings().TEST_DATABASE_URL
    if not url or "CHANGE_ME" in url:
        return None
    return url


TEST_DB_URL = _resolve_test_db_url()

pytestmark = pytest.mark.skipif(
    not TEST_DB_URL,
    reason="TEST_DATABASE_URL not configured; skipping PostgreSQL dataset API tests.",
)


@pytest.fixture
def isolated_client(tmp_path: Path):
    assert TEST_DB_URL is not None
    engine = create_engine(TEST_DB_URL, pool_pre_ping=True)
    TestingSessionLocal = sessionmaker(
        bind=engine, autocommit=False, autoflush=False, class_=Session
    )
    storage_root = tmp_path / "data"
    settings = Settings(
        _env_file=None,
        APP_ENV="test",
        DATABASE_URL=TEST_DB_URL,
        STORAGE_ROOT=str(storage_root),
        MAX_UPLOAD_SIZE_MB=1,
    )
    app = create_app(settings=settings)

    def _override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    def _override_service():
        db = TestingSessionLocal()
        try:
            yield DatasetService(db=db, storage=StorageService(storage_root), settings=settings)
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_dataset_service] = _override_service

    created_ids: list[str] = []
    with TestClient(app) as client:
        yield client, storage_root, created_ids, TestingSessionLocal

    # Clean up only datasets created during this test
    if created_ids:
        with TestingSessionLocal() as db:
            for raw_id in created_ids:
                ds = db.get(Dataset, uuid.UUID(raw_id))
                if ds is not None:
                    db.delete(ds)
            db.commit()
    engine.dispose()


def _make_xlsx_bytes() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Metrics"
    ws.append(["code", "amount"])
    ws.append(["001", 12.5])
    ws.append(["002", None])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_upload_csv_preview_duplicate_and_delete(isolated_client) -> None:
    client, storage_root, created_ids, _ = isolated_client
    content = b"id,name,score\n001,Alice,95\n002,Bob,\n003,Carol,88\n"
    expected_sha = hashlib.sha256(content).hexdigest()

    # Upload CSV
    res = client.post(
        "/api/v1/datasets",
        files={"file": ("scores.csv", content, "text/csv")},
        data={"name": "Student Scores"},
    )
    assert res.status_code == 201
    body = res.json()
    ds_id = body["id"]
    created_ids.append(ds_id)
    assert body["name"] == "Student Scores"
    assert body["file_format"] == "csv"
    assert body["row_count"] == 3
    assert body["column_count"] == 3
    assert body["sha256_checksum"] == expected_sha
    assert body["current_version"] == 1
    assert len(body["versions"]) == 1
    assert body["versions"][0]["version_type"] == "raw"

    # Original bytes preserved immutably
    raw_file = storage_root / "raw" / ds_id / "original.csv"
    assert raw_file.exists()
    assert raw_file.read_bytes() == content

    # Duplicate upload rejected with 409
    dup = client.post(
        "/api/v1/datasets",
        files={"file": ("renamed_scores.csv", content, "text/csv")},
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "DUPLICATE_DATASET"

    # Preview pagination
    prev = client.get(f"/api/v1/datasets/{ds_id}/preview?limit=2&offset=1")
    assert prev.status_code == 200
    prev_body = prev.json()
    assert prev_body["total_rows"] == 3
    assert prev_body["rows"] == [["002", "Bob", None], ["003", "Carol", "88"]]

    # Version history endpoint
    vers = client.get(f"/api/v1/datasets/{ds_id}/versions")
    assert vers.status_code == 200
    assert len(vers.json()) == 1

    # List endpoint includes dataset and global totals
    listed = client.get("/api/v1/datasets?search=Student+Scores")
    assert listed.status_code == 200
    assert listed.json()["total"] >= 1
    assert listed.json()["total_storage_bytes"] >= len(content)

    # Delete dataset and confirm storage cleanup + re-upload allowed
    deleted = client.delete(f"/api/v1/datasets/{ds_id}")
    assert deleted.status_code == 204
    assert not (storage_root / "raw" / ds_id).exists()
    assert client.get(f"/api/v1/datasets/{ds_id}").status_code == 404
    created_ids.remove(ds_id)


def test_upload_xlsx_and_same_filename_different_content(isolated_client) -> None:
    client, _storage_root, created_ids, _ = isolated_client

    xlsx_mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    r1 = client.post(
        "/api/v1/datasets",
        files={"file": ("data.xlsx", _make_xlsx_bytes(), xlsx_mime)},
    )
    assert r1.status_code == 201
    d1 = r1.json()
    created_ids.append(d1["id"])
    assert d1["file_format"] == "xlsx"
    assert d1["worksheet_name"] == "Metrics"
    assert d1["row_count"] == 2

    # Identical filename with different CSV content succeeds
    c1 = b"x\n1\n"
    c2 = b"x\n2\n"
    a = client.post("/api/v1/datasets", files={"file": ("same.csv", c1, "text/csv")})
    b = client.post("/api/v1/datasets", files={"file": ("same.csv", c2, "text/csv")})
    assert a.status_code == 201
    assert b.status_code == 201
    created_ids.extend([a.json()["id"], b.json()["id"]])


def test_upload_validation_error_status_codes(isolated_client) -> None:
    client, _, _, _ = isolated_client

    # Empty file -> 422
    empty = client.post("/api/v1/datasets", files={"file": ("empty.csv", b"", "text/csv")})
    assert empty.status_code == 422

    # Unsupported extension -> 415
    bad_ext = client.post("/api/v1/datasets", files={"file": ("note.txt", b"hello", "text/plain")})
    assert bad_ext.status_code == 415

    # Oversized file (> 1 MB in test settings) -> 413
    big = client.post(
        "/api/v1/datasets",
        files={"file": ("big.csv", b"a\n" + b"1\n" * (600 * 1024), "text/csv")},
    )
    assert big.status_code == 413

    # Not found -> 404
    missing = client.get(f"/api/v1/datasets/{uuid.uuid4()}")
    assert missing.status_code == 404

    # Invalid pagination limit -> 422
    bad_page = client.get(f"/api/v1/datasets/{uuid.uuid4()}/preview?limit=999")
    assert bad_page.status_code == 422


def test_delete_reupload_isolation_and_pagination_beyond_end(isolated_client) -> None:
    client, storage_root, created_ids, _ = isolated_client
    content_a = b"id,val\n001,10\n002,20\n"
    content_b = b"id,val\n003,30\n"

    ra = client.post("/api/v1/datasets", files={"file": ("a.csv", content_a, "text/csv")})
    rb = client.post("/api/v1/datasets", files={"file": ("b.csv", content_b, "text/csv")})
    assert ra.status_code == 201 and rb.status_code == 201
    id_a, id_b = ra.json()["id"], rb.json()["id"]
    created_ids.extend([id_a, id_b])

    # Storage isolation: distinct directories and untouched bytes
    assert (storage_root / "raw" / id_a / "original.csv").read_bytes() == content_a
    assert (storage_root / "raw" / id_b / "original.csv").read_bytes() == content_b

    # Pagination beyond end returns empty rows cleanly
    beyond = client.get(f"/api/v1/datasets/{id_a}/preview?limit=10&offset=50")
    assert beyond.status_code == 200
    assert beyond.json()["rows"] == []
    assert beyond.json()["total_rows"] == 2

    # Delete A and verify B is unaffected, then re-upload identical A bytes
    assert client.delete(f"/api/v1/datasets/{id_a}").status_code == 204
    created_ids.remove(id_a)
    assert not (storage_root / "raw" / id_a).exists()
    assert (storage_root / "raw" / id_b / "original.csv").exists()

    ra2 = client.post("/api/v1/datasets", files={"file": ("a_again.csv", content_a, "text/csv")})
    assert ra2.status_code == 201
    created_ids.append(ra2.json()["id"])


def test_db_failure_rollback_cleans_up_promoted_file(isolated_client, monkeypatch) -> None:
    client, storage_root, _, _ = isolated_client
    content = b"k,v\n1,2\n"

    def _boom(_self):
        raise RuntimeError("simulated database commit failure")

    monkeypatch.setattr(Session, "commit", _boom)
    with TestClient(client.app, raise_server_exceptions=False) as safe_client:
        res = safe_client.post(
            "/api/v1/datasets", files={"file": ("rollback.csv", content, "text/csv")}
        )
    assert res.status_code == 500
    assert res.json()["error"]["code"] == "INTERNAL_SERVER_ERROR"
    # Confirm no orphaned files remain in raw/ or temp/
    assert list((storage_root / "raw").glob("*")) == []
    assert list((storage_root / "temp").glob("*")) == []


def test_concurrent_duplicate_integrity_error_returns_409(isolated_client, monkeypatch) -> None:
    from sqlalchemy.exc import IntegrityError

    client, storage_root, created_ids, _ = isolated_client
    content = b"col\nalpha\n"
    first = client.post("/api/v1/datasets", files={"file": ("orig.csv", content, "text/csv")})
    assert first.status_code == 201
    created_ids.append(first.json()["id"])

    orig_execute = Session.execute
    seen_dup_check = False

    def _simulate_race(self, stmt, *args, **kwargs):
        nonlocal seen_dup_check
        # First SHA-256 lookup returns None to simulate a race passing pre-check
        if not seen_dup_check and "sha256_checksum" in str(stmt):
            seen_dup_check = True
            class _Empty:
                def scalar_one_or_none(self):
                    return None
            return _Empty()
        return orig_execute(self, stmt, *args, **kwargs)

    orig_commit = Session.commit

    def _fail_unique_commit(self):
        raise IntegrityError("INSERT", {}, Exception("duplicate key value violates unique"))

    monkeypatch.setattr(Session, "execute", _simulate_race)
    monkeypatch.setattr(Session, "commit", _fail_unique_commit)

    raced = client.post("/api/v1/datasets", files={"file": ("race.csv", content, "text/csv")})
    assert raced.status_code == 409
    assert raced.json()["error"]["code"] == "DUPLICATE_DATASET"
    # Only the original dataset directory should exist
    assert len(list((storage_root / "raw").glob("*"))) == 1
    assert list((storage_root / "temp").glob("*")) == []
    monkeypatch.setattr(Session, "commit", orig_commit)
