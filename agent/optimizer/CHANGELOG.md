# Changelog — Aswenna Cost-Optimization Engine (`/agent/optimizer/`)

All notable changes to the `/agent/optimizer/` module are documented in this file.

---

## [2.2.1] - 2026-10-22 (Current Version - Frozen; Tier A simulated margins not validated)

### Core Algorithmic & Architectural Changes
- **Reference-Year Comparability:**
  - Group and rank scenarios strictly whose `reference_margin_year` values are equal or differ by at most 1 ($|y_1 - y_2| \le 1$).
  - Scenarios outside the most common 1-year window are partitioned into `not_rankable` with reason `"reference years differ"`.
  - Added top-level and summary field `reference_years_used` reporting the active survey year window (e.g. `[2024, 2025]` or `[2024]`).
  - Added unit test `test_reference_year_comparability_window`.
- **Low-Sample Guard (`reference_margin_low_sample`):**
  - Added configuration constant `REFERENCE_MARGIN_MIN_SAMPLE_SIZE = 3` in `config.py`.
  - Added flag `reference_margin_low_sample = True` when `reference_margin_n < 3`.
  - Low-sample scenarios are excluded from `ranked` and placed into `not_rankable` with reason `"low reference sample"`, while preserving their `reference_margin_*` fields.
  - Added unit test `test_reference_margin_low_sample_flag_and_exclusion`.
- **Separate Lists (`ranked` and `not_rankable`):**
  - Returned `ranked` (ordered strictly by `reference_margin_latest_lkr` descending) and `not_rankable` as separate arrays.
  - Scenarios with no reference margin appear only in `not_rankable` with reason `"no reference margin"` and keep their predicted cost and break-even fields.
  - Completely removed the break-even fallback from the ranking.
  - Added unit test `test_separate_lists_and_break_even_fallback_removed`.
- **Wording & Governance:**
  - Extended `reference_margin_note` to state the margin is `"after counting family labour and own land at estimated value (economic cost)"`.
  - Full template: `"In <year>, N surveyed farms in this group earned a median of Rs X per acre after counting family labour and own land at estimated value (economic cost). This is what happened, not a forecast."`
  - Updated `agent/optimizer/output_schema.json` and `agent/optimizer/README.md`.
  - Added unit test `test_extended_reference_margin_note_wording`.
- **Housekeeping & Verification:**
  - Bumped version to `2.2.1` in `VERSION`, `CHANGELOG.md`, `README.md`, and `BACKTEST.md`.
  - All 77 unit tests pass (`pytest agent/tests`, 353 warnings: 268 Pandas `FutureWarning` + 85 NumPy `DeprecationWarning`).

---

## [2.2.0] - 2026-10-22 (Superseded Version)

### Core Algorithmic & Architectural Changes
- **Reference Margin (No Model):**
  - Added `reference_margin_latest_lkr`: median realized net margin ($Y \times P - C$) of survey rows of the same `(Crop, District, Season, Irrigation_Type)` in the latest survey year available for that group.
  - Attached `reference_margin_year` and `reference_margin_n` to every scenario.
  - Applied Stale Rule: If the latest survey year is before 2023, `reference_margin_latest_lkr` is set to `null` with explanatory text `reference_margin_explanation` and `reference_margin_note`.
  - Added deterministic farmer-facing text `reference_margin_note`: `"In <year>, N surveyed farms in this group earned a median of Rs X per acre. This is what happened, not a forecast."`
- **Demote Simulation (Config-Driven):**
  - Added `PROFIT_DISPLAY_TIER_A = "reference_only"` (default) or `"scenario"`.
  - In `"reference_only"` mode: withholds simulated margin percentiles ($P_{10}/P_{50}/P_{90}$), loss probability, and `stress_margin_p50` from assistant-facing output (`margin_status = "reference_only"`). Smallholders receive empirical cost ranges, typical cost estimate, adjusted break-even, latest observed farm-gate price, and `reference_margin_*` fields.
  - In `"scenario"` mode: returns full simulation output alongside mandatory validation advisory note: `"Backtest (2023-2025, N=39): predicted loss probability 47.7% vs realized 5.1%; margin error worse than simple baselines; use for illustration only."`
  - Internal Monte Carlo simulation code remains completely intact.
- **Reference Margin Ranking (`ranking_basis`):**
  - Retained `ranking_validated = False`.
  - Scenarios are ranked by `reference_margin_latest_lkr` descending (nulls last with break-even fallback) when ranking is requested.
  - Sets `ranking_basis = "latest_survey_margin_comparable_farms"`.
  - Backtest evaluated rank correlation corresponds to Baseline 3 (Latest Earlier Margin, $N=39$): overall $\rho = 0.48$ [95% CI: 0.20, 0.70], within-district $\rho = 0.51$ [95% CI: -0.05, 0.77]; no validation is claimed.
- **Housekeeping & Governance:**
  - Bumped version to `2.2.0`. Set `VERSION` STATUS to `"Frozen; Tier A simulated margins not validated"`.
  - Initialized git repository and recorded commit hash.
  - Added unit tests covering both display modes, the stale rule, and reference margin ranking (73 tests passed, 324 warnings).

