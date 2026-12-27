# DataPilot AI — System Architecture

> **Status:** Planned Architecture (Phase 0B). All components, modules, and database tables described below are planned for implementation in Phases 1–13.

---

## 1. Architectural Style: Modular Monolith

DataPilot AI uses a **Modular Monolith** architecture for its backend:
- **Single deployable unit:** One FastAPI application process (plus Celery workers in Phase 11+) rather than premature microservices.
- **Strict internal boundaries:** Each domain (`datasets`, `profiling`, `cleaning`, `eda`, `ml`, `agents`, `reporting`, `audit`) owns its own schemas, services, and repositories.
- **Why this fits:** Zero network serialization overhead between modules, simple local debugging, transactional DB consistency, and clean module interfaces if any heavy component (such as ML training) ever needs extraction later.

---

## 2. High-Level Architecture Diagram (Planned)

```mermaid
flowchart TB
    User["User Browser"]
    subgraph Frontend["Frontend (React + TypeScript + Vite + Tailwind + Plotly)"]
        UI["UI Pages & Components"]
        APIClient["Typed REST Client"]
    end

    subgraph Backend["Backend Modular Monolith (FastAPI + Python 3.11)"]
        Router["API Router Layer (Pydantic Validation)"]
        AuthGuard["Privacy & Input Guardrails"]
        ServiceLayer["Deterministic Service Layer"]
        Orch["LangGraph Multi-Agent Orchestrator"]
        ToolLayer["Allowlisted Deterministic Tool Layer"]
        MLPipeline["ML Pipeline (Pandas / Scikit-learn / XGBoost / SHAP)"]
    end

    subgraph Async["Async Execution (Phase 11+)"]
        Redis[("Redis Broker")]
        Celery["Celery Workers"]
    end

    subgraph Persistence["Storage & Tracking"]
        Postgres[("PostgreSQL (Metadata, State, Audit)")]
        ArtifactFS[("Artifact Storage (Raw CSV, Parquet Versions, Models, Reports)")]
        MLflow[("MLflow Tracking Store")]
    end

    LLM["External/Local LLM (Free-Tier Gemini or Local Ollama)"]

    User --> UI
    UI --> APIClient
    APIClient -->|HTTP/JSON| Router
    Router --> AuthGuard
    AuthGuard --> ServiceLayer
    ServiceLayer --> Orch
    Orch -->|Schema & Redacted Summaries Only| LLM
    Orch --> ToolLayer
    ToolLayer --> MLPipeline
    ServiceLayer --> Postgres
    ServiceLayer --> ArtifactFS
    MLPipeline --> MLflow
    Router -->|Long Jobs| Redis
    Redis --> Celery
    Celery --> Orch
```

---

## 3. Layer Responsibilities

### 3.1 Frontend Architecture
- **Stack:** React, TypeScript, Vite, Tailwind CSS, Plotly.js.
- **Responsibilities:** Dataset upload/preview, profile visualization, human-in-the-loop (HITL) cleaning approval UI, workflow progress timeline, model leaderboard, SHAP plots, and executive report viewer.
- **Boundary:** Never executes ML or data transformations locally; communicates strictly via versioned REST APIs (`/api/v1/...`).

### 3.2 Backend & Service Layer
- **API Layer (`backend/api/`):** FastAPI routers, Pydantic request/response schemas, HTTP status mapping, file size/type validation. Contains zero business or ML logic.
- **Service Layer (`backend/services/`):** Coordinates database transactions, artifact storage, deterministic profiling, cleaning execution, EDA, and workflow triggering.
- **Database Layer (`backend/db/`, `backend/models/`):** SQLAlchemy 2.0 ORM models and Alembic migrations.

### 3.3 Agent Orchestration & Tool Execution Layer
- **Orchestrator (`backend/agents/`):** LangGraph `StateGraph` managing shared state, conditional routing, human approval interrupts, checkpoints, and retry budgets.
- **Tool Execution Layer (`backend/tools/`):** Strongly typed, allowlisted Python tools (e.g., `compute_profile`, `apply_cleaning_plan`, `train_baseline_model`). Agents **never** execute arbitrary generated Python code.

### 3.4 ML Pipeline & Artifact Storage
- **ML Pipeline (`backend/ml/`):** Deterministic preprocessing (`ColumnTransformer`, `Pipeline`), leak-free splitting, model training, evaluation, SHAP computation, and MLflow logging.
- **Artifact Storage (`data/`):** Large binary/tabular files are stored on disk (or S3-compatible object storage later), **never** inside PostgreSQL columns:
  - `data/raw/<dataset_id>/original.<ext>` — immutable original upload.
  - `data/versions/<dataset_id>/v<n>.parquet` — cleaned/versioned datasets.
  - `data/models/<experiment_id>/<model_id>.joblib` — serialized pipelines.
  - `data/reports/<report_id>/report.{md,html,json}` — generated reports.

