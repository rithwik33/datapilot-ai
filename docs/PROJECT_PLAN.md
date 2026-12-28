# DataPilot AI — Project Plan & Development Roadmap

> **Status:** Planned Roadmap (Phase 0B). Only Phase 0/0B documentation has been created; application phases (1–13) are not yet implemented.

This document defines the 14-phase roadmap (Phase 0 through Phase 13) for building **DataPilot AI**, a multi-agent AI data science platform using a modular monolith architecture, deterministic Python/ML computation, and human-in-the-loop supervision.

---

## Roadmap Overview

| Phase | Title | Branch Name | Primary Focus |
| :--- | :--- | :--- | :--- |
| 0 / 0B | Planning & Architecture | `phase-00-foundations` | Rules, architecture, agent/ML specs, learning docs |
| 1 | Frontend, Backend & Database Foundation | `phase-01-core-foundation` | FastAPI, React+Vite+Tailwind, PostgreSQL/SQLAlchemy, Alembic |
| 2 | Dataset Upload & Management | `phase-02-dataset-management` | CSV/Excel ingestion, validation, raw preservation, preview API |
| 3 | Statistical Data Profiling | `phase-03-data-profiling` | Deterministic summary stats, missingness, schema extraction |
| 4 | LangGraph & AI Agent Foundation | `phase-04-agent-foundation` | LangGraph state, `google-genai`/Ollama adapter, mocked tests |
| 5 | Data Cleaning & Human Approval | `phase-05-cleaning-hitl` | Cleaning proposals, human approval gate, `DatasetVersion` |
| 6 | Exploratory Data Analysis | `phase-06-eda-analytics` | Correlations, distributions, outliers, Plotly charts |
| 7 | Machine Learning Model Training | `phase-07-ml-training` | Splits, `Pipeline`/`ColumnTransformer`, baseline + candidate models |
| 8 | Model Evaluation & Explainability | `phase-08-eval-explainability` | Metrics, confusion matrix, SHAP explainability, MLflow tracking |
| 9 | Complete Multi-Agent Orchestration | `phase-09-multi-agent-orchestration` | Full 8-agent LangGraph graph, routing, checkpoints, cancellation |
| 10 | Business Insights & Report Generation | `phase-10-insights-reporting` | Grounded BI narrative, Markdown/HTML/JSON report export |
| 11 | Background Processing & Persistence | `phase-11-background-jobs` | Celery + Redis async workers, job polling, recovery |
| 12 | AI Evaluation & Benchmarking | `phase-12-ai-evaluation` | Deterministic vs. single-agent vs. multi-agent benchmarks |
| 13 | Deployment & CI/CD | `phase-13-deployment-cicd` | Dockerfiles, compose, GitHub Actions CI, production hardening |

---

## Phase 0 / 0B: Planning and Architecture
- **Objective:** Establish permanent engineering rules, complete system architecture, database schema, agent design, ML methodology, API specification, testing strategy, evaluation plan, and Phase 0 learning notes.
- **Concepts to Learn:** Modular monolith, separation of concerns, REST APIs, ER diagrams, LangGraph state/nodes/edges, deterministic computation vs. LLM reasoning, baseline ML models, evaluation design.
- **Implementation Tasks:** Author `AGENTS.md`, `README.md`, `docs/PROJECT_PLAN.md`, `docs/ARCHITECTURE.md`, `docs/AGENT_DESIGN.md`, `docs/DEVELOPMENT_RULES.md`, `docs/ML_METHODOLOGY.md`, `docs/API_SPECIFICATION.md`, `docs/TESTING_STRATEGY.md`, `docs/EVALUATION_PLAN.md`, `docs/learning/PHASE_00.md`.
- **Dependencies:** None.
- **Deliverables:** Complete `docs/` suite, `AGENTS.md`, updated `README.md`.
- **Acceptance Criteria:** All required docs exist, cross-links resolve, Mermaid syntax is valid, no secrets or premature code exist.
- **Testing Requirements:** `git diff --check`, link verification, consistency review.
- **Git Branch Name:** `phase-00-foundations`
- **Completion Checklist:**
  - [x] `AGENTS.md` created
  - [x] All 8 `docs/*.md` architecture/planning documents created
  - [x] `README.md` updated
  - [x] `docs/learning/PHASE_00.md` created and extended

