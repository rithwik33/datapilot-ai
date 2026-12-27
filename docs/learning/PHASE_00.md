# Phase 00 — Architecture Foundations & System Design

> **Status:** Conceptual & Documentation Phase (Planned Architecture — No application code implemented yet)

---

## 1. Concepts Learned

In Phase 0, we establish the engineering foundation for **DataPilot AI**, a multi-agent AI data science platform. Before writing a single line of application code, we need to understand how modern AI-powered web applications are structured, how components communicate, and why we choose specific patterns.

### 1.1 Software Architecture
**Simple explanation:** Software architecture is the high-level blueprint of a software system. Just as an architect decides where the kitchen, plumbing, and load-bearing walls go before laying bricks, software architecture decides what major parts the program has, what each part is responsible for, and how they talk to each other.

**Project example (Planned):** In DataPilot AI, we separate the **User Interface** (React frontend), the **API Server** (FastAPI backend), the **Deterministic Data/ML Engine** (Python/pandas/scikit-learn), the **Multi-Agent Orchestrator** (LangGraph), and **Storage** (database + local file storage).

### 1.2 Modular Monolith Architecture
**Simple explanation:**
- A **Monolith** is a single deployable application where all backend code runs in one process.
- A **Microservices** architecture splits the backend into many independent servers talking over a network.
- A **Modular Monolith** gives you the best of both worlds for early-stage and medium-scale systems: one deployable backend, but strictly organized into independent internal modules (e.g., `ingestion`, `profiling`, `cleaning`, `modeling`, `agents`, `reporting`) with clean boundaries.

**Project example (Planned):** Instead of running 6 separate Docker containers for profiling, ML, and reporting on day one, DataPilot AI will run one FastAPI backend with cleanly separated Python packages. If the ML training module ever needs its own GPU server later, its clean module boundary makes extracting it easy.

### 1.3 Separation of Concerns (SoC)
**Simple explanation:** Each part of the system should do **one job well** and not mix unrelated responsibilities. For example, the code that handles HTTP requests should not also be calculating correlation matrices or writing SQL queries directly.

**Project example (Planned):**
- **Router/API layer:** Validates HTTP inputs and returns HTTP responses.
- **Service/ML layer:** Runs deterministic pandas/scikit-learn computations.
- **Agent layer:** Decides *which* tools to run and explains results in plain English.
- **Repository/DB layer:** Saves and loads metadata about datasets and jobs.

### 1.4 Client-Server Architecture
**Simple explanation:** Two programs communicate over a network:
- The **Client** (e.g., a React web app in your browser) displays the UI and sends requests.
- The **Server** (e.g., FastAPI running on Python) receives requests, does the heavy work, and sends back responses.

**Project example (Planned):** When you click "Upload CSV" in the browser, React (Client) sends the file over HTTP to FastAPI (Server). FastAPI saves the raw file safely, profiles it, and returns JSON statistics that React renders as charts and tables.

### 1.5 REST APIs
**Simple explanation:** REST (Representational State Transfer) is a standard way for clients and servers to talk over HTTP using predictable URLs (endpoints) and HTTP verbs:
- `GET` — Read data (e.g., `GET /api/v1/datasets/{id}`)
- `POST` — Create or trigger something (e.g., `POST /api/v1/datasets/upload`)
- `DELETE` — Remove something (e.g., `DELETE /api/v1/datasets/{id}`)

Data is usually exchanged in **JSON** format, with standard status codes (`200 OK`, `201 Created`, `400 Bad Request`, `404 Not Found`, `500 Internal Server Error`).

**Project example (Planned):** Uploading a dataset hits `POST /api/v1/datasets`, polling job progress hits `GET /api/v1/jobs/{job_id}`, and fetching the final business intelligence report hits `GET /api/v1/jobs/{job_id}/report`.

### 1.6 Database Architecture
**Simple explanation:** A database stores structured data persistently so it survives server restarts. We distinguish between:
- **Relational Database (e.g., SQLite for local dev, PostgreSQL for production):** Stores structured records in tables with rows, columns, and relationships (e.g., `datasets`, `analysis_jobs`, `reports`).
- **Object/File Storage (e.g., local `data/raw/` folder):** Stores large binary/CSV files. You never store a 500 MB CSV inside a database table cell—you store the *file* on disk and store its *file path and metadata* in the database.

**Project example (Planned):** When a dataset is uploaded, the raw CSV is saved to `data/raw/<dataset_id>.csv` (never overwritten!), while its `id`, `filename`, `row_count`, `column_count`, and `created_at` are saved in the database.

