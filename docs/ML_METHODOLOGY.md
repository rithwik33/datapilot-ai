# DataPilot AI — Machine Learning Methodology

> **Status:** Planned ML Pipeline Specification (Phase 0B). Designed for implementation in Phases 7–8 using `pandas`, `numpy`, `scikit-learn`, `xgboost`, `shap`, and `mlflow`.

---

## 1. Supported Problem Types & Algorithms

### Supported Tasks
1. **Binary Classification:** Predict one of two classes (e.g., Churn: `Yes` / `No`).
2. **Multiclass Classification:** Predict one of three or more classes (e.g., Customer Tier: `Low` / `Medium` / `High`).
3. **Regression:** Predict a continuous numeric value (e.g., House Price or Monthly Spend).

### Supported Algorithms
| Algorithm | Task Types | Role in DataPilot AI |
| :--- | :--- | :--- |
| `DummyClassifier` | Binary / Multiclass | **Mandatory Baseline** (most frequent / stratified) |
| `DummyRegressor` | Regression | **Mandatory Baseline** (mean / median) |
| Logistic Regression | Binary / Multiclass | Interpretable linear classification benchmark |
| Linear Regression (Ridge/OLS) | Regression | Interpretable linear regression benchmark |
| Decision Tree | All 3 | Non-linear interpretable rule-based model |
| Random Forest | All 3 | Bagged ensemble, robust to non-linearities |
| XGBoost | All 3 | Gradient-boosted trees for high tabular accuracy |

---

## 2. End-to-End ML Workflow & Leakage Prevention

```mermaid
flowchart LR
    Raw["DatasetVersion"] --> Target["Target Validation"]
    Target --> Split["Split: Train / Val / Held-Out Test"]
    Split -->|Train Only| Prep["Fit ColumnTransformer (Impute, Encode, Scale)"]
    Prep --> CV["Cross-Validation & Hyperparameter Tuning (Train/Val)"]
    CV --> Select["Select Best Model on Validation/CV"]
    Select --> TestEval["Single Final Evaluation on Untouched Test Set"]
    TestEval --> SHAP["SHAP Explainability & MLflow Logging"]
```

### Golden Rule: Zero Data Leakage
**Data leakage** happens when information from the validation or test set accidentally influences preprocessing or training—producing artificially high scores that fail in production.

To prevent leakage:
1. **Split FIRST, preprocess SECOND:** Split the dataset into Train, Validation, and Held-Out Test sets *before* computing any mean, median, scaler range, or category encoding.
2. **`Pipeline` + `ColumnTransformer`:** Wrap all preprocessing inside `sklearn.pipeline.Pipeline` and `sklearn.compose.ColumnTransformer` so `.fit()` is called **only on training data**, and `.transform()` is applied to validation/test data.
3. **Held-Out Test Set:** Never use the test set during model selection or hyperparameter tuning. Evaluate on the test set **once** at the end.

---

## 3. Data Splitting Strategies

- **Standard Tabular Split:** Stratified train/val/test (e.g., 70% / 15% / 15%) for classification to preserve class balance; random split with fixed `random_seed` (default `42`) for regression.
- **Group-Aware Split (`GroupShuffleSplit` / `StratifiedGroupKFold`):** Used when multiple rows belong to the same entity (e.g., multiple transactions per `customer_id`), ensuring the same customer never appears in both train and test.
- **Time-Aware Split (`TimeSeriesSplit` / chronological cutoff):** Used when a timestamp column exists and future values are predicted from past records—train on older dates, test on newer dates.

---

## 4. Preprocessing, Feature Engineering & Reproducibility

- **Target Column Selection:** User-specified or suggested by Planning Agent from schema, then validated deterministically (non-null target rows, $\ge 2$ unique classes for classification, numeric for regression).
- **Missing Value Handling:**
  - Numeric: Median imputation (`SimpleImputer(strategy="median")`) + optional missingness indicator.
  - Categorical: Most-frequent or constant `"__missing__"` (`SimpleImputer(strategy="constant", fill_value="__missing__")`).