---

## 4. Core Workflows (Planned)

### 4.1 Dataset Processing Workflow

```mermaid
flowchart LR
    Upload["Upload CSV/Excel"] --> Validate["Validate Type, Size & Encoding"]
    Validate --> RawSave["Save Immutable Raw File"]
    RawSave --> Profile["Deterministic Statistical Profiling"]
    Profile --> QualityAgent["Data Quality Agent Proposes Cleaning"]
    QualityAgent --> HITL{"Human Approval Gate"}
    HITL -->|Approved| CleanExec["Apply Allowlisted Cleaning -> New DatasetVersion"]
    HITL -->|Rejected / Skipped| UseRaw["Use Original Version"]
    CleanExec --> EDA["EDA & ML Pipeline"]
    UseRaw --> EDA
```

### 4.2 Agent Execution Workflow

```mermaid
flowchart TD
    Start(["Start Workflow"]) --> Plan["Planning Agent"]
    Plan --> ProfileCheck["Deterministic Profile Tool"]
    ProfileCheck --> Quality["Data Quality Agent"]
    Quality --> Approval{"Human Approval Required?"}
    Approval -->|Yes| Pause["Checkpoint & Wait for User Decision"]
    Pause -->|Resumed| ApplyClean["Deterministic Cleaning Tool"]
    Approval -->|No| EDA["EDA Agent + Deterministic EDA Tools"]
    ApplyClean --> EDA
    EDA --> ML["ML Agent + Leak-Free Training Tools"]
    ML --> Eval["Evaluation Agent + Metrics/SHAP Tools"]
    Eval --> Insights["Business Insights Agent"]
    Insights --> Report["Report Agent"]
    Report --> End(["Completed"])
```

### 4.3 Request–Response Sequence (Async Workflow)

```mermaid
sequenceDiagram
    participant U as User (React)
    participant API as FastAPI Router
    participant DB as PostgreSQL
    participant Q as Celery / Redis
    participant LG as LangGraph Orchestrator
    participant LLM as Gemini Free / Ollama

    U->>API: POST /api/v1/workflows (dataset_id, objective)
    API->>DB: Insert Workflow (status=pending)
    API->>Q: Enqueue run_workflow(workflow_id)
    API-->>U: 202 Accepted (workflow_id)
    Q->>LG: Start graph execution
    LG->>DB: Update status=running, save checkpoint
    LG->>LLM: Send redacted schema + profile summary
    LLM-->>LG: Structured cleaning proposal
    LG->>DB: Save CleaningProposal, status=awaiting_approval
    U->>API: GET /api/v1/workflows/{id}
    API-->>U: status=awaiting_approval + proposals
    U->>API: POST /api/v1/workflows/{id}/approve
    API->>DB: Save ApprovalDecision
    API->>Q: Resume workflow from checkpoint
    LG-->>DB: Complete ML, Evaluation, Report
    U->>API: GET /api/v1/workflows/{id}/report
    API-->>U: 200 OK (Final Report)
```

---

## 5. Database Architecture & Entity Relationships

Large files (CSVs, Parquet versions, `.joblib` models, report files) live in **Artifact Storage**; PostgreSQL stores structured metadata, file URIs, workflow state, and audit logs.

### 5.1 ER Diagram

