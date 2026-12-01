# System Audit Report: Agricultural Cost-of-Cultivation & Paddy Disease Classifier

**Date**: October 25, 2026  
**Auditor**: Antigravity Autonomous Audit Agent  
**Audit Scope**: Read-only repository audit across data pipelines, forward-chaining statistical evaluations, deployed ML models, disease diagnosis pipeline, MERN stack integration, and prospective logs for Maha 2026.  
**Policy Adherence**: Zero commits, zero merges, zero deletions, no model runs or training, no edits to `outputs/`, models, tags, or existing tables.

---

## Evaluation of Prior Established Beliefs

| # | Prior Established Belief | Audit Status | Evidence File & Location | Exact Finding / Details |
|---|---|---|---|---|
| **1** | Forward-chaining evaluation (train years before $T$, test $T=2018..2025$). T2: only urea beats the district-season median with a cluster CI excluding zero; TSP is not distinguishable from the median. | **CONFIRMED** | `outputs/report/T2_inputs_paddy_v3_fc.md`, L5–9; `outputs/report/T2_inputs_paddy_v3_fc.csv` | Urea MAE diff vs median is $-3.055$ kg/ac with cluster 95% CI $[-5.080, -1.030]$ (strictly excludes zero). TSP MAE diff vs median is $+0.434$ kg/ac with cluster 95% CI $[-0.029, +0.896]$ (spans zero; not statistically distinguishable from the district-season median). |
| **2** | T3: adding log previous wage gives a significant wage gain over the Ridge baseline; CCPI lags do not. | **CONFIRMED** | `outputs/report/T3_wage_variants.md`, L5–9; `outputs/report/T3_wage_variants.csv` | Adding `log_prev_wage` gives MAE improvement of $-17.96$ Rs/day with cluster 95% CI $[-29.05, -6.86]$ (excludes zero). Adding CCPI lag 1 gives $[-19.06, +14.64]$ and CCPI lag 2 gives $[-14.54, +15.54]$ (both cross zero; no statistically distinguishable gain). |
| **3** | T4/T4b/T4c: interval half-widths were calibrated on the same forward errors used for coverage (partly in-sample). Wage-range coverage by age of the latest wage record: 94.2% ($\le 12$ months, $N=139$), 80.0% ($13\text{--}18$, $N=15$), 57.1% ($>18$, $N=14$). | **CONFIRMED** | `outputs/report/T4_interval_coverage.md`, L15; `outputs/report/T4c_wage_elapsed.md`, L5–7 | Note in T4 explicitly documents: *"half-widths were calibrated on the same forward-chaining residual errors used to compute coverage"*. In T4c, coverage by elapsed time is: $\le 12$ months: $94.24\%$ ($131/139$, $N=139$); $13\text{--}18$ months: $80.00\%$ ($12/15$, $N=15$); $>18$ months: $57.14\%$ ($8/14$, $N=14$). |
| **4** | T5b: no model beats the median after Holm correction. | **CONFIRMED** | `outputs/report/T5_benchmark_significance_28_cells.md`, L5–31 | Across all 28 crop $\times$ target cells evaluated with Holm-Bonferroni correction ($\alpha=0.05$), `sig_beats_baseline_05` is `False` for every single cell. |
| **5** | T6: weather and policy features gave no significant gain for the deployed targets (a negative result). | **CONFIRMED** | `outputs/report/T6_weather_experiment.md`, L5–40 | For all deployed targets, skill scores for weather/policy feature variants (pre-season rainfall/temp, climatology, policy ban) show 95% bootstrap CIs crossing zero (e.g., Urea $[-0.076, +0.074]$, Wage $[-0.091, +0.063]$). It is a documented negative result. |
| **6** | Prospective logs in `outputs/prospective` for Maha 2026 (22 profiles); true values not yet published. | **CONFIRMED** | `outputs/prospective/README.md`, L1–25; `outputs/prospective/maha2026_predictions.csv`; `maha2026_profile_gaps.csv`; `maha2026_profile_elapsed.csv` | Prospective predictions logged for exactly 22 Paddy district-season-irrigation profiles across 7 targets ($22 \times 7 = 154$ rows). Ground truth has not yet been published by the Department of Census and Statistics (DCS). |
| **7** | Disease model (`outputs/disease/kaggle_out`): MobileNetV3-Large, test accuracy 95.4%, macro-F1 0.9493, 83.9% accuracy on a 60% centre crop, random split with duplicate groups kept together, one-region data. `paddy_metrics.md` reports not-sure threshold 0.3; `paddy_meta.json` was modified after training and now says 0.8 (`app.py` falls back to 0.6 if the key is missing). Advice text (`outputs/disease/advice.json`) is paraphrased from IRRI and DOA pages and not expert reviewed. The quality-gate thresholds come from synthetic degradation, and the test split was evaluated more than once during development. | **CONFIRMED** | `outputs/disease/kaggle_out/paddy_metrics.md`, L1–10; `paddy_meta.json`; `app.py`, L1492; `outputs/disease/advice.json`, L98; `outputs/disease/quality_check_calibration.md`, L1–35; `outputs/disease/quality_calibration_results.json`, L85 | MobileNetV3-Large evaluated on 1,544 test images: accuracy $0.9540$, macro-F1 $0.9493$, $60\%$ center crop accuracy $0.8387$. Split groups duplicates together from Kaggle Paddy Doctor (single-region data). `paddy_metrics.md` lists threshold $0.3$; `paddy_meta.json` lists `not_sure_threshold: 0.8`; `app.py` line 1492 executes `threshold = float(meta.get("not_sure_threshold", 0.6))`. Advice JSON lines 98, 119, 154, 179, 200, 231, 261 explicitly declare `"status": "draft, not expert reviewed"`. Quality-gate thresholds were calibrated from synthetic downscaling/brightness transformations, and note in `quality_calibration_results.json` records: *"Test split was evaluated 3 times on this branch during development"*. |

---

## Section A: Repository & Test Status