- **Categorical Encoding:** `OneHotEncoder(handle_unknown="ignore")` for low-cardinality columns; frequency/ordinal encoding for high-cardinality columns.
- **Feature Scaling:** `StandardScaler` applied to numeric features for linear/logistic models (tree models are scale-invariant, though keeping a clean `ColumnTransformer` per model family avoids mistakes).
- **Feature Engineering:** Safe, deterministic transforms (e.g., extracting year/month/day-of-week from datetime columns; dropping unique ID columns).
- **Cross-Validation & Hyperparameter Tuning:** $k$-fold CV ($k=5$ default, stratified for classification) with bounded `RandomizedSearchCV` / `GridSearchCV` grids.
- **Random Seeds:** Fixed `random_state=42` stored in `MLExperiment.random_seed` for reproducibility.
- **Model Persistence & Tracking:** Save full `Pipeline` (preprocessor + estimator) via `joblib` to `data/models/...` and log parameters, CV scores, test metrics, and artifact URIs to **MLflow**.

---

## 5. Evaluation Metrics (Beginner-Friendly Math)

Let $y_i$ be the true value, $\hat{y}_i$ the predicted value, and $n$ the number of samples.

### Classification Metrics
Using True Positives ($TP$), False Positives ($FP$), True Negatives ($TN$), and False Negatives ($FN$) from the **Confusion Matrix**:

- **Accuracy:** Fraction of all predictions that are correct.
  $$\text{Accuracy} = \frac{TP + TN}{TP + TN + FP + FN}$$
  *Caveat:* Misleading on imbalanced datasets (e.g., 95% non-churn gives 95% accuracy by always predicting "No").
- **Precision:** Of all predicted positives, how many were actually positive?
  $$\text{Precision} = \frac{TP}{TP + FP}$$
- **Recall (Sensitivity):** Of all actual positives, how many did we catch?
  $$\text{Recall} = \frac{TP}{TP + FN}$$
- **F1-Score:** Harmonic mean of Precision and Recall (balances both).
  $$F_1 = 2 \cdot \frac{\text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$$
- **ROC-AUC:** Area Under the Receiver Operating Characteristic curve. Measures how well the model ranks a random positive higher than a random negative across all probability thresholds ($0.5$ = random guessing, $1.0$ = perfect).

### Regression Metrics
- **MAE (Mean Absolute Error):** Average absolute error in the same units as $y$.
  $$\text{MAE} = \frac{1}{n} \sum_{i=1}^{n} |y_i - \hat{y}_i|$$
- **MSE (Mean Squared Error):** Average squared error; penalizes large errors heavily.
  $$\text{MSE} = \frac{1}{n} \sum_{i=1}^{n} (y_i - \hat{y}_i)^2$$
- **RMSE (Root Mean Squared Error):** Square root of MSE, bringing units back to $y$.
  $$\text{RMSE} = \sqrt{\text{MSE}}$$
- **$R^2$ (Coefficient of Determination):** Fraction of target variance explained by the model ($1.0$ = perfect, $0.0$ = no better than predicting the mean $\bar{y}$).
  $$R^2 = 1 - \frac{\sum_{i=1}^{n}(y_i - \hat{y}_i)^2}{\sum_{i=1}^{n}(y_i - \bar{y})^2}$$

---

## 6. SHAP Explainability

- **Global Explanations:** Mean absolute SHAP value $| \phi_j |$ per feature across a held-out sample, showing which features drive predictions overall.
- **Local Explanations:** Per-row SHAP contributions showing why a specific customer was predicted high-risk vs. low-risk.
- **Explainer Selection:** `TreeExplainer` for Decision Tree, Random Forest, and XGBoost; `LinearExplainer` for Linear/Logistic Regression; permutation importance fallback if needed.