```mermaid
erDiagram
    DATASET ||--o{ DATASET_VERSION : has
    DATASET ||--o{ DATA_PROFILE : has
    DATASET ||--o{ WORKFLOW : triggers
    DATASET_VERSION ||--o{ DATA_PROFILE : profiled_by
    DATASET_VERSION ||--o{ ML_EXPERIMENT : trains_on
    WORKFLOW ||--o{ AGENT_EXECUTION : logs
    WORKFLOW ||--o{ CLEANING_PROPOSAL : generates
    WORKFLOW ||--o{ ML_EXPERIMENT : runs
    WORKFLOW ||--o{ REPORT : produces
    WORKFLOW ||--o{ AUDIT_EVENT : records
    CLEANING_PROPOSAL ||--o| APPROVAL_DECISION : receives
    ML_EXPERIMENT ||--o{ TRAINED_MODEL : produces
    TRAINED_MODEL ||--o{ EVALUATION_RESULT : evaluated_by

    DATASET {
        uuid id PK
        string name
        string original_filename
        string file_format
        string raw_storage_uri
        bigint file_size_bytes
        string sha256_checksum
        timestamp created_at
    }
    DATASET_VERSION {
        uuid id PK
        uuid dataset_id FK
        int version_number
        string storage_uri
        int row_count
        int column_count
        boolean is_raw
        timestamp created_at
    }
    DATA_PROFILE {
        uuid id PK
        uuid dataset_id FK
        uuid dataset_version_id FK
        jsonb summary_stats
        jsonb column_schemas
        jsonb quality_flags
        timestamp created_at
    }
    WORKFLOW {
        uuid id PK
        uuid dataset_id FK
        uuid active_version_id FK
        text objective
        string status
        string current_node
        jsonb checkpoint_state
        timestamp created_at
        timestamp updated_at
    }
    AGENT_EXECUTION {
        uuid id PK
        uuid workflow_id FK
        string agent_name
        string status
        int attempt_number
        int input_tokens
        int output_tokens
        float duration_ms
        text error_message
        timestamp created_at
    }
    CLEANING_PROPOSAL {
        uuid id PK
        uuid workflow_id FK
        uuid source_version_id FK
        jsonb proposed_operations
        text rationale
        string status
        timestamp created_at
    }
    APPROVAL_DECISION {
        uuid id PK
        uuid proposal_id FK
        string decision
        jsonb approved_operations
        text reviewer_note
        timestamp decided_at
    }
    ML_EXPERIMENT {
        uuid id PK
        uuid workflow_id FK
        uuid dataset_version_id FK
        string task_type
        string target_column
        string split_strategy
        int random_seed
        string mlflow_run_id
        timestamp created_at
    }
    TRAINED_MODEL {
        uuid id PK
        uuid experiment_id FK
        string algorithm_name
        boolean is_baseline
        jsonb hyperparameters
        string artifact_uri
        float training_time_sec
        timestamp created_at
    }
    EVALUATION_RESULT {
        uuid id PK
        uuid model_id FK
        string split_name
        jsonb metrics
        jsonb confusion_matrix
        jsonb shap_summary
        boolean is_selected_best
        timestamp created_at
    }
    REPORT {
        uuid id PK
        uuid workflow_id FK
        text executive_summary
        jsonb structured_sections
        string artifact_uri
        timestamp created_at
    }
    AUDIT_EVENT {
        uuid id PK
        uuid workflow_id FK
        string event_type
        string actor
        jsonb payload
        timestamp created_at
    }
```

### 5.2 Key Constraints & Integrity Rules
- **Primary Keys:** UUIDv4 (`id`) on all 12 entities for safe distributed/async generation.
- **Foreign Keys & Cascades:**
  - `DatasetVersion.dataset_id -> Dataset.id` (`ON DELETE CASCADE`), unique constraint on `(dataset_id, version_number)`.
  - `ApprovalDecision.proposal_id -> CleaningProposal.id` (`UNIQUE` — one decision per proposal).
  - `EvaluationResult.model_id -> TrainedModel.id` (`ON DELETE CASCADE`).
- **Immutability:** `Dataset.raw_storage_uri` and `DatasetVersion` rows where `is_raw = true` are never updated or overwritten.

---

## 6. Error Handling, Security & Privacy

- **Error Handling:** Typed domain exceptions mapped to consistent JSON error responses (`code`, `message`, `details`, `request_id`). Agent failures trigger bounded retries before transitioning the workflow to `failed` with preserved checkpoints.
- **Untrusted Uploads:** Validate extensions (`.csv`, `.xlsx`), MIME types, max file size, formula injection (`=`, `+`, `-`, `@` cell prefixes on export), and malformed encodings.
- **LLM Privacy Boundary:** A dedicated redactor strips raw rows and PII-like sample values before any prompt is constructed. Only column names, dtypes, and aggregate counts/statistics are sent.
- **No Arbitrary Code Execution:** Agents select from parameterized, allowlisted Python functions—never `eval()` or `exec()` on LLM-generated code.

---

## 7. Proposed Folder Structure (Planned)

```text
datapilot-ai/
├── AGENTS.md
├── README.md
├── docs/
│   ├── PROJECT_PLAN.md
│   ├── ARCHITECTURE.md
│   ├── AGENT_DESIGN.md
│   ├── DEVELOPMENT_RULES.md
│   ├── ML_METHODOLOGY.md
│   ├── API_SPECIFICATION.md
│   ├── TESTING_STRATEGY.md
│   ├── EVALUATION_PLAN.md
│   └── learning/
│       └── PHASE_00.md
├── backend/                    # Planned (Phase 1+)
│   ├── app/
│   │   ├── main.py
│   │   ├── core/               # Config, logging, exceptions
│   │   ├── db/                 # Session, base, Alembic migrations
│   │   ├── models/             # SQLAlchemy ORM models
│   │   ├── schemas/            # Pydantic API & state schemas
│   │   ├── api/v1/             # FastAPI routers
│   │   ├── services/           # Ingestion, profiling, cleaning, EDA, reporting
│   │   ├── ml/                 # Pipelines, trainers, evaluators, SHAP
│   │   ├── agents/             # LangGraph state, nodes, LLM clients
│   │   └── workers/            # Celery tasks (Phase 11+)
│   └── tests/
├── frontend/                   # Planned (Phase 1+)
│   ├── src/
│   └── tests/
└── data/                       # Gitignored local artifact storage (Phase 2+)
    ├── raw/
    ├── versions/
    ├── models/
    └── reports/
```
