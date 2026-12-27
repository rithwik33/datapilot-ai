# DataPilot AI — Multi-Agent System Design

> **Status:** Planned Agent Architecture (Phase 0B). Designed for implementation across Phases 4–10 using LangGraph, `google-genai` (free-tier Gemini) / optional local Ollama, and deterministic Python tools.

---

## 1. Core Principle: Agents Reason, Python Computes

In DataPilot AI, **AI agents never perform arithmetic, statistical tests, or ML training in text**. Every quantitative result comes from deterministic Python tools (`pandas`, `numpy`, `scikit-learn`, `xgboost`, `shap`).

We use an LLM **only** where natural-language understanding, dynamic workflow planning, or human-readable synthesis is genuinely needed. Where a task is purely deterministic, it runs as a **deterministic workflow node or Python tool**, not an LLM call.

---

## 2. Shared LangGraph State (`DataPilotState`)

```python
# Planned schema (illustrative)
class DataPilotState(TypedDict):
    workflow_id: str
    dataset_id: str
    active_version_id: str
    user_objective: str
    schema_summary: dict          # Column names, dtypes, row/col counts (NO raw rows)
    profile_summary: dict         # Deterministic stats from DataProfile
    execution_plan: list[str]     # Ordered steps chosen by Planning Agent
    cleaning_proposal: dict | None
    approval_decision: dict | None
    eda_findings: dict | None
    ml_config: dict | None
    model_results: list[dict]
    evaluation_summary: dict | None
    business_insights: dict | None
    final_report_uri: str | None
    current_node: str
    retry_counts: dict[str, int]
    token_usage: dict[str, int]
    max_token_budget: int
    cancelled: bool
    errors: list[str]
```

---

## 3. Agent Specifications (8 Agents)

### 3.1 Supervisor Agent
- **Purpose:** Top-level coordinator that routes between specialist agents based on shared state and enforces budgets/cancellation.
- **Responsibilities:** Inspect state, decide next node, handle retries/fallbacks, halt on cancellation or budget exhaustion.
- **Inputs:** `user_objective`, `current_node`, `execution_plan`, `errors`, `cancelled`, `token_usage`.
- **Outputs:** Next node route (`next_node`).
- **Tools:** None (pure routing).
- **Shared State Fields:** Reads `execution_plan`, `errors`, `cancelled`, `token_usage`; updates `current_node`.
- **Execution Conditions:** Runs at workflow start and after major phase transitions.
- **Failure Handling:** If a node exceeds `retry_counts`, routes to `error_handler` and marks workflow `failed`.
- **Human Approval Requirements:** None (routes to `human_approval` gate when `cleaning_proposal` exists).
- **Retry Limits:** Max 2 routing retries.
- **Completion Conditions:** `final_report_uri` is populated or workflow is cancelled/failed.
- **Is an LLM Necessary?** **Partially / Optional.** Deterministic state-machine routing handles 90% of transitions; an LLM is only needed for ambiguous error recovery or dynamic re-planning.

### 3.2 Planning Agent
- **Purpose:** Translates the user's natural-language objective + dataset schema into a structured execution plan.
- **Responsibilities:** Identify whether the goal is EDA-only, classification, or regression; identify candidate target column; select which downstream stages are needed.
- **Inputs:** `user_objective`, `schema_summary`, `profile_summary`.
- **Outputs:** Structured `execution_plan` + initial `ml_config` (task type, candidate target).
- **Tools:** `get_profile_summary` (read-only).
- **Shared State Fields:** Reads `user_objective`, `schema_summary`, `profile_summary`; writes `execution_plan`, `ml_config`.
- **Execution Conditions:** Runs once after initial deterministic profiling completes.
- **Failure Handling:** Falls back to a safe default plan (`[quality, eda, report]`) if structured output fails after retries.
- **Human Approval Requirements:** None directly (target selection is confirmed before training if ambiguous).
- **Retry Limits:** Max 2 LLM retries with schema validation.
- **Completion Conditions:** Valid `execution_plan` written to state.
- **Is an LLM Necessary?** **Yes.** Interpreting free-text user objectives (e.g., *"Predict which customers might leave next quarter"*) requires natural-language reasoning.

### 3.3 Data Quality Agent
- **Purpose:** Analyzes deterministic `DataProfile` flags and proposes safe, allowlisted data cleaning operations.
- **Responsibilities:** Recommend imputation, duplicate removal, type casting, or constant-column dropping with plain-English rationale.
- **Inputs:** `profile_summary`, `ml_config`.
- **Outputs:** Structured `cleaning_proposal` referencing only allowlisted operation IDs.
- **Tools:** `inspect_quality_flags`, `validate_cleaning_operations`.
- **Shared State Fields:** Reads `profile_summary`; writes `cleaning_proposal`.
- **Execution Conditions:** Runs when `profile_summary` shows missing values, duplicates, or type anomalies.
- **Failure Handling:** If proposal fails allowlist validation, retry with error feedback; otherwise skip cleaning and log warning.
- **Human Approval Requirements:** **Mandatory.** Execution pauses at `human_approval` before any `DatasetVersion` is created.
- **Retry Limits:** Max 2 retries.
- **Completion Conditions:** Valid `cleaning_proposal` saved to DB (`CleaningProposal`), or cleanly skipped if data has zero quality issues.
- **Is an LLM Necessary?** **Yes (for prioritization & rationale).** While detecting nulls is deterministic, choosing domain-appropriate imputation (e.g., median vs. `"Unknown"` vs. drop) and explaining trade-offs benefits from LLM reasoning.

