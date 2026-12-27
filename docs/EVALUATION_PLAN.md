# DataPilot AI — AI Evaluation & Benchmarking Plan

> **Status:** Planned Evaluation Framework (Phase 0B). Will be implemented in Phase 12. No benchmark results exist yet and none are fabricated.

---

## 1. Objective

Measure whether a **Multi-Agent AI workflow** genuinely outperforms simpler alternatives on data science tasks—without sacrificing numerical accuracy, safety, or cost efficiency.

---

## 2. Systems Under Comparison

1. **Baseline A — Deterministic Python Workflow:** Fixed script pipeline (auto-profile → default median/mode imputation → standard EDA → fixed ML suite → template report) with zero LLM calls.
2. **Baseline B — Single-Agent AI Workflow:** One LLM prompt given all tools (profiling, cleaning, EDA, ML, evaluation, reporting) in a single ReAct loop.
3. **System C — Multi-Agent AI Workflow (DataPilot AI):** 8-role LangGraph architecture with specialized prompts, conditional routing, HITL approval, and metric-citation grounding.

---

## 3. Comparable Evaluation Metrics

| Metric | How It Is Measured |
| :--- | :--- |
| **Task Completion Rate** | % of benchmark runs reaching `completed` without unhandled crashes or infinite loops. |
| **Numerical Correctness** | % of reported statistics/metrics matching ground-truth deterministic Python values within $10^{-4}$ tolerance. |
| **Cleaning Accuracy** | F1 / exact-match score of proposed cleaning fixes against known injected dataset defects (e.g., string-typed numbers, duplicates). |
| **Invalid Tool Calls** | Count of schema-invalid or non-allowlisted tool invocations per run. |
| **Unsupported Claims** | Count of numeric or causal claims in the final report not backed by a deterministic artifact ID. |
| **Model Performance** | Held-out test ROC-AUC (classification) or RMSE / $R^2$ (regression) achieved by the selected pipeline. |
| **Execution Latency** | Wall-clock seconds from workflow start to final report. |
| **Token Consumption** | Total `input_tokens + output_tokens` logged in `AgentExecution`. |
| **API Call Count** | Number of external/local LLM calls per workflow. |
| **Failure Recovery** | % of runs recovering cleanly when an injected fault occurs (e.g., malformed LLM JSON or missing column). |

---

## 4. Benchmark Datasets & Procedure (Planned)

### Candidate Open-Source Benchmark Datasets
1. **Telco Customer Churn** (Binary classification, mixed numeric/categorical, known `TotalCharges` type/null defect).
2. **Titanic / Synthetic Survival** (Binary classification, high missingness in `Age`/`Cabin`, identifier columns to drop).
3. **California Housing** (Regression, skewed numeric features, outlier handling).
4. **Iris / Wine Quality** (Multiclass classification, clean vs. noisy variants).

### Procedure
- Run each dataset through **Baseline A**, **Baseline B**, and **System C** under identical train/test splits (`random_seed = 42`).
- Record all 10 metrics automatically via the Phase 12 benchmark harness (`benchmarks/`).
- Run in **Mock LLM mode** in CI for regression checks, and optionally with local **Ollama** or **Gemini free-tier** for live qualitative benchmarking.