---

## Phase 1: Frontend, Backend and Database Foundation
- **Objective:** Bootstrap the modular monolith backend (FastAPI + SQLAlchemy + Alembic + PostgreSQL), React + TypeScript + Vite + Tailwind CSS frontend, and health-check endpoints.
- **Concepts to Learn:** FastAPI app factory, Pydantic settings, SQLAlchemy 2.0 ORM, Alembic migrations, CORS, Vite proxy, environment configuration.
- **Implementation Tasks:**
  - Initialize `backend/` package structure (`api/`, `core/`, `db/`, `models/`, `services/`, `agents/`, `ml/`, `storage/`).
  - Configure PostgreSQL connection, SQLAlchemy base/session, and initial Alembic migration.
  - Implement `GET /api/v1/health` and `GET /api/v1/health/db`.
  - Initialize `frontend/` with React, TypeScript, Vite, Tailwind CSS, and health-status banner.
- **Dependencies:** Phase 0B.
- **Deliverables:** Running local FastAPI + PostgreSQL + React skeleton, `.env.example`, `docs/learning/PHASE_01.md`.
- **Acceptance Criteria:** `/api/v1/health` returns `200 OK`; Alembic upgrades cleanly; React app renders and connects to backend.
- **Testing Requirements:** Pytest health endpoint & DB session tests; Vitest smoke test for App component.
- **Git Branch Name:** `phase-01-core-foundation`
- **Completion Checklist:**
  - [x] Backend skeleton and health endpoints implemented
  - [x] Alembic initial migration (`0001_initial_baseline`) applied to PostgreSQL `datapilot_ai`
  - [x] Frontend Vite + Tailwind shell connected
  - [x] `pytest` (including live PostgreSQL test) and `vitest` suites passing
  - [x] `docs/learning/PHASE_01.md` written

---

## Phase 2: Dataset Upload and Management
- **Objective:** Allow users to upload CSV and Excel (`.xlsx`) datasets safely, preserve raw files immutably, store metadata in PostgreSQL, and preview/delete datasets.
- **Concepts to Learn:** Multipart file uploads, untrusted input validation, MIME/extension/size checks, immutable raw storage, pagination, `Dataset` & `DatasetVersion` models.
- **Implementation Tasks:**
  - Create `Dataset` and `DatasetVersion` ORM models + Alembic migration.
  - Implement local artifact storage service (`data/raw/<dataset_id>/original.<ext>`).
  - Implement `POST /api/v1/datasets`, `GET /api/v1/datasets`, `GET /api/v1/datasets/{id}`, `GET /api/v1/datasets/{id}/preview`, `DELETE /api/v1/datasets/{id}`.
  - Build React upload dropzone, dataset list, and paginated preview table.
- **Dependencies:** Phase 1.
- **Deliverables:** Dataset management module, REST endpoints, UI upload/preview page, `docs/learning/PHASE_02.md`.
- **Acceptance Criteria:** Uploaded CSV/Excel files are never modified; invalid/oversized files return `400`/`413`; preview shows paginated rows safely.
- **Testing Requirements:** Unit tests for file validation/parsing; API integration tests for upload, preview, and delete.
- **Git Branch Name:** `phase-02-dataset-management`
- **Completion Checklist:**
  - [x] `Dataset` and `DatasetVersion` models migrated (`0002_datasets_and_versions`)
  - [x] Raw file preservation verified
  - [x] Upload, preview, list, versions, and delete endpoints tested
  - [x] Frontend upload & preview UI working
  - [x] `docs/learning/PHASE_02.md` written

---

