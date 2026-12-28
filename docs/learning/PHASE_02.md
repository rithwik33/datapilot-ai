# Phase 02 — Dataset Upload and Management

> **Status:** Complete & Verified (Phase 2). Implements CSV/XLSX upload, strict validation, immutable raw storage, SHA-256 duplicate detection, PostgreSQL `Dataset` & `DatasetVersion` models, Alembic migration `0002_datasets_and_versions`, Dataset Manager UI, and paginated preview UI.

---

## 1. Concepts Learned

### 1.1 Pandas & NumPy
- **Pandas** provides `DataFrame` and `Series` structures for tabular data inspection and basic dtype inference (`integer`, `float`, `boolean`, `datetime`, `string`).
- **NumPy** backs Pandas arrays and introduces types (`np.integer`, `np.floating`, `np.bool_`, `np.nan`, `np.inf`) that standard Python `json.dumps()` cannot serialize directly—so we convert them via `serialize_cell_value()`.

### 1.2 CSV & Excel (`.xlsx`) Parsing
- CSV files are read with `utf-8-sig` (handling both standard UTF-8 and UTF-8 with BOM cleanly) using Python's `csv.reader`.
- Leading-zero identifiers (like `"00123"`) are kept as `string` during type inference and preview so IDs are not corrupted to `123`.
- Excel `.xlsx` files are ZIP archives containing XML. We validate archive entry count, uncompressed size, compression ratio (anti-ZIP-bomb), zip-slip paths, encrypted OLE headers, and XML safety via `defusedxml` before opening with `openpyxl(..., read_only=True, data_only=True)`.

### 1.3 Multipart Uploads & FastAPI `UploadFile`
File uploads use `multipart/form-data` (`python-multipart`). FastAPI's `UploadFile` lets us **stream** file chunks (`1 MiB` at a time) to a temporary file while counting bytes and computing the SHA-256 hash—preventing oversized uploads from exhausting RAM.

### 1.4 SHA-256 Duplicate Detection & Concurrency
A **SHA-256 checksum** is a 64-character cryptographic fingerprint of file contents.
- Identical file bytes produce the exact same checksum even if renamed (`409 Conflict` returned).
- Different files with the same filename have different checksums and are both allowed.
- A database `UNIQUE` index on `datasets.sha256_checksum` guarantees concurrent identical uploads cannot both succeed (`IntegrityError` rolls back the DB transaction and cleans up temp/promoted files).

### 1.5 SQLAlchemy Relationships & Dataset Versioning
- **`Dataset` (1) → `DatasetVersion` (many):** Linked by `dataset_id` foreign key with `ON DELETE CASCADE` and `UniqueConstraint("dataset_id", "version_number")`.
- Version `1` (`version_type="raw"`) always points to the immutable original upload stored at `raw/{dataset_id}/original.{ext}`. Large files stay on disk (`data/`); only metadata and relative paths live in PostgreSQL.

### 1.6 Pagination & Global Totals
- `GET /api/v1/datasets?limit=20&offset=0&search=...` returns bounded pages plus global `total_storage_bytes` computed across **all** datasets via `SUM(file_size_bytes)`.
- `GET /api/v1/datasets/{id}/preview?limit=50&offset=0` streams only the requested row slice.

### 1.7 React File Uploads (`XMLHttpRequest` for Real Progress)
Standard `fetch()` does not expose upload byte-progress events, so `apiClient.ts` uses `XMLHttpRequest` (`xhr.upload.addEventListener('progress', ...)`) to display real upload progress without fake timers. Uploaded cell values are always rendered as plain React text nodes (never `dangerouslySetInnerHTML`).

---

## 2. Sample Synthetic Datasets (`sample_data/`)

| File | Rows | Columns | Purpose |
| :--- | :--- | :--- | :--- |
| `sample_data/customer_churn.csv` | 200 | 10 | Binary classification sample with controlled missing values & leading-zero IDs |
| `sample_data/house_prices.csv` | 180 | 9 | Regression sample with missing numeric/categorical values |
| `sample_data/student_performance.xlsx` | 150 | 8 | Multi-sheet Excel sample (`Students` loaded by default; `Notes` secondary sheet) |

---

