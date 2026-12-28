# DataPilot AI — Multi-Agent AI Data Scientist

> **Current Status:** Phase 2 (Dataset Upload and Management) Complete & Verified — FastAPI backend (`8001`), PostgreSQL 18 (`datasets` & `dataset_versions` migrated to `0002_datasets_and_versions`), immutable raw storage, CSV/XLSX validation, Dataset Manager & Preview UI (`5174`), and Dashboard stats are implemented and verified. Phases 3–13 remain **planned**.

DataPilot AI is an open-source, multi-agent AI data science platform designed for **human-supervised, reproducible, and verifiable** tabular data analysis. Users upload CSV or Excel datasets, describe their analytical goal in plain English, and collaborate with specialized AI agents backed by deterministic Python and machine learning engines.

---

## Problem Statement

Modern data science workflows require juggling data validation, cleaning, exploratory analysis, leak-free ML pipelines, explainability, and executive reporting. Purely manual workflows are slow, while naive "chat-with-your-CSV" LLM tools often:
- **Hallucinate statistics** by asking LLMs to do math instead of running deterministic code.
- **Leak sensitive data** by sending entire raw datasets to external LLM APIs.
- **Cause data leakage** or overwrite original datasets without version control or human review.

---

## Proposed Solution

DataPilot AI separates **reasoning** from **computation**:
- **AI Agents (LangGraph)** interpret user goals, propose cleaning plans, select analyses, diagnose model quality, and write grounded business insights using **only redacted schemas and summary statistics**.
- **Deterministic Python & ML Engines** (`pandas`, `scikit-learn`, `xgboost`, `shap`) execute every calculation, transformation, and model evaluation reproducibly.
- **Human-in-the-Loop (HITL)** checkpoints require user approval before any cleaning transformation is applied, while preserving the original raw dataset immutably.

---

## Planned Features

- **Safe Dataset Management:** CSV/Excel upload, validation, immutable raw storage, and versioned Parquet snapshots.
- **Deterministic Data Profiling:** Schema inference, missingness, duplicates, skewness, and outlier detection.
- **Human-Supervised Cleaning:** Allowlisted transformations proposed by the Data Quality Agent with approve/reject/modify controls.
- **Exploratory Data Analysis (EDA):** Automated correlations, group aggregations, and interactive Plotly charts.
- **Leak-Free ML Pipelines:** Binary/multiclass classification and regression using `Pipeline` + `ColumnTransformer`, `Dummy*` baselines, Logistic/Linear Regression, Decision Trees, Random Forests, and XGBoost.
- **Explainability & Tracking:** SHAP global/local explanations and MLflow experiment tracking.
- **Grounded BI Reporting:** Executive reports (Markdown/HTML/JSON) where every numeric claim maps to a verified metric.
- **Free & Local-First AI:** Configurable Gemini free-tier (`google-genai`), optional local Ollama, and deterministic `MockLLMClient` for offline testing.

---

## Planned Architecture

```mermaid
flowchart LR
    UI["React + TypeScript + Plotly (Planned)"] -->|REST API| API["FastAPI Modular Monolith (Planned)"]
    API --> ORCH["LangGraph 8-Agent Orchestrator"]
    ORCH -->|Redacted Metadata Only| LLM["Gemini Free-Tier / Local Ollama"]
    ORCH --> DET["Deterministic Python & ML Engine"]
    API --> DB[("PostgreSQL Metadata")]
    API --> FS[("Artifact Storage: Raw, Versions, Models, Reports")]
```

---

## Technology Stack (Planned)

- **Backend:** Python 3.11, FastAPI, SQLAlchemy, Alembic, PostgreSQL, Pydantic
- **Frontend:** React, TypeScript, Vite, Tailwind CSS, Plotly
- **AI / Agents:** LangGraph, Google Gen AI SDK (`google-genai`), optional Ollama, structured outputs & tool calling
- **ML & Explainability:** Pandas, NumPy, Scikit-learn, XGBoost, SHAP, MLflow
- **Infrastructure & Testing:** Celery & Redis (Phase 11+), Docker, GitHub Actions, Pytest, Vitest

---

## Development Roadmap

| Phase | Focus | Status |
| :--- | :--- | :--- |
| 0 / 0B | Planning, Architecture & Learning Foundations | **In Progress (Docs Complete)** |
| 1 | Frontend, Backend & Database Foundation | Planned |
| 2 | Dataset Upload & Management | Planned |
| 3 | Statistical Data Profiling | Planned |
| 4 | LangGraph & AI Agent Foundation | Planned |
| 5 | Data Cleaning & Human Approval (HITL) | Planned |
| 6 | Exploratory Data Analysis | Planned |
| 7 | Machine Learning Model Training | Planned |
| 8 | Model Evaluation & Explainability | Planned |
| 9 | Complete Multi-Agent Orchestration | Planned |
| 10 | Business Insights & Report Generation | Planned |
| 11 | Background Processing & Persistence | Planned |
| 12 | AI Evaluation & Benchmarking | Planned |
| 13 | Deployment & CI/CD | Planned |

---

## Documentation

- [AGENTS.md](AGENTS.md) — Permanent engineering, security, and mentorship rules
- [Project Plan](docs/PROJECT_PLAN.md) — Full 14-phase roadmap
- [System Architecture](docs/ARCHITECTURE.md) — Modular monolith, workflows, and 12-entity ER diagram
- [Agent Design](docs/AGENT_DESIGN.md) — 8-agent specs, LangGraph state, and churn walkthrough
- [Development Rules](docs/DEVELOPMENT_RULES.md) — Security, privacy, Git, and coding standards
- [ML Methodology](docs/ML_METHODOLOGY.md) — Leak-free pipelines, splits, metrics, and SHAP
- [API Specification](docs/API_SPECIFICATION.md) — Planned REST endpoints and schemas
- [Testing Strategy](docs/TESTING_STRATEGY.md) — Unit, integration, leakage, and mock LLM tests
- [Evaluation Plan](docs/EVALUATION_PLAN.md) — Deterministic vs. Single-Agent vs. Multi-Agent benchmarks
- [Phase 0 Learning Notes](docs/learning/PHASE_00.md) — Beginner-friendly concepts and interview prep


---

## Local Development Setup (Windows PowerShell)

### Prerequisites
- Python 3.11+ syntax (verified on **Python 3.13.12**; Python 3.11 runtime not tested locally)
- Node.js 20+ & npm (verified with Node v24.4.1 / npm 11.4.2)
- PostgreSQL 16+ (PostgreSQL 18 detected locally)
- Git

### 1. PostgreSQL Configuration
Run the idempotent PowerShell setup script from the repository root (it prompts interactively for your `postgres` admin password and never prints or commits credentials):

```powershell
.\scripts\setup-database.ps1
```

This creates `datapilot_user` (with a local random password), `datapilot_ai` (development), and `datapilot_ai_test` (testing), and updates `backend\.env`.

### 2. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
# Or run .\scripts\setup-database.ps1 from the repo root to populate DATABASE_URL
```

Run migrations and start the backend on port `8001`:
```powershell
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8001
```

### 3. Frontend Setup
```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

### 4. Testing & Linting Commands
```powershell
# Backend
cd backend
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check app tests migrations

# Frontend
cd frontend
npm test
npm run typecheck
npm run lint
npm run build
```