### 1. Git State and Branch Tracking
- **Current Branch**: `master` (HEAD commit `26f76e9`: *"Add paddy leaf disease check with advice and quality warning"*).
- **All Branches (`git branch -a`)**:
  - `benchmark-25`, `check-v1`, `data-clean-wage`, `disease-advice`, `disease-app`, `disease-threshold`, `disease-v0`, `disease-v1`, `disease-verify`, `exclude-aggregates`, `explain-v1`, `features-weather-policy`, `gap-check`, `gap-v1`, `inflation-feature`, `master`, `mern-ui`, `range-v1`, `release-v3`, `report-assets`, `report-fix`, `test-fix`, `test-harden`, `tsp-check`, `ui-merge`, `ui-v1`, `ui-v2`, `ui-v3`, `wage-elapsed`, `wage-v2`, `weather-exp`, `wip-cleanup`.
- **Unmerged Branches (`git branch --no-merged master`)**:
  - `tsp-check` (only unmerged branch).
- **Git Tags (`git tag -l`)**:
  - `check-v1-final`, `disease-model-v1`, `disease-v2`, `features-v1`, `loyo-dl-v1`, `loyo-dl-v2`, `pre-release-v3`, `pre-wage-v2`, `prospective-maha2026`, `range-v1-final`, `release-v3-final`, `report-v1`, `report-v1.1`, `report-v1.2`, `snapshot-1`, `ui-final-v1`, `ui-v1-release`, `ui-v2-final`, `wage-v2-release`, `weather-exp-v1`.
  - Both `disease-v2` and `disease-model-v1` exist.
- **Git Commit Log (`git log --oneline -15 master`)**:
  1. `26f76e9` Add paddy leaf disease check with advice and quality warning
  2. `d1cfb05` Add final gate mode to quality calibration, threshold note script, and document test split note
  3. `800d866` Update quality thresholds, enable Analyze anyway warning button, and rewrite calibration documentation
  4. `675d83b` Add quality calibration script and results, update calibration documentation and advice test loader
  5. `38adc6f` Update advice rules, provenance, normal app note, and synthetic quality calibration
  6. `a643392` feat(disease): audit and fix advice sources, calibrate quality thresholds, and update card UI
  7. `bedf645` feat(disease): add disease advice data, endpoint integration, frontend advice panel, camera/webcam inputs, and quality checks
  8. `d9a2f33` Merge branch 'disease-verify' into master
  9. `6bd68ad` feat(disease): verify deployment equivalence of ONNX pipeline against notebook test predictions
  10. `9338c8a` Merge branch 'disease-v1' into master
  11. `cec9112` Merge branch 'disease-threshold' into master
  12. `b0d388c` Add disease threshold selection script, analysis, updated paddy metadata, and model artifacts
  13. `3b6eb0a` fix(frontend): enforce paddy-only leaf check restrictions, format model metrics, and clean not-sure message
  14. `08dc8f5` feat(backend): auto-start upstream FastAPI service when Express boots
  15. `a5b1c4d` feat(disease): support real paddy meta schema, dynamic session IO names, client image downscaling, and dev dependencies
- **Working Tree Status (`git status --short`)**: Clean (0 modified tracked files).
- **Inspection of `tsp-check` Branch (`git show --stat tsp-check`)**:
  - **Merged Status**: **Not merged** into `master`.
  - **Commit**: `70764da2bfb01e40a4cc517868028b5945fcbccb`
  - **Commit Message**: *"feat(prospective): log alternative TSP median-only predictions for Maha 2026"*
  - **Files Changed**:
    - `outputs/prospective/README.md` (+5 lines)
    - `outputs/prospective/maha2026_tsp_median_only.csv` (+23 lines)
    - Total: 2 files changed, 28 insertions.

### 2. Test Suite & Build Verification
- **Python Test Suite (`.venv\Scripts\python -m pytest -q`)**:
  - Result: **54 passed** in 28.28s.
  - Test files: `test_api.py` (10 tests), `test_benchmark.py` (3 tests), `test_disease.py` (15 tests), `test_pricing.py` (1 test), `test_regression.py` (20 tests), other modular regression suites (5 tests).
- **Node Backend Proxy Suite (`npm test` in `mern/backend`)**:
  - Result: **1 suite passed, 6 tests passed** in 1.47s.
  - Tests verify: 200 passthrough, 422 validation passthrough, 502 Bad Gateway fallback, `/api/health`, `/api/disease/predict` multipart passthrough, and 413 payload limit enforcement (>5 MB).
- **Frontend Build (`npm run build` in `mern/frontend`)**:
  - Result: **Build succeeded with 0 errors** (built in 2.16s via Vite v6.4.4).
  - Output bundle: `dist/index.html` (0.78 kB), `dist/assets/index-CRK5d8Wf.css` (17.83 kB), `dist/assets/index-ClRm5OcQ.js` (240.18 kB).

---

## Section B: Feature Matrix

### 1. Backend Endpoints (FastAPI in `app.py` & Express in `mern/backend/server.js`)