## Phase 3: Statistical Data Profiling
- **Objective:** Compute deterministic, reproducible statistical profiles of uploaded datasets (types, missingness, duplicates, distributions, cardinality, PII/redaction flags) without any LLM calls.
- **Concepts to Learn:** Descriptive statistics, skewness, IQR outlier detection, schema inference, JSON serialization of NumPy/Pandas types.
- **Implementation Tasks:**
  - Create `DataProfile` ORM model + migration.
  - Build deterministic profiling service in `backend/services/profiling.py`.
  - Implement `POST /api/v1/datasets/{id}/profile` and `GET /api/v1/datasets/{id}/profile`.
  - Build React Data Profile dashboard (column summary cards, missingness bar chart via Plotly).
- **Dependencies:** Phase 2.
- **Deliverables:** Profiling service, `DataProfile` persistence, profile UI, `docs/learning/PHASE_03.md`.
- **Acceptance Criteria:** Profiling handles numeric, categorical, datetime, and all-null columns deterministically; produces identical results on repeated runs.
- **Testing Requirements:** Unit tests on synthetic edge-case DataFrames (all nulls, constant columns, mixed types); API integration tests.
- **Git Branch Name:** `phase-03-data-profiling`
- **Completion Checklist:**
  - [ ] Deterministic profiling engine implemented
  - [ ] Edge cases (empty/null/constant columns) handled
  - [ ] Profile UI with Plotly charts implemented
  - [ ] `docs/learning/PHASE_03.md` written

---

## Phase 4: LangGraph and AI Agent Foundation
- **Objective:** Build the core LangGraph runtime, shared state schema, LLM provider abstraction (`google-genai` free-tier Gemini + optional local Ollama + deterministic Mock LLM for tests), structured output parsing, and token/retry budgets.
- **Concepts to Learn:** LangGraph `StateGraph`, `TypedDict`/Pydantic state, structured outputs, tool calling, dependency injection for LLMs, mocking LLMs in tests.
- **Implementation Tasks:**
  - Create `Workflow` and `AgentExecution` ORM models + migration.
  - Implement `LLMClient` interface with `GeminiFreeClient`, `OllamaClient`, and `MockLLMClient`.
  - Define shared `DataPilotState` and a minimal 2-node verification graph (`Planner -> Responder`).
  - Enforce token budget, retry limits, and privacy redaction (schema/summary only).
- **Dependencies:** Phase 3.
- **Deliverables:** Agent foundation module, mockable LLM layer, `docs/learning/PHASE_04.md`.
- **Acceptance Criteria:** Automated tests pass 100% offline using `MockLLMClient`; no raw dataset rows ever enter LLM prompts.
- **Testing Requirements:** Unit tests for structured output validation, retry caps, privacy redactor, and graph state transitions.
- **Git Branch Name:** `phase-04-agent-foundation`
- **Completion Checklist:**
  - [ ] LLM abstraction (Gemini free-tier / Ollama / Mock) implemented
  - [ ] `DataPilotState` and `AgentExecution` logging implemented
  - [ ] Privacy filter verified by tests
  - [ ] `docs/learning/PHASE_04.md` written

---

## Phase 5: Data Cleaning and Human Approval
- **Objective:** Enable the Data Quality Agent to propose safe cleaning steps from `DataProfile`, pause execution for human review/approval, and apply approved transformations to create a new `DatasetVersion`.
- **Concepts to Learn:** Human-in-the-loop (HITL) interrupts, immutable dataset versioning, deterministic transformation pipelines, audit logging.
- **Implementation Tasks:**
  - Create `CleaningProposal`, `ApprovalDecision`, and `AuditEvent` ORM models + migration.
  - Implement Data Quality Agent (proposes operations from an allowlisted catalog—no arbitrary code execution).
  - Implement deterministic cleaning executor creating `data/versions/<dataset_id>/v<n>.parquet`.
  - Implement `GET /api/v1/workflows/{id}/proposals` and `POST /api/v1/workflows/{id}/approve`.
  - Build React Approval Review UI allowing approve/reject/modify per proposed step.