### 1.7 AI Agents vs. Ordinary Functions
**Simple explanation:**
- An **ordinary function** follows fixed, deterministic rules: given input `X`, it always executes the exact same steps to produce `Y` (e.g., `df.describe()`).
- An **AI agent** uses a Large Language Model (LLM) to *reason* about a goal, inspect context, decide *which* tool/function to call next, interpret the tool's output, and adapt if something unexpected happens.

**Crucial DataPilot AI Rule:**
- **Ordinary deterministic Python functions** compute all numbers, p-values, correlations, and model metrics.
- **AI agents** decide *what* analysis makes sense for this dataset, interpret the deterministic numbers, and write human-friendly insights. **Agents never do math in their heads or invent numbers.**

### 1.8 Single-Agent vs. Multi-Agent Systems
**Simple explanation:**
- A **Single-Agent system** gives one LLM prompt all instructions and all 20 tools. As the task grows, the prompt gets bloated, confused, and error-prone.
- A **Multi-Agent system** splits work among focused specialists—each with a clear role, small prompt, and only the tools it needs—coordinated by a supervisor or workflow graph.

**Project example (Planned):** Instead of one giant prompt doing everything, DataPilot AI plans specialized agents:
1. **Profiler / Quality Agent** — inspects schema, missing values, and anomalies.
2. **Cleaning Agent** — recommends and applies safe, reproducible transformations.
3. **EDA Agent** — selects meaningful statistical tests and visualizations.
4. **ML Modeling Agent** — selects target/features, runs baseline + candidate models, evaluates metrics.
5. **Explainability & BI Agent** — translates SHAP/feature importance and metrics into an executive report.

### 1.9 LangGraph: Nodes, Edges, and State
**Simple explanation:** LangGraph models an agent workflow as a **directed graph** (like a flowchart with memory):
- **State:** A shared dictionary/TypedDict (or Pydantic model) passed from step to step (e.g., holding `dataset_id`, `schema_summary`, `cleaning_plan`, `model_metrics`, `errors`).
- **Nodes:** Python functions or agents that read the current State, do work, and return updates to the State.
- **Edges:** Connections that define which node runs next:
  - *Normal edge:* Always go from Node A to Node B.
  - *Conditional edge:* Inspect the State and route dynamically (e.g., "If missing values > 0, go to `cleaning_node`; otherwise skip to `eda_node`").

### 1.10 Git Branching and Pull Requests
**Simple explanation:**
- **`main` branch:** Always holds clean, working, tested code.
- **Feature/Phase branch (e.g., `phase-00-foundations`):** A safe parallel workspace where you build and test one phase without breaking `main`.
- **Pull Request (PR):** A formal request to review and merge your branch into `main` after tests pass.

### 1.11 Environment Variables
**Simple explanation:** Configuration values that change between environments (your laptop vs. a server) or hold secrets (like an API key or database URL). They live in a `.env` file (which is **gitignored** and never committed) or OS environment variables, and are loaded at runtime.

**Project example (Planned):** `LLM_PROVIDER=ollama` (free local model) or `DATABASE_URL=sqlite:///./datapilot.db`. Keeping these out of source code prevents accidental secret leaks on GitHub.

### 1.12 Why We Need Automated Testing
**Simple explanation:** Manual testing ("I clicked the button and it worked") breaks as soon as your project grows—you forget to re-test old features when adding new ones. **Automated tests** (e.g., `pytest`) are small scripts that verify your functions, APIs, and agent routing in seconds.

**Project example (Planned):** In DataPilot AI, automated tests will:
- Verify deterministic math/ML functions produce exact expected outputs.
- Use **mock AI responses** so tests run fast, offline, deterministically, and for free without calling any external LLM.
- Catch regressions immediately before merging a branch.

---

## 2. Technical Definitions

| Term | Definition |
| :--- | :--- |
| **Modular Monolith** | Single deployable application organized into loosely coupled, domain-focused modules. |
| **Separation of Concerns** | Design principle of dividing a program into distinct sections, each addressing a separate concern. |
| **REST API** | Architectural style for HTTP APIs using resource URLs, standard HTTP methods, and stateless requests. |
| **Deterministic Computation** | Calculation that always produces the exact same output for the same input (no randomness/hallucination). |
| **Data Leakage** | Accidental use of test/future information during model training, leading to overly optimistic metrics. |
| **State (LangGraph)** | Shared structured data object passed and updated across graph nodes during execution. |
| **Mocking** | Replacing an external dependency (like an LLM API) with a predictable fake object during tests. |