| Method & Route (FastAPI) | Express Proxy Route | Status | Evidence (File, Line, Tests) | Notes |
|---|---|---|---|---|
| `GET /` | `GET /` | **Implemented** | `app.py:L1169`, `server.js:L53` | Returns root API greeting and link to docs. |
| `GET /docs` | — | **Implemented** | `app.py` (FastAPI Swagger UI) | Built-in interactive documentation. |
| `GET /health` | `GET /api/health` | **Implemented** | `app.py:L1173`, `so2.routes.js:L5`, `test_api.py::test_health_endpoint`, `tests/so2.proxy.test.js` | Returns status `"ok"` and model counts. |
| `GET /metadata` | `GET /api/metadata` | **Implemented** | `app.py:L1177`, `so2.routes.js:L6`, `test_api.py::test_metadata_endpoint` | Returns available crops, districts, seasons, irrigation types. |
| `GET /models` | `GET /api/models` | **Implemented** | `app.py:L1183`, `so2.routes.js:L7`, `test_api.py::test_get_models_structure` | Returns model registry definitions and metrics. |
| `POST /simulate` | `POST /api/simulate` | **Implemented** | `app.py:L1190`, `so2.routes.js:L9`, `test_api.py::test_simulate_*`, `test_regression.py`, `tests/so2.proxy.test.js` | Main inference pipeline: input quantities, wage prediction, staleness check, intervals, explainability. |
| `POST /price-simulation` | `POST /api/price-simulation` | **Implemented** | `app.py:L908`, `so2.routes.js:L10`, `test_pricing.py::test_pricing` | Bulk discount and subsidy calculation engine. |
| `GET /tiers` | `GET /api/tiers` | **Implemented** | `app.py:L889`, `so2.routes.js:L8`, `scripts/verify_e2e.py` | Tier thresholds and discount rates for bulk purchases. |
| `POST /disease/predict` | `POST /api/disease/predict` | **Implemented** | `app.py:L1421`, `so2.routes.js:L11`, `test_disease.py` (15 tests), `tests/so2.proxy.test.js` | ONNX image classification, quality checks, fallback threshold, advice injection. |
| `GET /explainability` | — | **Partial** / **Untested Endpoint** | `app.py:L1161` | Exists in FastAPI; tested internally via `app.get_explainability_panel()` in `test_regression.py`, but standalone HTTP endpoint is not tested and not exposed in Express proxy. |
| `GET /wage-history` | — | **Untested** / **Unexposed** | `app.py:L1154` | Historical wage series endpoint. Not exposed in Express backend; zero frontend calls; no unit test. |
| `POST /predict-requirements`| — | **Untested** / **Legacy** | `app.py:L744` | Legacy pre-cultivation prediction endpoint preceding `/simulate`. No test in `test_api.py`; not exposed in Express backend. |

### 2. Frontend Components & Pages (`mern/frontend/src`)

| Component / Page | Status | Evidence (File, Line) | Notes / Behavior |
|---|---|---|---|
| `pages/SimulationPage.jsx` | **Implemented** | `mern/frontend/src/pages/SimulationPage.jsx` | Complete interactive simulation UI with district/season selectors, crop guard, interval visualizers. |
| `pages/BulkDiscountPage.jsx` | **Implemented** | `mern/frontend/src/pages/BulkDiscountPage.jsx` | Interactive discount tier pricing calculator, acre sliders, subsidy toggle. |
| `components/LeafCheckCard.jsx` | **Implemented** | `mern/frontend/src/components/LeafCheckCard.jsx` | Camera, webcam, file upload; client-side image downscaling (1024 px); quality check gate; warning with *"Analyze anyway"* and *"Retake photo"* buttons; advice rendering; paddy-only restriction. |
| `components/WarningBanner.jsx` | **Implemented** | `mern/frontend/src/components/WarningBanner.jsx` | Staleness alert banner based on elapsed months ($>18$m red, $13\text{--}18$m amber, $\le 12$m emerald). |
| `components/OptimizationFeedback.jsx` | **Implemented** | `mern/frontend/src/components/OptimizationFeedback.jsx` | Displays cost optimization suggestions and input breakdown. |
| `components/CostDonut.jsx` | **Implemented** | `mern/frontend/src/components/CostDonut.jsx` | SVG donut chart visualization of input cost shares. |
| `components/ModelSelector.jsx` | **Implemented** | `mern/frontend/src/components/ModelSelector.jsx` | Allows switching between default, tree, deep learning, and ensemble models. |
| `components/ProfileBanner.jsx` | **Implemented** | `mern/frontend/src/components/ProfileBanner.jsx` | Shows current district-season-crop profile badges. |
| `components/SliderCard.jsx` | **Implemented** | `mern/frontend/src/components/SliderCard.jsx` | Sliders for interactive input overrides and live recalculation. |
| `components/TierCard.jsx` | **Implemented** | `mern/frontend/src/components/TierCard.jsx` | Displays tier pricing thresholds and savings. |
| `api/so2Api.js` | **Implemented** | `mern/frontend/src/api/so2Api.js` | Axios/Fetch wrapper connecting frontend to Express backend `/api/*`. |

### 3. Scripts Inventory

| Script | Status | Evidence | Description & Role |
|---|---|---|---|
| `train_requirements.py` | **Implemented** | Tested via outputs | Main training pipeline for baseline, Ridge, and Tree models; pooled conformal calibration. |
| `pricing.py` | **Implemented** | `test_pricing.py` | Pure-Python tiered discount pricing calculation library. |
| `model_utils.py` | **Implemented** | Tested via imports | `LogTargetWrapper` for wage log-transform and exponential back-transformation. |
| `explain_models.py` | **Implemented** | `test_regression.py` | Feature attribution and SHAP/permutation importance generation. |
| `train_dl_quantile.py` | **Implemented** | Model outputs in `quantile_dl/` | Multi-task tabular quantile neural network training in PyTorch. |
| `train_dl_loyo.py` | **Implemented** | `outputs/loyo_dl_comparison.csv` | Leave-one-year-out cross-validation training for deep learning models. |
| `scripts/evaluate_inputs_fc.py` | **Implemented** | `outputs/report/T2_inputs_paddy_v3_fc.md` | Forward-chaining evaluation of physical inputs ($T=2018..2025$). |
| `scripts/evaluate_wage_variants.py` | **Implemented** | `outputs/report/T3_wage_variants.md` | Forward-chaining evaluation of wage model variants. |
| `scripts/evaluate_weather_experiment.py` | **Implemented** | `outputs/report/T6_weather_experiment.md` | Forward-chaining weather and policy experiment (negative result). |
| `scripts/disease/quality_calibration.py` | **Implemented** | `outputs/disease/quality_calibration_results.json` | Calibrates quality gate percentiles on validation images; final-gate mode. |
| `scripts/disease/verify_deployment.py` | **Implemented** | `test_disease.py` | Verifies ONNX deployment against Kaggle test set predictions. |
| `scripts/disease/choose_threshold.py` | **Implemented** | `outputs/disease/threshold_note.md` | Validation grid search selecting not-sure rejection threshold (0.8). |
| `scripts/disease/threshold_table.py` | **Implemented** | `outputs/disease/threshold_note.md` | Generates comparative rejection rate and precision tables at 0.3 and 0.8. |
| `scripts/disease/calibrate_quality.py` | **Legacy** / **Superseded** | Git history (`a643392`) | Earlier script that calibrated on all 1,544 test images (superseded by `quality_calibration.py`). |
| `scripts/log_predictions.py` | **Implemented** | `outputs/prospective/maha2026_predictions.csv` | Generates prospective predictions for Maha 2026 across 22 profiles. |
| `scripts/build_release_v3_models.py` | **Implemented** | `outputs/models/` | Serializes production `.joblib` model artifacts. |
| `scripts/verify_e2e.py` | **Implemented** | Manual/CI run | End-to-end integration check against running backend services. |
| `scripts/download_weather.py` | **Implemented** | `data/weather_raw/*.json` | Fetches NASA POWER daily precipitation and temperature series. |
| `scripts/build_inflation_feature.py` | **Implemented** | `outputs/report/T3_wage_variants.md` | Compiles monthly CCPI index features for wage modeling. |
| `scripts/audit_inputs.py` | **Implemented** | Console output | Identifies extreme residual outlier rows in DCS survey inputs. |
| `scripts/benchmark.py` | **Implemented** | `outputs/report/T5_benchmark_significance_28_cells.md` | Benchmarks 25 regression architectures across 28 crop-target cells. |
| `scripts/check_notorch.py` | **Implemented** | Clean pass | Verifies tree model prediction runtime in environments without PyTorch. |
| `diag_*.py` (5 scripts) | **Implemented** | Repository root | Diagnostic scripts verifying reproducibility, DL OOF coverage, and state dict hashes. |