- **Dependencies:** Phase 4.
- **Deliverables:** HITL cleaning workflow, versioned datasets, approval UI, `docs/learning/PHASE_05.md`.
- **Acceptance Criteria:** Original raw dataset remains untouched; rejected proposals are not applied; every decision is recorded in `AuditEvent`.
- **Testing Requirements:** Tests for allowlist enforcement, version creation, HITL pause/resume, and audit trail integrity.
- **Git Branch Name:** `phase-05-cleaning-hitl`
- **Completion Checklist:**
  - [ ] Allowlisted cleaning operations implemented
  - [ ] HITL approval gate working end-to-end
  - [ ] `AuditEvent` logging verified
  - [ ] `docs/learning/PHASE_05.md` written

---

## Phase 6: Exploratory Data Analysis
- **Objective:** Implement deterministic EDA computations (correlations, group aggregations, target relationships, distribution & outlier summaries) guided by the EDA Agent and visualized with Plotly.
- **Concepts to Learn:** Pearson vs. Spearman correlation, statistical hypothesis basics, visual encoding, structured chart specifications.
- **Implementation Tasks:**
  - Build deterministic EDA engine (`backend/services/eda.py`) outputting Plotly-compatible JSON specs and verified statistics.
  - Implement EDA Agent to select relevant analyses based on user objective and schema.
  - Build React EDA Explorer tab rendering interactive Plotly charts.
- **Dependencies:** Phase 5.
- **Deliverables:** EDA engine, EDA Agent, interactive Plotly dashboard, `docs/learning/PHASE_06.md`.
- **Acceptance Criteria:** Every statistic shown in the UI matches deterministic Python output; zero hallucinated numbers.
- **Testing Requirements:** Unit tests for correlation/outlier math; agent tool-selection tests with mocked LLM.
- **Git Branch Name:** `phase-06-eda-analytics`
- **Completion Checklist:**
  - [ ] Deterministic EDA computations implemented
  - [ ] EDA Agent integrated with mocked tests
  - [ ] Interactive Plotly charts rendered in UI
  - [ ] `docs/learning/PHASE_06.md` written

---

## Phase 7: Machine Learning Model Training
- **Objective:** Train baseline (`DummyClassifier`/`DummyRegressor`) and candidate models (Logistic/Linear Regression, Decision Tree, Random Forest, XGBoost) using leak-free `Pipeline` + `ColumnTransformer` workflows.
- **Concepts to Learn:** Train/val/test splits, group/time-aware splitting, data leakage prevention, `ColumnTransformer`, cross-validation, hyperparameter tuning, random seeds.
- **Implementation Tasks:**
  - Create `MLExperiment` and `TrainedModel` ORM models + migration.
  - Implement ML training service (`backend/ml/trainer.py`) supporting binary classification, multiclass classification, and regression.
  - Implement Machine Learning Agent to recommend task type, target validation, and candidate model suite.
  - Persist serialized model artifacts (`joblib`) in artifact storage.
- **Dependencies:** Phase 6.
- **Deliverables:** Leak-free ML training module, model artifact storage, ML Agent, `docs/learning/PHASE_07.md`.
- **Acceptance Criteria:** Preprocessing transformers fit strictly on training folds; test set remains untouched during model selection; baseline beats-dummy check enforced.
- **Testing Requirements:** Data leakage tests, reproducibility tests (fixed seed), classification & regression pipeline tests.
- **Git Branch Name:** `phase-07-ml-training`
- **Completion Checklist:**
  - [ ] Leak-free `Pipeline` + `ColumnTransformer` verified
  - [ ] All 7 algorithms supported and tested
  - [ ] Model artifacts persisted separately from DB
  - [ ] `docs/learning/PHASE_07.md` written

---