## 3. Interview Questions & Answers

### Beginner (5)
1. **Why do we stream uploaded files in chunks instead of calling `await file.read()`?**
   *Answer:* Reading an entire upload into RAM allows oversized files to crash the server; streaming enforces size limits and computes SHA-256 with constant memory.
2. **Why store raw CSV/XLSX files on disk instead of inside a PostgreSQL column?**
   *Answer:* Databases are optimized for indexed metadata, not large binary blobs; keeping files on disk and storing relative references keeps backups and queries fast.
3. **What is the difference between HTTP `413`, `415`, `422`, and `409`?**
   *Answer:* `413` = file too large, `415` = unsupported format/MIME/extension, `422` = valid container with invalid structure (e.g., duplicate headers), `409` = duplicate content conflict.
4. **Why do we preserve `original.csv` immutably as Version 1?**
   *Answer:* For reproducibility, auditing, and allowing users to retry cleaning/modeling strategies from unaltered source data.
5. **Why does Excel upload validation check ZIP compression ratio and `defusedxml`?**
   *Answer:* `.xlsx` is a ZIP archive of XML files; malicious files can exploit zip-bombs or XML entity expansion (XXE) to exhaust server memory.

### Intermediate (5)
6. **How do you prevent duplicate uploads under concurrent requests?**
   *Answer:* Perform a fast SELECT check before parsing, **and** enforce a `UNIQUE` index on `sha256_checksum` in PostgreSQL so any race condition triggers `IntegrityError`, rolls back cleanly, removes orphaned files, and returns `409`.
7. **Why store relative storage references (`raw/<id>/original.csv`) instead of absolute paths?**
   *Answer:* Absolute paths break when moving environments/containers and leak server directory layout if accidentally returned in API responses.
8. **How does `serialize_cell_value` prevent JSON encoding crashes?**
   *Answer:* Standard JSON rejects `NaN`/`Infinity` and cannot serialize `np.int64` or `pd.Timestamp`; converting them to `None`, `int`, `float`, or ISO strings keeps responses valid.
9. **Why use `XMLHttpRequest` instead of `fetch()` for the upload endpoint?**
   *Answer:* `XMLHttpRequest.upload` emits real `progress` events showing actual bytes transmitted; `fetch()` does not provide upload progress callbacks in browsers.
10. **Why sanitize uploaded filenames and never use them directly as disk paths?**
    *Answer:* Attackers can send `../../etc/passwd` (path traversal). We strip directory parts for display and save under server-generated UUID paths constrained to `STORAGE_ROOT`.

### Advanced (3)
11. **How do you maintain consistency between PostgreSQL and filesystem storage during partial failures?**
    *Answer:* Stream to `temp/`, validate before promoting, promote to `raw/<id>/original.<ext>`, commit the DB transaction, and in `except` rollback the DB and delete the temp or promoted artifact directory.
12. **Why is checking `file.filename` extension insufficient to validate uploaded file type?**
    *Answer:* Anyone can rename an `.xlsx` or executable to `.csv`. We also inspect magic bytes (ZIP/OLE signatures) and parse the structure strictly.
13. **Why should `total_storage_bytes` on `GET /api/v1/datasets` be computed with SQL `SUM()` instead of summing the current page in React?**
    *Answer:* Summing only the current page (e.g., 20 items) reports inaccurate totals when more than one page exists; SQL aggregation always reflects the full dataset catalog.

---

## 4. Practice Exercises (Attempt Yourself)

1. **Duplicate Re-Upload Flow:** Trace which lines in `dataset_service.py` execute when you delete a dataset and immediately upload the exact same file again.
2. **Header Validation:** Write a unit test in `test_dataset_validation.py` verifying that a CSV with whitespace-only header `"a,   ,c"` is rejected with `422` (`missing a header name`).
3. **Preview Page Size:** Trace how changing `Rows per page` from `25` to `50` in `DatasetPreviewPage.tsx` resets `offset` to `0` and triggers a new API request.

**Debugging Challenge:**
- A user uploads a CSV exported from Excel on Windows with a `customer_id` column containing `"00104"`. If `_infer_basic_dtype` didn't check `r"^0\d+$"`, what type would it infer and why would that break identifier display?