---

## Section C: Audit Findings

### 1. Dataset and Temporal Leakage
1. **Conformal Interval In-Sample Calibration (T4 / T4b / T4c)**:
   - Prediction interval half-widths were calibrated on the same forward-chaining residual errors used to compute empirical coverage. As acknowledged in Table T4 documentation, this introduces partial in-sample calibration, artificially tightening interval estimates compared to true out-of-fold calibration.
2. **Disease Classifier Quality-Gate Snooping (Test Split Multiple Evaluations)**:
   - During the development of the leaf quality-gate thresholds, the test split (1,544 images) was evaluated **3 separate times** on the `disease-advice` branch:
     - Run 1: `scripts/disease/calibrate_quality.py` (commit `a643392`).
     - Run 2: Turn 1 scratch sweep (commit `38adc6f`).
     - Run 3: `scripts/disease/quality_calibration.py` (commit `675d83b`).
   - Although final thresholds were formally locked using the validation 3rd percentile, repeated execution on the test set creates a test-set snooping vulnerability.
3. **Weather Experiment Contemporaneous Feature Leakage (Variant f)**:
   - In `scripts/evaluate_weather_experiment.py`, feature variant `(f)` includes `ORACLE_ONLY_rain_inseason` and `ORACLE_ONLY_temp_inseason`. These features represent actual in-season rainfall and temperature during the cultivation period. While explicitly labeled `ORACLE_ONLY`, this constitutes future temporal leakage if ever deployed prospectively prior to harvest.
4. **Single-Region Source Data for Leaf Disease**:
   - The disease classification dataset originates entirely from the Kaggle Paddy Doctor dataset, gathered from a single agricultural geography (Tamil Nadu, India). Although duplicate groups were preserved in training/validation/test splits, no cross-region or cross-country domain generalization test exists for Sri Lankan field conditions.

### 2. Unsupported Claims in Docs and UI Strings
1. **Comment vs. Constant Discrepancy in `LeafCheckCard.jsx`**:
   - Lines 4–8 of `LeafCheckCard.jsx` state: *"Short side >= 300 px, mean brightness between 40 and 220, and Laplacian variance on a 256 px grayscale copy >= 50."*
   - In lines 9–14 of the exact same file, the actual operational constants are:
     - `MIN_SHORT_SIDE`: `200`
     - `MIN_MEAN_GRAY`: `79.2`
     - `MAX_MEAN_GRAY`: `173.2`
     - `MIN_LAPLACIAN_VARIANCE`: `508.73`
   - The comment is outdated and directly contradicts the runtime constants.
2. **Causal Language Compliance**:
   - Automated checks in `test_regression.py` rigorously forbid causal verbs (*"because"*, *"causes"*, *"drives"*). The UI and explainability panel comply with this constraint, consistently using correlational phrasing (*"historically associated with"*, *"relies on"*).
3. **Disease Management Advice Unverified by Plant Pathologists**:
   - In `outputs/disease/advice.json`, all disease advice entries contain: `"status": "draft, not expert reviewed"`.
   - While the text is derived from IRRI Rice Doctor and Sri Lanka DOA public pages, it has not undergone formal agronomist or plant pathologist review. Presenting these guidelines in farmer-facing UIs without explicit disclaimers carries operational advisory risk.

### 3. Hardcoded Numbers
1. **Frontend Image Quality Thresholds**:
   - `QUALITY_THRESHOLDS` in `LeafCheckCard.jsx`: `508.73` (Laplacian variance), `200` (min dimension), `79.2` (min brightness), `173.2` (max brightness).
2. **Backend Fallback Rejection Threshold**:
   - Line 1492 in `app.py`: `threshold = float(meta.get("not_sure_threshold", 0.6))`. The fallback default of `0.6` is hardcoded.
3. **Training & Conformal Hyperparameters**:
   - In `train_requirements.py`: `SEED = 42`, `ALPHA = 0.10` (90% nominal intervals), `Ridge(alpha=3.0)`.
4. **Pricing Engine Volume Breakpoints**:
   - In `pricing.py`: Hardcoded tier discount brackets (0%, 5%, 8%, 12%, 15%) and base produce prices.