## Phase 8: Model Evaluation and Explainability
- **Objective:** Evaluate trained models on the held-out test set, compute SHAP global/local explanations, and track experiments in MLflow.
- **Concepts to Learn:** Accuracy, Precision, Recall, F1, ROC-AUC, confusion matrix, MAE, MSE, RMSE, $R^2$, Shapley values (SHAP), MLflow tracking.
- **Implementation Tasks:**
  - Create `EvaluationResult` ORM model + migration.
  - Implement deterministic evaluation & SHAP service (`backend/ml/evaluator.py`, `backend/ml/explainer.py`).
  - Integrate local MLflow tracking (`mlruns/`).
  - Implement Evaluation Agent to interpret metrics, detect overfitting/underfitting, and flag class-imbalance caveats.
  - Build React Model Leaderboard & SHAP Explainability view.
- **Dependencies:** Phase 7.
- **Deliverables:** Evaluation + SHAP module, MLflow integration, Evaluation Agent, `docs/learning/PHASE_08.md`.
- **Acceptance Criteria:** Metrics match scikit-learn exact outputs; SHAP plots/values render for tree and linear models; MLflow logs params, metrics, and artifacts.
- **Testing Requirements:** Metric calculation tests, SHAP output shape/value tests, Evaluation Agent mocked tests.
- **Git Branch Name:** `phase-08-eval-explainability`
- **Completion Checklist:**
  - [ ] Classification & regression metrics implemented
  - [ ] SHAP explainability working
  - [ ] MLflow experiment logging verified
  - [ ] `docs/learning/PHASE_08.md` written

---

## Phase 9: Complete Multi-Agent Orchestration
- **Objective:** Connect all 8 agents into a cohesive LangGraph workflow with Supervisor routing, conditional edges, parallel branches where safe, checkpointing, and workflow cancellation.
- **Concepts to Learn:** Supervisor pattern, conditional routing, graph checkpointing, cancellation tokens, error recovery, bounded retries.
- **Implementation Tasks:**
  - Implement Supervisor, Planning, Business Insights, and Report Agents alongside existing agents.
  - Wire complete `StateGraph` with Postgres/memory checkpointer and cancellation support.
  - Implement `POST /api/v1/workflows`, `GET /api/v1/workflows/{id}`, `POST /api/v1/workflows/{id}/cancel`.
  - Build React Workflow Timeline view showing live node transitions and agent logs.
- **Dependencies:** Phase 8.
- **Deliverables:** Complete 8-agent LangGraph orchestrator, workflow control APIs, timeline UI, `docs/learning/PHASE_09.md`.
- **Acceptance Criteria:** End-to-end churn dataset workflow runs from upload through HITL approval to evaluation; cancellation stops further nodes cleanly.
- **Testing Requirements:** Graph routing tests, checkpoint resume tests, cancellation tests, mocked end-to-end workflow test.
- **Git Branch Name:** `phase-09-multi-agent-orchestration`
- **Completion Checklist:**
  - [ ] All 8 agents wired in LangGraph
  - [ ] Checkpointing and cancellation verified
  - [ ] Workflow timeline UI complete
  - [ ] `docs/learning/PHASE_09.md` written

---

## Phase 10: Business Insights and Report Generation
- **Objective:** Synthesize verified statistical, EDA, ML, and SHAP findings into structured business insights and exportable Markdown/HTML/JSON reports.
- **Concepts to Learn:** Grounded generation, citation/provenance linking (tying every claim to a metric ID), template rendering.
- **Implementation Tasks:**
  - Create `Report` ORM model + migration.
  - Implement Business Insights Agent & Report Agent with strict metric-grounding validation.
  - Implement `GET /api/v1/workflows/{id}/report` and `GET /api/v1/reports/{id}/download`.
  - Build React Executive Report viewer with export buttons.
- **Dependencies:** Phase 9.
- **Deliverables:** Grounded report generator, artifact download endpoints, report UI, `docs/learning/PHASE_10.md`.
- **Acceptance Criteria:** Every numeric claim in generated reports maps to a deterministic DB record; unsupported claims are flagged/rejected.
- **Testing Requirements:** Grounding validator tests, export format tests, mocked BI/Report agent tests.
- **Git Branch Name:** `phase-10-insights-reporting`
- **Completion Checklist:**
  - [ ] Grounded BI & Report agents implemented
  - [ ] Report persistence and download endpoints working
  - [ ] Executive Report UI complete
  - [ ] `docs/learning/PHASE_10.md` written