### 3.4 EDA Agent
- **Purpose:** Selects relevant exploratory analyses and interprets deterministic EDA results.
- **Responsibilities:** Choose target-vs-feature comparisons, correlation methods, and outlier checks; summarize verified patterns.
- **Inputs:** `user_objective`, `schema_summary`, `active_version_id`.
- **Outputs:** `eda_findings` (verified statistics + Plotly chart specs + textual summary).
- **Tools:** `run_correlation_analysis`, `run_distribution_stats`, `run_group_aggregation`, `detect_outliers_iqr`.
- **Shared State Fields:** Reads `schema_summary`, `active_version_id`; writes `eda_findings`.
- **Execution Conditions:** Runs after cleaning approval/skip.
- **Failure Handling:** If tool fails on a column, logs column error and continues with remaining columns.
- **Human Approval Requirements:** None.
- **Retry Limits:** Max 2 retries.
- **Completion Conditions:** `eda_findings` populated with at least summary stats and valid chart specs.
- **Is an LLM Necessary?** **Yes (for selecting relevant slices and summarizing).** Computing stats is 100% deterministic; the LLM decides *which* relationships matter to the user's goal.

### 3.5 Machine Learning Agent
- **Purpose:** Configures and triggers leak-free ML experiments based on the objective and EDA findings.
- **Responsibilities:** Confirm task type (binary/multiclass/regression), select split strategy (stratified, group, or time-aware), and trigger baseline + candidate model training.
- **Inputs:** `ml_config`, `profile_summary`, `eda_findings`, `active_version_id`.
- **Outputs:** `model_results` (list of `TrainedModel` metadata and CV scores).
- **Tools:** `validate_target_column`, `run_ml_training_pipeline` (deterministic scikit-learn/XGBoost).
- **Shared State Fields:** Reads `ml_config`, `active_version_id`; writes `model_results`.
- **Execution Conditions:** Runs only when `execution_plan` includes predictive modeling.
- **Failure Handling:** If target column is invalid or has < 2 classes, returns structured error to Supervisor.
- **Human Approval Requirements:** Optional confirmation if target column was inferred rather than explicitly named.
- **Retry Limits:** Max 1 retry on config; 0 retries on deterministic training crashes unless OOM/timeout.
- **Completion Conditions:** Baseline (`Dummy*`) and candidate models trained and persisted.
- **Is an LLM Necessary?** **Minimally.** Choosing split strategy (e.g., detecting a date column for time-aware split) benefits from LLM reasoning, while all training is deterministic Python.

### 3.6 Evaluation Agent
- **Purpose:** Runs held-out test evaluation and SHAP explainability, then diagnoses model quality (overfitting, underfitting, class imbalance).
- **Responsibilities:** Compare candidate models against the dummy baseline, inspect train vs. test gaps, and summarize top SHAP drivers.
- **Inputs:** `model_results`, `ml_config`.
- **Outputs:** `evaluation_summary` (selected best model, metrics, SHAP top features, diagnostic notes).
- **Tools:** `evaluate_models_on_test`, `compute_shap_explanations`.
- **Shared State Fields:** Reads `model_results`; writes `evaluation_summary`.
- **Execution Conditions:** Runs immediately after `ml_training` succeeds.
- **Failure Handling:** If SHAP fails on a specific model type, falls back to permutation importance or model feature importances.
- **Human Approval Requirements:** None.
- **Retry Limits:** Max 2 retries.
- **Completion Conditions:** Best model selected and all metrics/SHAP summaries persisted.
- **Is an LLM Necessary?** **Yes (for diagnostic interpretation).** Metrics and SHAP values are deterministic; the LLM translates train-vs-test gaps and SHAP drivers into clear diagnostics.

### 3.7 Business Insights Agent
- **Purpose:** Translates technical EDA, evaluation, and SHAP outputs into actionable business recommendations.
- **Responsibilities:** Connect top predictive drivers and segment patterns to the user's original business objective while citing exact metric IDs.
- **Inputs:** `user_objective`, `eda_findings`, `evaluation_summary`.
- **Outputs:** `business_insights` (structured findings with metric citations).
- **Tools:** `verify_metric_citations` (deterministic check that every number exists in state).
- **Shared State Fields:** Reads `user_objective`, `eda_findings`, `evaluation_summary`; writes `business_insights`.
- **Execution Conditions:** Runs after `eda` (for EDA-only workflows) or `evaluation` (for ML workflows).
- **Failure Handling:** If `verify_metric_citations` detects an ungrounded number, regenerates with strict grounding prompt (up to retry limit).
- **Human Approval Requirements:** None.
- **Retry Limits:** Max 2 retries.
- **Completion Conditions:** Grounded `business_insights` verified by `verify_metric_citations`.
- **Is an LLM Necessary?** **Yes.** Synthesizing domain-relevant business recommendations from statistics is a core LLM strength.