---

## [2.1.0] - 2026-10-22 (Superseded Version)

### Core Algorithmic & Statistical Changes
- **Live-Aligned Conformal Recalibration (`COST_CONFORMAL_INTERVAL_*`):**
  - Eliminated training feature contamination (`Prev_Season_Total_Cost_Incl_Imputed`) in the rolling-origin backtest.
  - Resolved double-log target transformation bug in `TransformedTargetRegressor`.
  - Recomputed clean out-of-sample log residuals ($N=320$ records across 2019–2025).
  - Shipped live expanding calibration multipliers:
    - Tier A (Commercial Vegetables): `[0.923x, 1.799x]` ($q_{10} = -0.0797, q_{90} = +0.5874$, width $0.876\times \hat{C}$, $N=57$).
    - Tier B (Field Crops/Tubers): `[0.996x, 1.798x]` ($q_{10} = -0.0038, q_{90} = +0.5867$, width $0.802\times \hat{C}$, $N=226$).
    - Pooled Total: `[0.972x, 1.799x]` ($q_{10} = -0.0281, q_{90} = +0.5870$, width $0.827\times \hat{C}$, $N=283$).
- **Empirical Residual Monte Carlo Draws (`COST_DRAW_METHOD = "empirical_residual"`):**
  - Replaced legacy symmetric lognormal sampling with direct bootstrapping from live-aligned calibration residuals $C^{(i)} = \hat{C} \times \exp(r^{(i)})$.
  - Preserves empirical location, variance, and upward skew of real-world smallholder expenditure shocks without imposing an ungrounded Gaussian bell curve.
- **Cost-Centre Consistency (`cost_draw_centre_note`):**
  - Documented that Tier A Monte Carlo draws are centred at $+8.3\%$ ($N=57$), which is centred below the recent 2024–2025 survey spending median ($+13.2\%$, $N=23$).
  - Added `cost_draw_centre_note` field to Tier A outputs.
- **Display-Only Typical Cost Estimate & Adjusted Break-Even:**
  - Added `typical_cost_estimate_lkr = predicted_cost * multiplier` strictly for display:
    - Tier A: $1.1321\times$ ($+13.2\%$, $N=23$).
    - Tier B: $1.1450\times$ ($+14.5\%$, $N=94$).
    - Pooled: $1.1426\times$ ($+14.3\%$, $N=117$).
  - Added deterministic advisory note `cost_reading_note`.
  - Added `break_even_price_adjusted_lkr_kg` and `break_even_gap_adjusted_lkr_kg` with stale-price guards.
- **Neutralized Benchmark Advice:**
  - Removed speculative efficiency assumptions when farmer expenditure falls below the 10th percentile bound.
- **Frozen Output Schema:**
  - Published `agent/optimizer/output_schema.json` documenting every field consumed by the assistant layer.

---

## [2.0.0] - 2026-10-21 (Superseded Version)

### Superseded Architecture
- **Recalibrated Conformal Intervals with Legacy Lognormal Draws:**
  - Implemented empirical conformal intervals $(0.923, 1.799)$ for Tier A and $(0.996, 1.798)$ for Tier B.
  - Retained `COST_DRAW_METHOD = "lognormal"`, which symmetrically centered simulated costs around $\hat{C}$, underestimating actual right-skewed smallholder expenditure overruns.
- **Tier B Conservative Policy (`PROFIT_DISPLAY_TIER_B = False`):**
  - Disabled margin simulation for field crops due to un-indexed historical survey prices.
- **Recency Guards Added:**
  - Added `latest_price_year_stale` (threshold year 2023).
  - Added `cost_reference_year_stale` (threshold year 2022).
  - Added `ranking_validated = False` caveat.
- **Why Superseded:**
  - The intermediate rolling residual file used in calibration retained test-row `Prev_Season_Total_Cost_Incl_Imputed` (leakage) and applied log1p twice.
  - Lognormal cost sampling failed to reflect empirical error skew.

---

## [1.0.0] - 2026-10-20 (Superseded Initial Version)

### Initial Architecture
- **Fixed Log-Sigma Prediction Intervals:**
  - Assumed static Gaussian error $\sigma_{\log} = 0.15$ for cost prediction intervals ($\pm 1.28 \sigma_{\log}$).
- **Simultaneous Margin Simulation Across All Crops:**
  - Attempted to simulate gross margins for both Tier A vegetables and Tier B field crops.
- **Same-Year Retail Price Leakage in Initial Audits:**
  - Preliminary audit drafts evaluated Tier A against same-year harvest retail prices rather than prior-years only.
- **Why Superseded:**
  - Severe interval undercoverage: fixed $\pm 1.28 \sigma_{\log}$ captured only $43.1\%$ of realized post-devaluation survey costs (56.4% Tier A, 39.7% Tier B).
  - Tier B historical survey prices captured only $30\%$ to $56\%$ of modern post-crisis crop value, generating deeply flawed net margin estimates.