---

## Phase 11: Background Processing and Persistence
- **Objective:** Offload long-running profiling, LangGraph workflows, and ML training to Celery workers backed by Redis so the FastAPI server stays responsive across restarts.
- **Concepts to Learn:** Task queues, message brokers (Redis), worker processes (Celery), idempotency, crash recovery, status polling.
- **Implementation Tasks:**
  - Add Redis + Celery worker configuration (`backend/workers/`).
  - Dispatch workflow execution and ML training as Celery tasks with state persisted in PostgreSQL.
  - Implement worker failure recovery and timeout handling.
- **Dependencies:** Phase 10.
- **Deliverables:** Celery + Redis async execution layer, recovery tests, `docs/learning/PHASE_11.md`.
- **Acceptance Criteria:** API responds immediately with `202 Accepted`; workflows survive FastAPI restart and resume from checkpoints.
- **Testing Requirements:** Celery eager-mode integration tests, workflow recovery tests.
- **Git Branch Name:** `phase-11-background-jobs`
- **Completion Checklist:**
  - [ ] Celery + Redis integrated
  - [ ] Async job execution and recovery verified
  - [ ] `docs/learning/PHASE_11.md` written

---

## Phase 12: AI Evaluation and Benchmarking
- **Objective:** Build an automated benchmarking suite comparing (1) Deterministic Python, (2) Single-Agent AI, and (3) Multi-Agent AI across standard datasets.
- **Concepts to Learn:** Agent evaluation metrics, numerical faithfulness, tool-call validity, latency/token trade-offs, reproducible benchmark harnesses.
- **Implementation Tasks:**
  - Implement evaluation harness (`benchmarks/`) aligned with `docs/EVALUATION_PLAN.md`.
  - Measure task completion, numerical correctness, cleaning accuracy, invalid tool calls, unsupported claims, model score, latency, tokens, and recovery.
  - Generate structured benchmark comparison reports.
- **Dependencies:** Phase 11.
- **Deliverables:** Reproducible benchmark suite, evaluation runner CLI, `docs/learning/PHASE_12.md`.
- **Acceptance Criteria:** Benchmark suite runs deterministically in mock mode and optionally against local Ollama/free-tier Gemini; outputs JSON + Markdown tables without fabricating scores.
- **Testing Requirements:** Unit tests for benchmark scorers (faithfulness, tool-call validator).
- **Git Branch Name:** `phase-12-ai-evaluation`
- **Completion Checklist:**
  - [ ] Benchmark harness implemented
  - [ ] All 3 architectures runnable on standard datasets
  - [ ] `docs/learning/PHASE_12.md` written

---

## Phase 13: Deployment and CI/CD
- **Objective:** Containerize the full platform with Docker, automate testing/linting with GitHub Actions, and document production deployment.
- **Concepts to Learn:** Multi-stage Dockerfiles, Docker Compose networking, GitHub Actions CI pipelines, secrets management, healthchecks.
- **Implementation Tasks:**
  - Create `Dockerfile.backend`, `Dockerfile.frontend`, `docker-compose.yml`.
  - Create `.github/workflows/ci.yml` running `pytest`, `vitest`, linting, and type checks on every PR.
  - Add deployment & operations guide.
- **Dependencies:** Phase 12.
- **Deliverables:** Containerized stack, CI/CD pipeline, `docs/learning/PHASE_13.md`.
- **Acceptance Criteria:** `docker compose up` starts frontend, backend, worker, Redis, and PostgreSQL cleanly; GitHub Actions CI passes on mock mode.
- **Testing Requirements:** Full E2E smoke test in containerized stack; CI workflow validation.
- **Git Branch Name:** `phase-13-deployment-cicd`
- **Completion Checklist:**
  - [ ] Dockerfiles & Compose verified
  - [ ] GitHub Actions CI passing
  - [ ] `docs/learning/PHASE_13.md` written
