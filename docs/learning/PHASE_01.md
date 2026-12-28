# Phase 01 — Core Application Foundation

> **Status:** Complete & Verified (Phase 1 / 1D). Backend FastAPI (`127.0.0.1:8001`) + PostgreSQL 18 (`datapilot_ai` / `datapilot_ai_test`) + Alembic (`0001_initial_baseline`) + Health APIs and Frontend React + TypeScript + Vite + Tailwind CSS (`127.0.0.1:5174`).

---

## 1. Concepts Learned

### 1.1 Virtual Environments (`backend/.venv`)
A **virtual environment** is an isolated Python folder that keeps a project's dependencies separate from your global Python installation and other projects. We created `backend/.venv` so `fastapi`, `sqlalchemy`, and `alembic` versions are pinned and reproducible without polluting system Python.

### 1.2 FastAPI
**FastAPI** is a modern, high-performance Python web framework built on Starlette and Pydantic. It uses Python type hints to validate incoming requests, serialize JSON responses, and automatically generate interactive OpenAPI/Swagger documentation at `/docs`.

### 1.3 REST APIs & HTTP Status Codes
REST APIs use standard HTTP methods (`GET`, `POST`, `DELETE`) and status codes:
- `200 OK`: Request succeeded (e.g., `/api/v1/health` or `/api/v1/health/live`).
- `503 Service Unavailable`: Server is running, but a critical dependency (PostgreSQL) is not ready (`/api/v1/health/ready`).

### 1.4 Pydantic & Pydantic Settings
**Pydantic** validates data shapes at runtime using Python type annotations. **Pydantic Settings** (`BaseSettings`) loads configuration from environment variables and `.env` files, ensuring missing or invalid config fails fast instead of silently breaking later.

### 1.5 PostgreSQL, SQLAlchemy & ORM
- **PostgreSQL** is an open-source relational database storing structured metadata (`datasets`, `workflows`, `audit_events` in upcoming phases).
- **SQLAlchemy 2.0** is Python's SQL toolkit and **ORM (Object-Relational Mapper)**, letting us define tables as Python classes inheriting from `Base(DeclarativeBase)` and manage connections via `Engine` and `SessionLocal`.

### 1.6 Alembic
**Alembic** is a database migration tool for SQLAlchemy. Instead of manually running `ALTER TABLE` in production, Alembic tracks versioned Python migration scripts (`migrations/versions/20261227_0001_initial_baseline.py`) so schema changes are repeatable and reversible.

### 1.7 React, TypeScript, Vite & Tailwind CSS
- **React:** Component-based UI library for building interactive interfaces.
- **TypeScript:** Adds static type checking to JavaScript (`HealthResponse`, `SystemHealthSnapshot`) so API mismatches are caught at compile time.
- **Vite:** Fast frontend build tool and dev server with instant Hot Module Replacement (HMR).
- **Tailwind CSS:** Utility-first CSS framework for clean, consistent spacing, dark mode (`dark:` classes), and responsive layouts.

### 1.8 CORS (Cross-Origin Resource Sharing)
Browsers block a frontend at `http://127.0.0.1:5174` or `http://localhost:5174` from calling a backend at `http://127.0.0.1:8001` unless the backend explicitly allows those origins via `CORSMiddleware` (`CORS_ORIGINS`).

### 1.9 Health Checks (Liveness vs. Readiness)
- **Liveness (`/api/v1/health/live`):** Answers *"Is the Python process alive?"* Must NOT depend on the database.
- **Readiness (`/api/v1/health/ready`):** Answers *"Can this server handle traffic?"* Checks PostgreSQL with `SELECT 1` and returns `503` if the database is down.
- **General Health (`/api/v1/health`):** Returns app metadata plus `healthy` or `degraded` status.

### 1.10 Automated Testing (`pytest` & `vitest`)
Backend tests use `TestClient` + `monkeypatch` to test connected and disconnected database states without needing a live DB. Frontend tests use `Vitest` + `React Testing Library` + mocked `fetch` to verify loading, healthy, degraded (`503`), disconnected, and refresh flows.

---

## 2. Important Commands (Windows PowerShell)

```powershell
# Backend tests, lint, and dependency check
cd backend
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check app tests migrations

# Alembic migration check / upgrade
.\.venv\Scripts\alembic.exe history
.\.venv\Scripts\alembic.exe upgrade head

# Start backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8001

# Frontend tests, typecheck, lint, build, dev
cd ..\frontend
npm test
npm run typecheck
npm run lint
npm run build
npm run dev
```