---

## 3. Planned Architecture & End-to-End Walkthrough

> **Note:** Everything described in this section is **PLANNED** for upcoming phases. No application code has been implemented in Phase 0.

### 3.1 System Architecture Diagram (Planned)

```mermaid
flowchart LR
    U[User Browser] -->|HTTP / JSON| FE[React Frontend - Planned]
    FE -->|REST API| API[FastAPI Backend - Planned]
    subgraph Modular Monolith Backend
        API --> ING[Ingestion & Storage Module]
        API --> ORCH[LangGraph Multi-Agent Orchestrator]
        ORCH --> PROF[Profiler Agent]
        ORCH --> CLEAN[Cleaning Agent]
        ORCH --> EDA[EDA Agent]
        ORCH --> ML[ML Modeling Agent]
        ORCH --> BI[BI & Explainability Agent]
        PROF & CLEAN & EDA & ML --> DET[Deterministic Python / pandas / scikit-learn Engine]
        ORCH -->|Schema & Summaries Only| LLM[Local/Free LLM e.g. Ollama]
    end
    ING -->|Raw CSV preserved| FS[(File Storage)]
    API -->|Metadata & Jobs| DB[(SQLite / Postgres)]
```

### 3.2 Walkthrough: Dataset Upload to Final Report (Planned)

1. **Upload:** User selects `sales.csv` in the React UI and clicks Upload. React sends `POST /api/v1/datasets` to FastAPI.
2. **Safe Ingestion:** FastAPI validates the file type/size, saves the original file untouched to `data/raw/<uuid>.csv`, and records metadata in the database.
3. **Job Creation:** User starts an analysis (`POST /api/v1/jobs`). FastAPI creates a job record (`status: pending`) and triggers the LangGraph workflow.
4. **Profiling Node:** Deterministic Python computes row/column counts, data types, missing percentages, and summary stats. **Only this compact schema/summary** (never the raw dataset) is shown to the Profiler Agent.
5. **Conditional Routing (Cleaning):** LangGraph checks the state: if missing values, duplicates, or type issues exist, it routes to the Cleaning Node; otherwise it skips ahead. Cleaning writes a *new* processed file (`data/processed/<uuid>.csv`), preserving the raw file.
6. **EDA Node:** Deterministic scripts compute correlations, distributions, and outlier checks; the EDA Agent selects key findings and chart specs.
7. **ML Modeling Node:** Deterministic scikit-learn splits data (preventing data leakage), trains baseline and candidate models, and records evaluation metrics (e.g., F1, RMSE, ROC-AUC).
8. **Explainability & BI Node:** Deterministic feature importance / SHAP values are computed; the BI Agent synthesizes an executive summary grounded strictly in those numbers.
9. **Final Report:** Job status becomes `completed`. React fetches `GET /api/v1/jobs/{id}/report` and displays interactive charts, model metrics, and insights.

---

## 4. Important Commands (Phase 0)

```powershell
# Check repository status
git -C datapilot-ai status

# Create and switch to a dedicated phase branch
git -C datapilot-ai checkout -b phase-00-foundations

# List all branches
git -C datapilot-ai branch -a
```

---

## 5. Illustrative Code Examples (Conceptual / Planned Only)

> These small snippets illustrate concepts from Phase 0. They are **not** part of the codebase yet.

### Ordinary Function vs. AI Agent Tool Call
```python
# Ordinary deterministic function: always computes exact mean
def compute_missing_percentage(series) -> float:
    return float(series.isna().mean() * 100.0)
```

### Conceptual LangGraph State
```python
from typing import TypedDict, Optional, Dict, Any

class AnalysisState(TypedDict):
    dataset_id: str
    schema_summary: Dict[str, Any]   # Safe metadata only, never raw rows
    has_missing_values: bool
    model_metrics: Optional[Dict[str, float]]
    final_report: Optional[str]
```

---

## 6. Design Decisions

1. **Modular Monolith over Microservices:** Keeps local development simple, avoids network/DevOps overhead, while maintaining clean module boundaries.
2. **Deterministic Math + Agent Reasoning:** LLMs are great at planning and explaining, terrible at arithmetic. Separating deterministic computation from LLM reasoning prevents hallucinated statistics.
3. **Privacy-by-Design (Schema-Only LLM Context):** Never sending full datasets to external LLMs protects user privacy, reduces token costs, and avoids context-window limits.
4. **Free & Open-Source First:** Supports local/free models (e.g., Ollama) and open-source Python tools (FastAPI, pandas, scikit-learn, LangGraph, pytest) with no mandatory paid APIs.