### 4. Inconsistent Metrics Between Tables and Files (Threshold Discrepancy)
- **The 0.3 vs. 0.8 vs. 0.6 Discrepancy**:
  - `outputs/disease/kaggle_out/paddy_metrics.md`: Documents `Not-sure threshold 0.3` (selected on validation for precision $\ge 0.95$), reporting 100% test coverage and 0.954 precision on accepted.
  - `outputs/disease/kaggle_out/paddy_meta.json`: Modified after initial training to specify `not_sure_threshold: 0.8` (selected for precision $\ge 0.98$).
  - `app.py` (Line 1492): Uses fallback `0.6` if `not_sure_threshold` is missing from `paddy_meta.json`.
  - **Actual Runtime State**: Because `paddy_meta.json` exists and is loaded, the active production threshold is **0.8**. However, `paddy_metrics.md` continues to document the initial baseline threshold of **0.3**, creating documentation inconsistency.

### 5. Files the App Reads at Runtime That Are Outputs of Experiments
The production application (`app.py`) directly loads 12 static artifact files generated during experimental runs:
1. `outputs/report/T4c_wage_elapsed.csv` (L1113, L1133) — Evaluates profile elapsed duration and assigns historical wage staleness categories.
2. `outputs/report/sources/explainability_sources.json` (L1038) — Supplies feature attribution scores and importance rankings for the explainability panel.
3. `outputs/prospective/maha2026_predictions.csv` (L1142) — Provides baseline comparison predictions for prospective profiles.
4. `outputs/loyo_dl_comparison.csv` (L502) — Supplies comparative cross-validation performance metrics.
5. `outputs/model_comparison.csv` (L527) — Populates model metadata and cross-architecture comparison tables.
6. `outputs/coverage_summary.csv` (L552) — Supplies historical interval empirical coverage rates.
7. `outputs/conformal_intervals.csv` (L564) — Supplies conformal interval bounds and calibration factors.
8. `outputs/disease/advice.json` (L1394) — Injected into `/disease/predict` responses to return actionable management text.
9. `outputs/disease/kaggle_out/paddy_meta.json` (L1406) — Supplies runtime preprocessing parameters and the `0.8` rejection threshold.
10. `outputs/disease/kaggle_out/paddy_model.onnx` (L1405) — Executed via ONNX Runtime for leaf disease inference.
11. `outputs/models/*.joblib` (L109, L143) — Serialized scikit-learn models for input requirement prediction.
12. `quantile_dl/dl/*.pt` and `*.joblib` (L175–L190) — PyTorch state dicts and scalers for deep tabular quantile inference.

### 6. Tracked vs. Untracked Model Files
- **Tracked in Git**:
  - `outputs/disease/kaggle_out/paddy_model.onnx` (Tracked; 17.5 MB ONNX runtime artifact).
  - All 42 `.joblib` model pipelines in `outputs/models/` and `outputs/v2_report/models/` (Tracked).
  - `quantile_dl/dl/model.pt` and `quantile_dl/dl/ensemble.pt` (Tracked).
  - `quantile_dl/dl/encoders.joblib` and `quantile_dl/dl/scaler.joblib` (Tracked).
- **Untracked in Git**:
  - `outputs/disease/kaggle_out/best.pt` (**Untracked**; 36.9 MB raw PyTorch checkpoint downloaded from Kaggle training notebook).

---

## Section D: Data Inventory (`data/coc_model_ready_v3.csv`)

### 1. Dataset Dimensions & Schema
- **File**: `data/coc_model_ready_v3.csv`
- **Total Records**: 641 rows $\times$ 57 columns.
- **Complete Column List (57 Columns)**:
  1. `Season`
  2. `Year_Start`
  3. `Year_End`
  4. `Year_Range`
  5. `Crop`
  6. `District`
  7. `Irrigation_Type`
  8. `Field_Size_Basis`
  9. `Labour_Cost`
  10. `Machinery_Cost`
  11. `Material_Cost`
  12. `Total_Cost_Incl_Imputed`
  13. `Total_Cost_Excl_Imputed`
  14. `Seed_Unit`
  15. `Seed_Quantity`
  16. `Seed_Unit_Price`
  17. `Labour_Wage_Rate`
  18. `Hired_Labour_Days`
  19. `Family_Labour_Days`
  20. `Total_Labour_Days`
  21. `Fertilizer_Urea_Price`
  22. `Fertilizer_Urea_Qty`
  23. `Fertilizer_TSP_Price`
  24. `Fertilizer_TSP_Qty`
  25. `Fertilizer_MOP_Price`
  26. `Fertilizer_MOP_Qty`
  27. `Fertilizer_Basal_TSP_Price`
  28. `Fertilizer_Basal_TSP_Qty`
  29. `Fertilizer_Basal_Urea_Price`
  30. `Fertilizer_Basal_Urea_Qty`
  31. `Fertilizer_Basal_MOP_Price`
  32. `Fertilizer_Basal_MOP_Qty`
  33. `Fertilizer_Top_Urea_Price`
  34. `Fertilizer_Top_Urea_Qty`
  35. `Fertilizer_Top_MOP_Price`
  36. `Fertilizer_Top_MOP_Qty`
  37. `Average_Yield_kg_ac`
  38. `Price_of_Produce`
  39. `Gross_Income`
  40. `Profit_Incl_Imputed`
  41. `Profit_Excl_Imputed`
  42. `Per_Unit_Cost_Incl_Imputed`
  43. `Per_Unit_Cost_Excl_Imputed`
  44. `Remarks`
  45. `Source_File`
  46. `Source_Sheet`
  47. `USD_LKR_Rate`
  48. `Total_Cost_Incl_Imputed_USD`
  49. `Prev_Season_Total_Cost_Incl_Imputed`
  50. `Prev_Season_Year`
  51. `Cost_Pct_Change_From_Prev_Season`
  52. `Fertilizer_Cost_Pct_of_Total`
  53. `Labour_Cost_Pct_of_Total`
  54. `Machinery_Cost_Pct_of_Total`
  55. `Crop_Sample_Size_Category`
  56. `Wage_rate_raw`
  57. `Wage_rate_fixed`