---

## 3. Interview Questions & Answers

### Beginner (5)
1. **Why do we use a Python virtual environment (`.venv`)?**
   *Answer:* To isolate project dependencies and versions from global Python and other projects so builds are reproducible.
2. **What is the difference between `GET /api/v1/health/live` and `GET /api/v1/health/ready`?**
   *Answer:* Liveness only checks if the app process is running; readiness checks if external dependencies like PostgreSQL are reachable (returning `503` if not).
3. **Why use `pydantic-settings` instead of `os.getenv()` everywhere?**
   *Answer:* `pydantic-settings` centralizes config, parses types (`bool`, `list[str]`, `int`), loads `.env` files automatically, and validates values at startup.
4. **What does CORS do, and why did we configure `http://localhost:5174` and `http://127.0.0.1:5174`?**
   *Answer:* Browsers enforce the Same-Origin Policy; `CORSMiddleware` tells the browser that our React dev server origin is authorized to read responses from FastAPI.
5. **Why is `.env` in `.gitignore` while `.env.example` is committed?**
   *Answer:* `.env` holds real local passwords/keys and must never be pushed to Git; `.env.example` documents required variable names with safe placeholders.

### Intermediate (5)
6. **Why does `get_db()` use `try ... finally: db.close()`?**
   *Answer:* To guarantee the SQLAlchemy session is always returned to the connection pool even if an endpoint raises an exception, preventing connection leaks.
7. **Why does `check_database_connection()` catch `SQLAlchemyError` and return `"unavailable"` instead of returning `str(exc)`?**
   *Answer:* Raw exception messages can contain database hostnames, usernames, or internal stack traces—returning a generic status prevents information leakage.
8. **How does Alembic know where our database is without hardcoding credentials in `alembic.ini`?**
   *Answer:* `migrations/env.py` imports `get_settings().DATABASE_URL` at runtime from Pydantic Settings.
9. **Why does `useSystemHealth` use `AbortController`?**
   *Answer:* To cancel in-flight `fetch` requests if the user clicks Refresh again or navigates away before the previous request finishes, preventing race conditions and memory leaks.
10. **What is `pool_pre_ping=True` in SQLAlchemy's `create_engine`?**
    *Answer:* It tests pooled connections before using them so stale or dropped PostgreSQL connections are transparently recycled instead of failing requests.

### Advanced (3)
11. **Why should liveness probes never check the database?**
    *Answer:* If PostgreSQL restarts briefly, failing liveness would cause an orchestrator (like Kubernetes/Docker) to kill and restart healthy backend containers, creating a cascading outage.
12. **How do you test database-failure behavior deterministically without stopping PostgreSQL?**
    *Answer:* Inject a mocked engine or `monkeypatch` `check_database_connection` to simulate `OperationalError` and assert HTTP `503` and sanitized JSON output.
13. **What are the trade-offs of synchronous SQLAlchemy vs. async SQLAlchemy in FastAPI?**
    *Answer:* Sync SQLAlchemy (`psycopg` + `Session`) is simpler to reason about, works seamlessly with Alembic and pandas/ML code, and runs safely in FastAPI's threadpool for normal endpoints; async is mainly beneficial for high-concurrency I/O-bound workloads.

---

## 4. Practice Exercises (Attempt Yourself)

1. **Add a Config Field:** Trace how you would add `API_TIMEOUT_SECONDS: int = 5` to `Settings` in `backend/app/core/config.py` and expose it safely in `GET /` without exposing `DATABASE_URL`.
2. **Test Readiness:** Write a new test in `backend/tests/test_health.py` verifying that `GET /api/v1/health/ready` returns `Content-Type: application/json` in both `200` and `503` cases.
3. **Frontend Accessibility:** Inspect `Sidebar.tsx` and explain how `aria-disabled="true"` and `aria-label` help screen-reader users navigate disabled upcoming modules.

**Debugging Challenge:**
- Suppose `npm run dev` loads the Dashboard, but the browser console shows: `Access to fetch at 'http://127.0.0.1:8000/api/v1/health' from origin 'http://localhost:5174' has been blocked by CORS policy`.
- *Task:* Identify which file and environment variable need updating, and explain why `127.0.0.1:5174` vs. `localhost:5175` matters to browsers.