---

## 7. Common Mistakes to Avoid

- Sending raw CSV rows into an LLM prompt (leaks data, wastes tokens, hits context limits).
- Letting an LLM "calculate" averages, p-values, or accuracy scores instead of running Python.
- Overwriting the original uploaded CSV during data cleaning.
- Committing `.env` files or API keys to Git.
- Skipping automated tests because "it worked manually once."

---

## 8. Debugging Instructions (Phase 0)

- **Wrong directory for Git commands:** If the `.git` folder lives inside a nested `datapilot-ai/` directory, always run Git commands inside `datapilot-ai/` or pass `-C datapilot-ai`.
- **Accidental edits on `main`:** Run `git status` and `git branch` before editing any file to confirm you are on the dedicated phase branch.

---

## 9. Interview Questions & Answers

### Beginner (5)
1. **What is software architecture, and why does it matter?**
   *Answer:* It is the high-level structure of a system—its components, responsibilities, and interactions. Good architecture keeps code maintainable, testable, and easy to change as requirements grow.
2. **What is the difference between a client and a server?**
   *Answer:* A client (e.g., browser/React) requests data and renders UI for the user; a server (e.g., FastAPI) processes requests, runs business logic/ML, accesses storage, and returns responses.
3. **What does REST mean in REST API?**
   *Answer:* Representational State Transfer—a stateless HTTP API style where URLs represent resources (like `/datasets`) and HTTP verbs (`GET`, `POST`, `DELETE`) represent actions on them.
4. **Why do we use environment variables instead of hardcoding settings?**
   *Answer:* They separate configuration and secrets (API keys, DB URLs) from code, allowing the same code to run safely in dev, test, and production without committing secrets to Git.
5. **Why shouldn't we store large CSV files directly inside a relational database table?**
   *Answer:* Relational databases are optimized for structured, indexed rows—not large blobs. Storing files on disk/object storage and keeping only metadata + file paths in the DB is faster and cheaper.

### Intermediate (5)
6. **Why choose a Modular Monolith over Microservices for a new platform like DataPilot AI?**
   *Answer:* Microservices add network latency, distributed debugging, and deployment complexity. A modular monolith gives fast local development and single-process simplicity while enforcing clean module boundaries for future extraction.
7. **How does Separation of Concerns apply to an AI data science backend?**
   *Answer:* HTTP routing (FastAPI), deterministic math/ML (pandas/scikit-learn), agent orchestration (LangGraph), and persistence (DB) live in separate layers so each can be tested and changed independently.
8. **What is the difference between an ordinary Python function and an AI agent?**
   *Answer:* An ordinary function follows fixed, deterministic control flow. An AI agent uses an LLM to reason over goals and context, choose tools dynamically, and adapt based on tool outputs.
9. **In LangGraph, what are Nodes, Edges, and State?**
   *Answer:* State is the shared data object passed through the workflow; Nodes are units of work that read and update State; Edges (normal or conditional) determine which node executes next.
10. **Why do we mock LLM responses in automated tests?**
    *Answer:* Real LLM calls are slow, non-deterministic, require network/API keys, and may incur cost. Mocking makes tests fast, repeatable, offline-capable, and free.

### Advanced (3)
11. **Why is it dangerous to let an LLM compute statistical or ML metrics directly, and how does DataPilot AI prevent it?**
    *Answer:* LLMs predict probable tokens rather than executing exact arithmetic, leading to hallucinated numbers. DataPilot AI enforces a strict boundary: deterministic Python computes all metrics, and agents only interpret and explain those verified outputs.
12. **How do you design an AI data platform to protect user data privacy when using LLMs?**
    *Answer:* Never send raw dataset rows to external LLMs. Send only aggregated statistics, column names, data types, and anonymized schema summaries, and support local open-source LLMs (e.g., Ollama).
13. **When should you transition from a single-agent design to a multi-agent system, and what trade-offs does it introduce?**
    *Answer:* Transition when a single prompt accumulates too many tools and responsibilities, degrading tool-selection accuracy. Trade-offs include higher orchestration complexity, extra latency from multiple LLM calls, and careful state-schema management.

---

## 10. Short Revision Notes

- **Architecture:** Modular Monolith (React client + FastAPI server + LangGraph orchestrator + Deterministic Python engine + DB/File storage).
- **Golden Rule:** Python does the math; Agents do the reasoning and explanation.
- **Privacy Rule:** Raw CSVs stay local and untouched; only schemas/summaries go to LLMs.
- **Git Rule:** One dedicated branch per phase; never commit secrets; never touch `main` directly.