### 3.8 Report Agent
- **Purpose:** Compiles all verified artifacts (profile, cleaning decisions, charts, model leaderboard, SHAP, business insights) into a clean final report.
- **Responsibilities:** Assemble structured report sections and render Markdown/HTML/JSON artifacts via deterministic templates + concise executive summary.
- **Inputs:** `profile_summary`, `approval_decision`, `eda_findings`, `evaluation_summary`, `business_insights`.
- **Outputs:** `final_report_uri` + persisted `Report` record.
- **Tools:** `render_report_artifacts` (deterministic Jinja/Markdown renderer).
- **Shared State Fields:** Reads all summary fields; writes `final_report_uri`.
- **Execution Conditions:** Final node before `END`.
- **Failure Handling:** If LLM executive summary fails, falls back to deterministic template summary so the user still receives all metrics and charts.
- **Human Approval Requirements:** None.
- **Retry Limits:** Max 2 retries.
- **Completion Conditions:** `Report` record saved and `final_report_uri` readable on disk.
- **Is an LLM Necessary?** **Minimally.** Executive summary polishing uses an LLM; assembly and formatting are deterministic.

---

## 4. LangGraph Mechanics

- **Nodes:** Each agent or deterministic step (e.g., `profile_node`, `cleaning_exec_node`) is a Python function receiving `DataPilotState` and returning a partial state dict.
- **Edges & Conditional Routing:**
  - `profile_node -> planning_agent` (always).
  - `data_quality_agent -> human_approval_interrupt` (conditional: only if `cleaning_proposal` is non-empty).
  - `eda_node -> ml_agent` (conditional: only if `"ml"` is in `execution_plan`; otherwise jump to `business_insights_agent`).
- **Parallel Execution:** Within deterministic nodes (e.g., computing multiple EDA charts or training 5 candidate models), Python `ThreadPoolExecutor`/Joblib runs independent computations concurrently, keeping graph state updates clean and race-free.
- **Checkpoints:** LangGraph checkpoints state to PostgreSQL after every node so workflows survive server restarts and pause cleanly for human approval.
- **Workflow Cancellation:** Every node checks `state["cancelled"]` before starting; `POST /api/v1/workflows/{id}/cancel` sets the flag in DB so the next node exits cleanly.
- **Token Budgets:** `AgentExecution` records `input_tokens` and `output_tokens` per call. If `sum(tokens) >= max_token_budget`, the Supervisor halts further LLM calls and falls back to deterministic reporting.

---

## 5. End-to-End Walkthrough Example: Customer Churn Prediction

Suppose a user uploads `telecom_churn.csv` (7,043 rows, 21 columns) with objective: *"Identify why customers churn and build a model to predict churn."*

1. **Deterministic Profiling Node:** Computes 7,043 rows, 21 columns, `TotalCharges` has 11 missing values and is stored as string, `Churn` has values `Yes`/`No` (26.5% `Yes`).
2. **Planning Agent:** Reads schema/profile (never raw rows). Outputs `execution_plan = ["quality", "eda", "ml", "evaluation", "insights", "report"]`, `task_type = "binary_classification"`, `target_column = "Churn"`.
3. **Data Quality Agent:** Sees `TotalCharges` is string with 11 nulls. Proposes: (1) cast `TotalCharges` to float, (2) median-impute 11 missing values, (3) drop `customerID` identifier column from modeling features.
4. **Human-in-the-Loop Gate:** Graph checkpoints and pauses (`awaiting_approval`). User approves all 3 steps in the UI.
5. **Deterministic Cleaning Node:** Creates `DatasetVersion v2` (`v2.parquet`); `telecom_churn.csv` remains untouched.
6. **EDA Agent + Tools:** Runs correlation and churn-rate-by-contract-type aggregations; discovers month-to-month contracts have much higher churn than two-year contracts.
7. **ML Agent + Tools:** Splits `v2.parquet` (stratified 70/15/15 train/val/test). Trains `DummyClassifier`, Logistic Regression, Decision Tree, Random Forest, and XGBoost inside `ColumnTransformer` pipelines.
8. **Evaluation Agent + Tools:** Evaluates on held-out test set. XGBoost achieves highest ROC-AUC; SHAP shows `Contract_Month-to-month`, `tenure`, and `MonthlyCharges` are top drivers.
9. **Business Insights & Report Agents:** Synthesize actionable retention insights citing exact test ROC-AUC and SHAP numbers, verified by `verify_metric_citations`, and save the final report.
