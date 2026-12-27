# DataPilot AI — Testing Strategy

> **Status:** Planned Testing Strategy (Phase 0B). Automated tests will be implemented alongside each phase using `pytest` (backend/ML/agents) and `vitest` (frontend).

---

## 1. Core Testing Principles

- **Offline & Free:** Automated tests must never call external paid or rate-limited LLM APIs. All agent tests use `MockLLMClient`.
- **Honest Verification:** Every phase requires passing tests before completion; failures are reported directly and never hidden.
- **Fast Feedback:** Unit tests run in milliseconds; integration/DB tests use isolated test databases.

---

## 2. Test Categories

| Category | Tooling | What It Verifies |
| :--- | :--- | :--- |
| **Backend Unit Tests** | `pytest` | Pure Python functions: profiling stats, cleaning operations, allowlist validation, privacy redaction, metric citation checks. |
| **Frontend Tests** | `vitest`, React Testing Library | Component rendering, form validation, upload states, approval UI interactions, mocked API responses. |
| **API Integration Tests** | `pytest` + FastAPI `TestClient` | HTTP status codes, Pydantic validation errors (`400`/`413`/`404`/`409`), response schemas, error envelopes. |
| **Database Tests** | `pytest` + test PostgreSQL / SQLite | SQLAlchemy relationships, foreign-key cascades, unique constraints, Alembic migration up/down checks. |
| **Dataset Validation Tests** | `pytest` | Corrupted CSVs, unsupported extensions, oversized files, empty files, formula-injection neutralization. |
| **ML Correctness Tests** | `pytest` + synthetic datasets | Deterministic outputs with fixed `random_seed`, baseline beating random/constant checks, metric parity with `sklearn.metrics`. |
| **Data Leakage Tests** | `pytest` | Verify `ColumnTransformer` scalers/imputers fit **only** on training split (changing test-set values must not alter fitted training means/medians). |
| **Agent Orchestration Tests** | `pytest` + `MockLLMClient` | LangGraph node transitions, conditional routing, retry limits, token budget enforcement, cancellation handling. |
| **Mock LLM Tests** | `pytest` | Structured output schema parsing, malformed JSON recovery, verification that zero raw dataset rows appear in prompts. |
| **Workflow Recovery Tests** | `pytest` | Checkpointing after HITL pause, resuming from DB state after simulated process restart. |
| **End-to-End (E2E) Tests** | `pytest` / Playwright (later) | Full flow on a small sample dataset (e.g., 100-row churn CSV): upload → profile → approve → train → evaluate → report. |
| **Performance Tests** | `pytest-benchmark` / timing assertions | Profiling & preview latency bounds on 50k-row synthetic CSVs; memory bounds during streaming/chunked reads. |