---

## 11. Phase 0B Additions — Architecture & Planning Concepts

### 11.1 What is an API Contract?
**Simple explanation:** An **API contract** is the formal agreement between the Frontend (client) and Backend (server) about *exact* URLs, HTTP methods, request fields, response shapes, and error codes. Just like a restaurant menu tells you what you can order and what you will receive, an API contract lets frontend and backend developers work independently without guessing.

**Project example (Planned):** In [docs/API_SPECIFICATION.md](../API_SPECIFICATION.md), `POST /api/v1/workflows/{id}/approve` specifies that `decision` must be `"approved"`, `"rejected"`, or `"modified"`, and returns `409 Conflict` if the workflow is not in `awaiting_approval` state.

### 11.2 What is a Database Schema?
**Simple explanation:** A **database schema** is the blueprint of your database—it defines every table, its columns, data types (e.g., `uuid`, `int`, `jsonb`, `timestamp`), and rules (like `NOT NULL` or `UNIQUE`).

**Project example (Planned):** Our `DATA_PROFILE` table has columns `id`, `dataset_id`, `dataset_version_id`, `summary_stats`, `column_schemas`, `quality_flags`, and `created_at`.

### 11.3 What is a Foreign Key?
**Simple explanation:** A **foreign key** is a column in one table that points to the **primary key** of another table, creating a guaranteed link between them. The database prevents you from creating an orphan record pointing to a non-existent parent.

**Project example (Planned):** In `DATASET_VERSION`, the `dataset_id` column is a foreign key pointing to `DATASET.id`. You cannot create a version for a dataset that doesn't exist.

### 11.4 What is an ER Diagram?
**Simple explanation:** An **Entity-Relationship (ER) diagram** is a visual map of your database tables (entities), their columns, and how they connect (one-to-one, one-to-many).

**Project example (Planned):** In [docs/ARCHITECTURE.md](../ARCHITECTURE.md), our ER diagram shows that one `DATASET` can have many `DATASET_VERSION` records (`||--o{`), while one `CLEANING_PROPOSAL` receives at most one `APPROVAL_DECISION` (`||--o|`).

### 11.5 What is Modular Architecture?
**Simple explanation:** **Modular architecture** means organizing a codebase into self-contained building blocks (modules) where each block has a clear boundary and communicates through clean interfaces instead of reaching into another block's internals.

**Project example (Planned):** Our `ml/` module trains and evaluates models without knowing anything about FastAPI HTTP requests, and our `api/` module handles HTTP without knowing how `ColumnTransformer` works.

### 11.6 What is Agent Orchestration?
**Simple explanation:** **Agent orchestration** is the traffic controller for a multi-agent system. It decides which agent runs first, what shared state it sees, when to pause for human approval, when to retry on failure, and when the workflow is finished.

**Project example (Planned):** LangGraph orchestrates our 8 agents—for instance, pausing after the Data Quality Agent until the user approves cleaning, or skipping ML training if the user only asked for EDA.

### 11.7 What is Deterministic Execution?
**Simple explanation:** **Deterministic execution** means running the exact same code on the exact same input **always** produces the exact same output, every single time. LLMs are *non-deterministic* (probabilistic), whereas Python math and fixed-seed scikit-learn pipelines are deterministic.

**Project example (Planned):** Running `DataProfile` twice on `telecom_churn.csv` always produces the exact same `11` missing values in `TotalCharges`.

### 11.8 What is a Baseline ML Model?
**Simple explanation:** A **baseline ML model** is the simplest possible model (like always predicting the most common class or the average value). It gives you a minimum score to beat—if your fancy XGBoost model cannot beat a `DummyClassifier`, something is broken!

**Project example (Planned):** Every ML experiment in DataPilot AI trains `DummyClassifier` (classification) or `DummyRegressor` (regression) alongside Logistic/Linear Regression, Decision Tree, Random Forest, and XGBoost.

### 11.9 Why Do AI Systems Need Evaluation?
**Simple explanation:** Because AI systems can fail silently—they might sound confident while inventing numbers, calling invalid tools, or burning huge token budgets. **Evaluation** measures accuracy, numerical faithfulness, latency, and cost objectively against baselines.

**Project example (Planned):** In [docs/EVALUATION_PLAN.md](../EVALUATION_PLAN.md), we compare a pure deterministic Python pipeline, a single-agent workflow, and our 8-agent DataPilot AI system on identical datasets and metrics.