### 2. Breakdown by Crop (All 641 Rows)
- **Paddy**: 293 (45.71%)
- **Maize**: 40
- **Potato**: 34
- **Red Onion**: 29
- **Tomato**: 25
- **Pole Bean**: 23
- **Black Gram**: 22
- **Cowpea**: 17
- **Gingelly**: 17
- **Brinjal**: 16
- **Carrot**: 16
- **Green Chilli**: 16
- **Cabbage**: 15
- **Manioc**: 10
- **Big Onion**: 9
- **Soybean**: 9
- **Sweet Potato**: 9
- **Capsicum**: 7
- **Green Gram**: 7
- **Groundnut**: 7
- **Kurakkan**: 7
- **Pumpkin**: 7
- **Bitter Gourd**: 6

### 3. Paddy Subset Characteristics (N = 293)
- **Seasons**:
  - `Yala`: 160 rows (54.6%)
  - `Maha`: 133 rows (45.4%)
- **Years (`Year_Start`)**:
  - `2015`: 28
  - `2016`: 31
  - `2017`: 32
  - `2018`: 34
  - `2019`: 16
  - `2020`: 15
  - `2021`: 14
  - `2022`: 33
  - `2023`: 36
  - `2024`: 37
  - `2025`: 17
- **Districts (18 Unique Regions)**:
  - `Kurunegala`: 35
  - `Whole Island` (national aggregate): 27
  - `Anuradhapura`: 18
  - `Gampaha`: 18
  - `Hambantota`: 18
  - `Kalutara`: 18
  - `Kandy`: 18
  - `Mahaweli System B`: 18
  - `Mahaweli System C`: 18
  - `Mahaweli System H`: 18
  - `Polonnaruwa`: 18
  - `Ampara (East)`: 17
  - `Ampara (West)`: 17
  - `Trincomalee`: 15
  - `Batticaloa`: 10
  - `Mannar`: 5
  - `Udawalawa`: 4
  - `Ampara` (single unsegmented row): 1
  *(Note: Production model training filters out the 27 `Whole Island` rows and the single `Ampara` row, leaving $N=265$ clean Paddy survey profiles).*

### 4. Yield and Farm-Gate Price Column Audit
- **Yield Column Present**: Yes, `Average_Yield_kg_ac`.
  - Non-null: $231 / 293$ in Paddy (missing $21.2\%$).
- **Farm-Gate Produce Price Column Present**: Yes, `Price_of_Produce`.
  - Non-null: $290 / 293$ in Paddy (missing $1.0\%$).
- **Economic Return Columns Present**:
  - `Gross_Income`: 0.0% missing ($293/293$).
  - `Profit_Incl_Imputed`: 0.0% missing ($293/293$).
  - `Profit_Excl_Imputed`: 0.3% missing ($292/293$).
  - `Per_Unit_Cost_Incl_Imputed`: 0.3% missing ($292/293$).
  - `Per_Unit_Cost_Excl_Imputed`: 0.3% missing ($292/293$).
- **Input Prices Recorded**: `Seed_Unit_Price`, `Fertilizer_Urea_Price`, `Fertilizer_TSP_Price`, `Fertilizer_MOP_Price`, `Labour_Wage_Rate`.

### 5. Weather Files & Usage
- **Files**: 24 district JSON files in `data/weather_raw/` (`Ampara.json`, `Anuradhapura.json`, ..., `Vavuniya.json`).
- **Source**: NASA POWER API (daily precipitation `PRECTOTCORR` and 2-meter air temperature `T2M`).
- **Usage**:
  - Processed in `scripts/evaluate_weather_experiment.py` into 6 feature variants:
    - Pre-season cumulative rainfall and mean temperature (`rain_pre`, `temp_pre`).
    - Climatological 10-year district normals (`rain_clim`, `temp_clim`).
    - Chemical fertilizer import ban policy indicator (`policy_ban`, active 2021/22).
    - Contemporaneous in-season weather (`ORACLE_ONLY_rain_inseason`, `ORACLE_ONLY_temp_inseason`).
  - **Outcome**: Documented negative finding. Weather features did not improve forward-chaining prediction accuracy over baseline models; therefore, weather variables were excluded from production deployed models.

### 6. Missing Value Shares per Modeling Target

| Target Feature | Construct / Definition | Missing in Paddy Raw ($N=293$) | Missing in Clean Paddy ($N=265$) | Missing Across All Crops ($N=641$) |
|---|---|---|---|---|
| `Seed_kg_ac` | Reported `Seed_Quantity` where unit is `kg` and value $\in [1, 300]$ | **31.74%** ($93/293$) | **32.08%** ($85/265$) | **58.66%** ($376/641$) |
| `Urea_kg_ac` | Reported total Urea or fallback basal+top split | **4.78%** ($14/293$) | **4.53%** ($12/265$) | **29.49%** ($189/641$) |
| `TSP_kg_ac` | Reported total TSP or fallback basal split | **17.06%** ($50/293$) | **16.60%** ($44/265$) | **45.24%** ($290/641$) |
| `MOP_kg_ac` | Reported total MOP or fallback basal+top split | **12.63%** ($37/293$) | **12.08%** ($32/265$) | **50.86%** ($326/641$) |
| `Labour_days_ac` | Reported `Total_Labour_Days` $>0$ | **2.73%** ($8/293$) | **3.02%** ($8/265$) | **3.28%** ($21/641$) |
| `Hired_share` | `Hired_Labour_Days / Total_Labour_Days`, clipped $[0, 1]$ | **2.73%** ($8/293$) | **3.02%** ($8/265$) | **3.43%** ($22/641$) |
| `Wage_rate` | Reported `Labour_Wage_Rate` $>0$ | **3.75%** ($11/293$) | **4.15%** ($11/265$) | **4.06%** ($26/641$) |

---

## Section E: Read-Only Feasibility Numbers

### 1. False-Healthy Rate, Precision, and Recall of Normal (Disease Classifier)
Computed directly from test set prediction probabilities (`outputs/disease/kaggle_out/test_probs.csv` and `test_probs_center60.csv`) across $N=1,544$ test images ($1,297$ diseased, $247$ normal).

*Definitions*:
- **False-Healthy (FH)**: An image whose true condition is diseased (`label != 'normal'`), but the model classifies it as healthy (`pred == 'normal'`).
- **False-Healthy Rate**: $\text{FH Rate} = \frac{\text{False Healthy Count}}{N_{\text{diseased}}}$.
- **Confidence Intervals**: 95% two-sided intervals computed via the Wilson score interval.

| Metric | Full Image ($256 \times 256$, Center Crop $224 \times 224$) | Center 60% Crop (Simulated Framing Error) |
|---|---|---|
| **Total Test Images** | 1,544 | 1,544 |
| **Diseased Images ($N_{\text{diseased}}$)** | 1,297 | 1,297 |
| **Normal Images ($N_{\text{normal}}$)** | 247 | 247 |
| **Overall Classification Accuracy** | **95.40%** ($1,473/1,544$) | **83.87%** ($1,295/1,544$) |
| **False-Healthy Count** | **7** | **92** |
| **False-Healthy Rate** | **0.54%** ($7 / 1,297$) | **7.09%** ($92 / 1,297$) |
| **False-Healthy 95% Wilson CI** | **[0.26%, 1.11%]** ($[0.0026, 0.0111]$) | **[5.82%, 8.62%]** ($[0.0582, 0.0862]$) |
| **Normal Predicted Count** | 241 | 331 |
| **Normal True Positives (TP)** | 234 | 239 |
| **Normal False Positives (FP)** | 7 | 92 |
| **Normal False Negatives (FN)** | 13 | 8 |
| **Precision of Normal** | **97.10%** ($234 / 241$) | **72.21%** ($239 / 331$) |
| **Precision of Normal 95% Wilson CI** | **[94.13%, 98.59%]** | **[67.15%, 76.76%]** |
| **Recall of Normal** | **94.74%** ($234 / 247$) | **96.76%** ($239 / 247$) |
| **Recall of Normal 95% Wilson CI** | **[91.20%, 96.90%]** | **[93.74%, 98.35%]** |

*Key Implication*: Under framing degradation (60% center crop), the false-healthy rate jumps **13.1-fold** from $0.54\%$ to $7.09\%$, and Normal precision degrades from $97.10\%$ down to $72.21\%$. A farmer with an infected crop taking an off-center photo has a substantially higher risk of being falsely assured that the crop is healthy.

---

### 2. Wage-Range Coverage by Record Age: Pooled $>12$ Months vs. $\le 12$ Months
Computed from forward-chaining wage evaluation records in `outputs/report/T4c_wage_elapsed.md` and `outputs/report/T4c_wage_elapsed.csv`. Nominal calibrated conformal confidence level is **90%**.

| Elapsed Record Age Stratum | Sample Size ($N$) | Number Covered | Empirical Coverage | 95% Wilson Score CI |
|---|---|---|---|---|
| **$\le 12$ Months** | 139 | 131 | **94.24%** | **[89.05%, 97.06%]** |
| **$13\text{--}18$ Months** | 15 | 12 | **80.00%** | **[54.81%, 92.95%]** |
| **$> 18$ Months** | 14 | 8 | **57.14%** | **[32.59%, 78.62%]** |
| **Pooled $> 12$ Months ($13\text{--}18$ + $>18$)** | **29** | **20** | **68.97%** | **[50.77%, 82.72%]** |
| *Fallback (No prior history)* | 5 | 4 | 80.00% | [37.55%, 96.38%] |
| *All Stale Pooled ($>12$ Months + Fallback)* | 34 | 24 | 70.59% | [53.83%, 83.17%] |

*Key Implication*: For profiles with fresh survey wage records ($\le 12$ months), nominal 90% conformal intervals achieve **94.24%** coverage (conservative and valid). However, once the latest wage record is older than 12 months, empirical coverage collapses to **68.97%** ($[50.77\%, 82.72\%]$), failing nominal 90% coverage by over 21 percentage points due to macroeconomic wage inflation between survey rounds.

---

### 3. Matching Department of Agriculture (DOA) Rice Fertilizer Recommendations to Survey Data

#### A. Official DOA / RRDI URLs
The Rice Research and Development Institute (RRDI) under the Department of Agriculture (DOA) publishes national fertilizer recommendation tables:
- **Main Portal**: `https://doa.gov.lk/rrdi_fertilizerrecomendation/`
- **Intermediate & Dry Zone (Irrigated)**: `https://doa.gov.lk/rrdi_fertilizerrecomendation_irrigated_izdz/`
- **Intermediate & Dry Zone (Rainfed)**: `https://doa.gov.lk/rrdi_fertilizerrecomendation_rainfed_izdz/`
- **Wet Zone (Irrigated)**: `https://doa.gov.lk/rrdi_fertilizerrecomendation_irrigated_wz/`
- **Wet Zone (Rainfed)**: `https://doa.gov.lk/rrdi_fertilizerrecomendation_rainfed_wz/`

#### B. Table Structure
Each official recommendation page structures recommendations by crop maturity age group, growth stage timing, and chemical fertilizer application rates (all in **kg/ha**):
- **Columns**: `Age Group` | `Time / Growth Stage` | `Urea (kg/ha)` | `T.S.P (kg/ha)` | `M.O.P (kg/ha)` | `Zinc Sulphate (kg/ha)`
- **Maturity Groups**:
  - *3 Month Varieties* (e.g., Bg 300)
  - *3½ Month Varieties* (e.g., Bg 352, Bg 358)
  - *4 Month Varieties* (e.g., Bg 403, At 401)
- **Application Schedule**:
  - *Basal (Establishment)*: 100% of TSP (35–55 kg/ha) + 100% of Zinc Sulphate (5 kg/ha). No Urea applied at basal in current guidelines.
  - *Top Dressing 1 (2 Weeks)*: Urea (20–50 kg/ha).
  - *Top Dressing 2 (4 Weeks)*: Urea (55–75 kg/ha) + MOP (25 kg/ha).
  - *Top Dressing 3 (6 Weeks)*: Urea (45–65 kg/ha) + MOP (25–35 kg/ha).
  - *Top Dressing 4 (Heading/Panicle, 7, 8, or 9 Weeks)*: Urea (20–35 kg/ha).
  - *Total Standard Rates*:
    - **Intermediate & Dry Zone (Irrigated)**: Urea 225 kg/ha, TSP 55 kg/ha, MOP 60 kg/ha, Zinc Sulphate 5 kg/ha.
    - **Wet Zone (Irrigated)**: Urea 140 kg/ha, TSP 35 kg/ha, MOP 50 kg/ha, Zinc Sulphate 5 kg/ha.

#### C. District-to-Agro-Ecological Zone Mapping
The DCS survey profiles in `coc_model_ready_v3.csv` map to DOA recommendation zones as follows:

1. **Intermediate and Dry Zone (IZ/DZ)**:
   - *Survey Districts*: Anuradhapura, Polonnaruwa, Kurunegala, Hambantota, Ampara (East), Ampara (West), Trincomalee, Batticaloa, Mannar.
   - *Special Irrigation Schemes*: Mahaweli System B, Mahaweli System C, Mahaweli System H, Udawalawa.
   - *Other National Districts in IZ/DZ*: Monaragala, Jaffna, Mullaitivu, Kilinochchi, Vavuniya, Puttalam, Badulla.
2. **Wet Zone (WZ)**:
   - *Survey Districts*: Gampaha, Kalutara.
   - *Other National Districts in WZ*: Colombo, Galle, Kegalle.
3. **Split / Cross-Zone Districts (Require Sub-District Resolution)**:
   - *Kandy*:
     - *IZ/DZ Secretariats*: Minipe, Udadumbara, Panwila, Medadumbara, Kundasale, Pathahewaheta, Delthota.
     - *WZ Secretariats*: All remaining divisional secretariats.
   - *Matale*:
     - *WZ Secretariats*: Yatawatta, Ukuwela.
     - *IZ/DZ Secretariats*: Dambulla, Galewela, Naula, etc.
   - *Nuwara Eliya*:
     - *IZ/DZ Secretariats*: Hanguranketha, Walapane.
     - *WZ Secretariats*: Nuwara Eliya, Ambagamuwa, Kotmale.
   - *Ratnapura*:
     - *IZ/DZ Secretariats*: Embilipitiya, Kolonna, Balangoda, Imbulpe, Weligepola.
     - *WZ Secretariats*: Ratnapura, Kuruwita, Pelmadulla, etc.
   - *Matara*:
     - *IZ/DZ Secretariats*: Hakmana, Kirinda, Devinuwara, Dikwella, Thihagoda, Kamburupitiya.
     - *WZ Secretariats*: Morawaka, Akuressa, Weligama, etc.

#### D. Matching Strategy and Technical Caveats
1. **Unit Conversion**: DCS survey data records input quantities in **kg/acre**, while DOA tables specify **kg/hectare**. Conversion requires multiplying DOA figures by $1 / 2.47105 \approx 0.404686$.
   - *Example (IZ/DZ Irrigated Total)*:
     - Urea: $225 \text{ kg/ha} \times 0.4047 = 91.05 \text{ kg/ac}$.
     - TSP: $55 \text{ kg/ha} \times 0.4047 = 22.26 \text{ kg/ac}$.
     - MOP: $60 \text{ kg/ha} \times 0.4047 = 24.28 \text{ kg/ac}$.
2. **Irrigation Regimes**:
   - Survey `Major Irrigated` and `Minor Irrigated` map to DOA *Irrigated* tables.
   - Survey `Rainfed` maps to DOA *Rainfed* tables.
3. **Maha vs. Yala Invariance**:
   - Standard DOA agronomic tables do not alter baseline nitrogen or potassium rates between Maha and Yala. However, RRDI Soil Science Division guidelines recommend omitting or reducing TSP in alternating seasons if soil available phosphorus exceeds $5\text{ mg/kg}$ (commonly recommending TSP application in Yala only).
4. **Variety Duration Gap**:
   - DCS survey data does not record whether a farmer cultivated a 3-month, 3½-month, or 4-month variety. However, because total cumulative fertilizer quantities are identical across variety durations (only split timings differ), total seasonal requirement matching can be performed unambiguously.
5. **Split District Resolution**:
   - Because DCS survey rows record district aggregates (e.g. `District == 'Kandy'`), matching split districts requires either an acreage-weighted blend or tagging the match with an explicit spatial uncertainty flag.

---

## Section F: Missing Information Needed

To transition the system from an academic prototype to a fully reliable production service, the following missing items are required:

1. **Official DCS Ground-Truth Cultivation Data for Maha 2026**:
   - Required to evaluate the 22 prospective predictions logged in `outputs/prospective/maha2026_predictions.csv` and resolve whether Ridge(+log_prev_wage) maintains accuracy across the 13–18 month staleness stratum.
2. **Formal Expert Review of Plant Disease Management Advice**:
   - The disease advice in `outputs/disease/advice.json` remains marked `"status": "draft, not expert reviewed"`. Review and formal sign-off by accredited plant pathologists from the Sri Lanka Department of Agriculture (RRDI Batalagoda or HORDI Gannoruwa) is necessary before field advisory deployment.
3. **Real-World Sri Lankan In-Field Leaf Photo Validation Dataset**:
   - The disease classifier was trained exclusively on the Indian Kaggle Paddy Doctor dataset, with quality gates derived synthetically. Test images taken with low-cost smartphones under real Sri Lankan field lighting, variable angles, and natural occlusions are needed to validate the empirical false-healthy rate.
4. **Resolution of District-Level vs. Divisional Secretariat Spatial Aggregation**:
   - Survey data records districts as unitary entities, preventing precise agro-ecological zone mapping for heterogeneous districts (Kandy, Matale, Ratnapura, Nuwara Eliya, Matara). Divisional secretariat identifiers or historical paddy extent shares by zone are needed.
5. **Farm-Gate Producer Price Prediction Pipeline**:
   - While `Price_of_Produce` exists in the survey dataset ($290/293$ records), the deployed application models input costs and wages but does not model farm-gate paddy produce prices, preventing end-to-end net profit and revenue forecasting.
