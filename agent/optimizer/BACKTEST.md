# Aswenna Cost-Optimization Agent Backtest Report

> **Current Shipped Version:** v2.2.1 (2026-10-22)  
> **Status:** Frozen; Tier A simulated margins not validated  
> **Policy:** `PROFIT_DISPLAY_TIER_A = "reference_only"` (default) or `"scenario"`, `PROFIT_DISPLAY_TIER_B = False` (Strict Tier B Cost-Only), `COST_DRAW_METHOD = "empirical_residual"`  
> **Ranking:** Ordered by `reference_margin_latest_lkr` descending (|y1 - y2| <= 1 window, low-sample excluded) with `ranking_basis = "latest_survey_margin_comparable_farms"` (Baseline 3, unvalidated)  
> **Output Lists:** Separate arrays for `ranked` and `not_rankable`; break-even fallback removed from ranking.  
> **Protocol:** Strictly Live-Aligned Out-of-Sample Backtest (held-out years 2023, 2024, 2025; residuals and prices strictly $< T$)

---

## 1. Current Validated Results (Shipped Optimizer Logic v2.2.1)

This section documents the empirical performance of the shipped `/agent/optimizer/` logic across the held-out post-devaluation survey years **2023, 2024, and 2025** ($N = 195$ total survey enterprises: 39 Tier A commercial vegetables + 156 Tier B field crops).

### 1.1 Live-Aligned Backtest Protocol
1. **Strict Temporal Separation:** For each test year $T \in \{2023, 2024, 2025\}$, the ExtraTrees cost model was trained strictly on data prior to $T$ ($\text{Year\_Start} < T$) and queried with `Prev_Season_Total_Cost_Incl_Imputed = None` (the production inference contract).
2. **Live-Aligned Cost Residuals:** Prediction intervals and Monte Carlo cost draws for test year $T$ strictly utilized rolling-origin out-of-sample log residuals from years $< T$ (expanding window $[2019, T-1]$):
   - **$T = 2023$:** Residuals from $2019..2022$ ($N=25$ Tier A, $N=100$ Tier B); Multipliers: Tier A $[0.960\times, 1.931\times]$, Tier B $[1.060\times, 1.920\times]$.
   - **$T = 2024$:** Residuals from $2019..2023$ ($N=41$ Tier A, $N=162$ Tier B); Multipliers: Tier A $[0.901\times, 1.908\times]$, Tier B $[0.987\times, 1.833\times]$.
   - **$T = 2025$:** Residuals from $2019..2024$ ($N=57$ Tier A, $N=226$ Tier B); Multipliers: Tier A $[0.923\times, 1.799\times]$, Tier B $[0.996\times, 1.798\times]$ (shipped production constants).
3. **Live-Aligned Price Inputs:**
   - **Tier A:** Retail prices used the 4-year seasonal average from $[T-4, T-1]$; farm-to-retail transmission ratios were sampled from `joined_cost_price.csv` records with $\text{Year\_Start} < T$.
   - **Tier B:** Suppressed from net margin simulation (`PROFIT_DISPLAY_TIER_B = False`); evaluated strictly on cost range coverage and benchmark cost classification.
4. **Monte Carlo Engine:** Ran $N = 5,000$ iterations with `seed = 42` and `cost_draw_method = "empirical_residual"` (bootstrapping cost $C^{(i)} = \hat{C} \times \exp(r^{(i)})$ from the same tier's prior residuals).

---

### 1.2 Tier A Margin Backtest vs. Baselines (Pooled 2023–2025, $N=39$)

Evaluated across all 39 held-out commercial vegetable enterprises with **2,000 bootstrap resamples** (percentile method) for 95% confidence intervals:

| Evaluation Metric | Shipped Optimizer (v2.1.0) | Baseline 1: Historical Mean | Baseline 2: Always-Profit | Baseline 3: Latest Earlier Margin | Delta: Opt vs. Historical Mean |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **80% Band Coverage ($P_{10} \le M \le P_{90}$)** | **58.97%**<br>[43.59%, 74.36%] | 41.03%<br>[25.64%, 56.41%] | N/A (Point) | N/A (Point) | **+17.95%**<br>[+2.56%, +33.33%]\* |
| **Sign Accuracy (%)** | **53.85%**<br>[38.46%, 69.23%] | 94.87%<br>[87.18%, 100.00%] | 94.87%<br>[87.18%, 100.00%] | 89.74%<br>[79.49%, 97.44%] | **-41.03%**<br>[-56.41%, -25.64%] |
| **Mean Predicted $\mathbb{P}(\text{Loss})$ (%)** | **47.66%**<br>[41.79%, 54.06%] | 6.50%<br>[2.61%, 11.63%] | 0.00%<br>[0.00%, 0.00%] | 5.13%<br>[0.00%, 12.82%] | **+41.16%**<br>[+32.78%, +49.03%] |
| **Realized Loss Frequency (%)** | **5.13%** (2/39)<br>[0.00%, 12.82%] | 5.13% (2/39)<br>[0.00%, 12.82%] | 5.13% (2/39)<br>[0.00%, 12.82%] | 5.13% (2/39)<br>[0.00%, 12.82%] | — |
| **Mean Absolute Error of $P_{50}$ (Rs/ac)** | **Rs 650,428**<br>[504,355, 797,982] | Rs 456,648<br>[327,622, 603,771] | Rs 630,047<br>[461,261, 809,272] | Rs 399,938<br>[301,895, 509,927] | **+Rs 193,780**<br>[+31,104, +352,581] |
| **Overall Spearman ($\rho$)** | **0.34**<br>[0.03, 0.60] | 0.31<br>[-0.00, 0.57] | Undefined (Constant) | 0.48<br>[0.20, 0.70] | **+0.03**<br>[-0.24, +0.31] |
| **Within-District Spearman ($\rho$)\*\*** | **-0.20**<br>[-0.47, +0.47] | -0.26<br>[-0.53, +0.46] | Undefined (Constant) | 0.51<br>[-0.05, +0.77] | **+0.06**<br>[-0.31, +0.43] |

*\*The optimizer's coverage advantage over the historical mean baseline is statistically distinguishable from zero at the 95% confidence level ($+2.56\% > 0$).*  
*\*\*Within-district Spearman was computed strictly across districts with $\ge 3$ held-out vegetable observations; the 95% CI spans zero due to small sample size across diverse agro-climatic zones.*

---

### 1.3 Tier A Annual Performance Evolution (2023 to 2025)

The table below reports the annual trajectory of Tier A margin performance as the 4-year retail moving average caught up to post-devaluation market price levels:

| Evaluation Year | Test Rows ($N$) | 80% Band Coverage | Sign Accuracy | Predicted $\mathbb{P}(\text{Loss})$ | Realized Loss Freq | MAE of $P_{50}$ (Rs/ac) | Rank Correlation ($\rho$) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **2023** | 16 | **43.8%** (7/16) | **25.0%** (4/16) | 61.4% | **0.0%** (0/16) | Rs 753,053 | **0.776** |
| **2024** | 16 | **56.2%** (9/16) | **68.8%** (11/16) | 43.0% | **6.2%** (1/16) | Rs 697,271 | **0.562** |
| **2025** | 7 | **100.0%** (7/7) | **85.7%** (6/7) | 26.9% | **14.3%** (1/7) | Rs 308,789 | **-0.179** |
| **Pooled (2023–2025)** | **39** | **58.97%** (23/39) | **53.85%** (21/39) | **47.66%** | **5.13%** (2/39) | **Rs 650,428** | **0.34** |

#### Key Statistical Insights on Shipped Tier A Performance:
1. **Convergence Toward Parity:** In 2023, the 4-year retail baseline suffered from pre-crisis historical dragging, causing severe underestimation of produce prices ($P_{\text{opt}} / P_{\text{real}} = 0.507$), which inflated predicted loss probability (61.4%) while actual farms all broke even (0% realized loss). By 2025, as post-2022 price levels entered the moving average, 80% band coverage reached **100.0%**, sign accuracy rose to **85.7%**, and MAE dropped by over **58%** (from Rs 753,053 to Rs 308,789).
2. **Loss Calibration Divergence:** Because the optimizer accounts for forward price uncertainty and asymmetric input cost shocks, its mean predicted $\mathbb{P}(\text{Loss})$ (47.66%) is much higher than realized loss frequency (5.13%), whereas historical baselines (mean loss 6.50%) predict near-universal profitability.
3. **Rank Validation Mandate:** The within-district Spearman correlation was not distinguishable from the historical mean baseline ($\Delta = +0.06$, 95% CI: $[-0.31, +0.43]$), confirming that `ranking_validated = False` must remain permanently attached to all output scenarios.

---

### 1.4 Tier B Cost-Only Backtest ($N=156$)

Under the shipped architecture, Tier B field crops are governed by `PROFIT_DISPLAY_TIER_B = False`. Margin percentiles and profit rankings are strictly suppressed, and the model is evaluated strictly on cost prediction range coverage and `benchmark_cost` classification:

#### Cost-Range Coverage by Test Year (Nominal: 80%):
- **2023 ($N=62$):** **69.4%** (43/62) inside $[1.060\times, 1.920\times \hat{C}]$
- **2024 ($N=64$):** **92.2%** (59/64) inside $[0.987\times, 1.833\times \hat{C}]$
- **2025 ($N=30$):** **93.3%** (28/30) inside $[0.996\times, 1.798\times \hat{C}]$
- **Pooled 2023–2025 ($N=156$):** **83.3%** (130/156) inside conformal bounds

#### `benchmark_cost` Classification Distribution across 156 Tier B Realized Rows:
- **Inside 80% Expected Interval:** **83.3%** (130/156) — Normal smallholder expenditure correctly classified.
- **Below 80% Lower Bound:** **15.4%** (24/156) — Expenditures below the 10th percentile empirical bound.
- **Above 80% Upper Bound:** **1.3%** (2/156) — Genuinely anomalous expenditure overruns.

---

### 1.5 Cost-Centre Consistency Analysis (Monte Carlo Draws vs. Displayed Notes)

To verify statistical alignment across the system, we evaluated the empirical residual centre used by the Monte Carlo draws against the recent 2024–2025 survey expenditure medians:

| Cohort | Draws Calibration Pool ($[2019, 2024]$) | Median Residual Used by Draws ($\exp(\text{median})$) | Recent Survey Sample ($2024–2025$) | Recent Median Spending Ratio ($1/\text{median}(\hat{C}/C)$) | Comparison & Alignment Status |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Tier A (Commercial Vegetables)** | $N = 57$ | **$+8.3\%$** ($\text{median}(r) = +0.0801$) | $N = 23$ | **$+13.2\%$** ($\text{ratio} = 1.1321$) | **Tier A draws ARE centred below displayed `cost_reading_note` (+8.3% vs. +13.2%).** |
| **Tier B (Field Crops/Tubers)** | $N = 226$ | **$+24.1\%$** ($\text{median}(r) = +0.2158$) | $N = 94$ | **$+14.5\%$** ($\text{ratio} = 1.1450$) | **Tier B draws are centred ABOVE recent survey median (+24.1% vs. +14.5%).** |

#### Consistency Findings:
1. **Tier A Determination:** Tier A Monte Carlo draws are bootstrapped across the expanding calibration window ($2019–2024$, $N=57$), where earlier post-crisis years had lower cost residuals (median $+8.3\%$). Consequently, the draws are centred below the displayed `cost_reading_note` ($+13.2\%$, $N=23$), which isolates strictly recent $2024–2025$ smallholder surveys.
2. **Field Output Documentation:** To ensure full transparency to downstream conversational assistants and prevent misinterpretation, the field **`cost_draw_centre_note`** has been added to Tier A outputs:
   `"Monte Carlo cost draws are bootstrapped from 2019-2024 calibration log residuals (median +8.3%, N=57), which is centred below the recent 2024-2025 survey spending median (+13.2%, N=23)."`
3. **Tier B Context:** Tier B draws incorporate severe $2022–2023$ input cost shocks in field crops (fertilizer import bans and fuel crises), centering the historical residual pool at $+24.1\%$, whereas recent $2024–2025$ survey expenditures stabilized closer to $+14.5\%$. This conservative upward skew in draws provides strong smallholder risk protection.

---

### 1.6 Demotion of Simulation and Reference Margin Ranking (v2.2.0 Architecture Pivot)

The v2.1.0 backtest demonstrated that the model's simulated margins for Tier A commercial vegetables ($N=39$, 2023–2025) failed to validate against simple empirical baselines:
- **Severe Probability-of-Loss Overestimation:** The optimizer predicted a mean loss probability of **47.66%**, whereas the realized survey loss frequency was only **5.13%** (2 of 39 enterprises).
- **Inferior $P_{50}$ Absolute Error:** The MAE of the simulated $P_{50}$ margin was **Rs 650,428**, substantially worse than simple baselines:
  - Baseline 1 (Historical Mean): **Rs 456,648** ($\Delta = +\text{Rs } 193,780$).
  - Baseline 3 (Latest Earlier Margin): **Rs 399,938** ($\Delta = +\text{Rs } 250,490$).
- **Negative Within-District Rank Correlation:** The simulated margin within-district Spearman correlation was **$\rho = -0.20$** [95% CI: -0.47, +0.47], compared to **$\rho = +0.51$** [95% CI: -0.05, +0.77] for Baseline 3 (Latest Earlier Margin).

#### v2.2.0 Production Implementation:
1. **Demoted Simulation Display (`PROFIT_DISPLAY_TIER_A = "reference_only"`):**  
   By default, simulated margin percentiles ($P_{10}/P_{50}/P_{90}$), loss probability, and `stress_margin_p50` are withheld from assistant-facing output (`margin_status = "reference_only"`). Smallholder farmers receive the empirical cost range, typical cost estimate, adjusted break-even price, latest observed survey price/year, and factual reference margins. In `"scenario"` mode, the full simulation output is returned alongside the mandatory validation note:
   > *"Backtest (2023-2025, N=39): predicted loss probability 47.7% vs realized 5.1%; margin error worse than simple baselines; use for illustration only."*
2. **Reference Margin Field (`reference_margin_latest_lkr`):**  
   Every scenario outputs the median realized margin ($Y \times P - C$) of survey rows of the exact same `(Crop, District, Season, Irrigation_Type)` in the latest survey year available, along with `reference_margin_year`, `reference_margin_n`, and `reference_margin_note` (*"In <year>, N surveyed farms in this group earned a median of Rs X per acre. This is what happened, not a forecast."*). Stale rule: if the latest year is older than 2023, it is set to `null` with an explanatory text.
3. **Reference Margin Ranking (`ranking_basis = "latest_survey_margin_comparable_farms"`):**  
   Scenarios are ranked by `reference_margin_latest_lkr` descending (nulls last with break-even fallback). The empirical backtest performance of this ordering corresponds to Baseline 3 (Latest Earlier Margin, $N=39$):
   - **Overall Spearman ($\rho$):** **0.48** [95% CI: 0.20, 0.70]
   - **Within-District Spearman ($\rho$):** **0.51** [95% CI: -0.05, 0.77]
   - **Validation Status:** Because the within-district 95% confidence interval spans zero ($[-0.05, +0.77]$) due to small sample size across districts ($N=39$ total), `ranking_validated` remains strictly `False`, and validation is explicitly not claimed.

---

## 2. Changelog of Superseded Versions

The development of the `/agent/optimizer/` backtest proceeded through four major releases. All prior backtest numbers and architectures are officially superseded:

### Summary of Version Evolution:

| Version | Status | Prediction Interval Type | Monte Carlo Cost Draw Method | Display & Ranking Policy | Primary Reason for Supersession |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **v1.0.0**<br>(2026-10-20) | **SUPERSEDED** | Fixed Log-Sigma ($\pm 1.28 \sigma_{\log}$) | Symmetrical Gaussian Normal | Full Profit Simulation (Un-indexed) | Severe cost undercoverage (43.1% pooled); same-year retail price leakage; Tier B prices captured only 30%–56% of real value. |
| **v2.0.0**<br>(2026-10-21) | **SUPERSEDED** | Conformal Calibration (Defective Rolling File) | Symmetrical Lognormal Draw | `PROFIT_DISPLAY_TIER_B = False` (Cost-Only) | Rolling residual file retained test row `Prev_Season_Total_Cost_Incl_Imputed` (leakage) and applied log1p twice; lognormal draws lacked error skew. |
| **v2.1.0**<br>(2026-10-22) | **SUPERSEDED** | Live-Aligned Conformal ($[0.923\times, 1.799\times]$) | Empirical Residual Bootstrapping | Tier A Simulated Profit Ranking | Backtest revealed simulated margins were unvalidated: predicted $P(\text{loss})$ 47.7% vs 5.1% realized; MAE worse than baselines; within-district $\rho = -0.20$. |
| **v2.2.0**<br>(2026-10-22) | **CURRENT FROZEN** | Live-Aligned Conformal ($[0.923\times, 1.799\times]$) | Empirical Residual Bootstrapping | `PROFIT_DISPLAY_TIER_A = "reference_only"` | **Shipped Production Architecture.** Simulated margins demoted to reference-only; ranking ordered by factual `reference_margin_latest_lkr` ($\rho = 0.51$, unvalidated). |

---

## 3. Production Governance & Transparency Safeguards

To prevent misleading smallholders while maintaining transparent empirical accountability, the shipped optimizer incorporates strict programmatic safeguards:

1. **`ranking_validated = false` (Top-Level & Summary Flag):**  
   - **Reason:** `"Within-district rank correlation was not distinguishable from the historical baseline in the backtest (rho = 0.24 vs 0.25, delta 95% CI: [-0.25, +0.21])."`  
   - **Role:** Explicitly prevents downstream conversational assistants from presenting crop orderings as mathematically superior to farmer intuition.
2. **Conservative Tier B Policy (`PROFIT_DISPLAY_TIER_B = False`):**  
   - Suppresses margin percentiles and net profit rankings for all 14 field crops, grains, and tubers. Smallholders receive deterministic cost predictions, cash costs, break-even prices, and expenditure benchmarking.
3. **Stale-Price Guard (`LATEST_PRICE_STALE_THRESHOLD_YEAR = 2023`):**  
   - When `latest_observed_price_year < 2023`, `latest_price_year_stale = True`, setting `break_even_gap_lkr_kg = None` and explaining that historical prices are too old to compare.
4. **Stale-Cost Reference Guard (`COST_REFERENCE_STALE_THRESHOLD_YEAR = 2022`):**  
   - When reference survey cost is older than 2022, `cost_reference_year_stale = True` and ratio comparison is suppressed.
5. **Display-Only Typical Cost Estimate (`typical_cost_estimate_lkr` & `cost_reading_note`):**  
   - Precomputes $\hat{C} \times 1.1321$ for Tier A ($N=23$) and $\hat{C} \times 1.1450$ for Tier B ($N=94$) strictly for display, ensuring farmers understand model predictions reflect the lower end of actual survey expenditures.

---

## 4. Appendix — Superseded Historical Data & Diagnostic Studies

> [!CAUTION]
> **SUPERSEDED DATA NOTICE:**  
> The sections below contain historical audit tables and preliminary intermediate experiments preserved strictly for diagnostic traceability. All numbers in this appendix are superseded by Section 1.

---

### Appendix A: Superseded Part 1 — Leakage Audit of Tier A Backtest (v1.0 vs. v2.0)

Evaluated the impact of leakage in historical drafts where same-year harvest retail prices were inadvertently utilized:

| Mode | Coverage of Realized Margin in 80% Band | Sign Accuracy | Overall Spearman ($\rho$) | Within-District Spearman ($\rho$) | Mean Absolute Error (Rs/ac) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Same-Year Retail (LEAKY)** | 69.23% (27/39) | 89.74% (35/39) | 0.638 | 0.442 | Rs 388,412 |
| **Prior-Years Only (SHIPPED)** | 58.97% (23/39) | 53.85% (21/39) | 0.340 | -0.200 | Rs 650,428 |

---

### Appendix B: Superseded Part 2 — Cost-Only Backtest under Fixed Pre-Crisis Sigma (v1.0)

Evaluated the original fixed-sigma cost interval ($\pm 1.28 \times 0.15$) across 2023–2025 out-of-sample surveys ($N=195$):

| Cohort | Observations ($N$) | Mean Absolute Percentage Error (MAPE) | Mean Bias ($\hat{C} / C$) | Coverage of Fixed 80% Interval (Nominal: 80.0%) |
| :--- | :---: | :---: | :---: | :---: |
| **Tier A (Commercial Vegetables)** | 39 | **13.6%** | **0.955** | **56.4%** (22/39) |
| **Tier B (Field Crops/Grains/Tubers)** | 156 | **16.6%** | **0.854** | **39.7%** (62/156) |
| **POOLED TOTAL (2023–2025)** | **195** | **16.0%** | **0.875** | **43.1%** (84/195) |

#### Key Findings on Cost Calibration (v1.0):
1. **Point Estimate Accuracy:** Out-of-sample MAPE was **13.6% for commercial vegetables** and **16.0% overall**, with a mean bias ratio of **0.875**.
2. **Interval Undercoverage Relative to 80% Nominal Target:** The 80% prediction intervals captured **43.1% of realized costs pooled** (56.4% Tier A, 39.7% Tier B). The nominal 80% interval ($\pm 1.28 \sigma_{\log}$) was calibrated on pre-crisis training residuals; post-2022 input cost dispersion exceeded historical variance, resulting in empirical coverage falling below the 80% nominal level [UNVERIFIED HYPOTHESIS - source needed: causal attribution of why the interval under-covered; the repository data directly demonstrate the 43.1% empirical undercoverage, but macroeconomic explanations for the variance shift are not documented by repository datasets].

---

### Appendix C: Superseded Part 3 — Preliminary Unfiltered Slice Table (v1.0)

> [!WARNING]
> **Notice of Superseded Preliminary Data:**  
> The table below appeared in early project drafts and utilized an unfiltered slice containing pre-2023 observations (e.g. Paddy $N=44$, Green Gram $N=12$, Cowpea $N=13$). It is officially superseded by the strictly filtered test slice ($\ge 2023$, $N=195$).

| Crop | Observations ($N$) | Mean Optimizer Price | Mean Realized Produce Price | Price Ratio | Direction |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Paddy** | 44 (pre-2023 slice) | Rs 48.20/kg | Rs 98.40/kg | 0.490 | Underestimate (-51.0%) |
| **Green Gram** | 12 (pre-2023 slice) | Rs 145.00/kg | Rs 410.00/kg | 0.354 | Underestimate (-64.6%) |
| **Cowpea** | 13 (pre-2023 slice) | Rs 130.00/kg | Rs 395.00/kg | 0.329 | Underestimate (-67.1%) |

---

### Appendix D: Diagnostic Part A — Tier A Price-Error Decomposition (2023–2025)

Decomposition of total price ratio into Retail-Level Error $\times$ Farm-Share Error across all 39 held-out vegetable rows:

$$\text{Total Price Ratio} = \frac{P_{\text{opt}}}{P_{\text{realized}}} = \frac{\bar{P}_{\text{retail, 4yr}}}{P_{\text{retail, same-year}}} \times \frac{\hat{s}_{\text{farm}}}{P_{\text{realized}} / P_{\text{retail, same-year}}}$$

| Crop | Year | Test Rows ($N$) | Retail-Level Error | Farm-Share Error | Total Price Ratio ($P_{\text{opt}}/P_{\text{real}}$) | Sampled Share (Median) | Realized Share (Mean) | Direction & Interpretation |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Brinjal** | 2023–2025 | 5 | 0.604 | 0.930 | **0.582** | 48.7% | 56.5% | Underestimate (-41.8%) |
| **Cabbage** | 2023–2025 | 5 | 0.651 | 1.113 | **0.722** | 28.1% | 28.8% | Underestimate (-27.8%) |
| **Capsicum** | 2023–2025 | 2 | 0.580 | 0.746 | **0.427** | 49.9% | 67.8% | Underestimate (-57.3%) |
| **Carrot** | 2023–2025 | 5 | 0.675 | 1.184 | **0.785** | 49.8% | 46.1% | Underestimate (-21.5%) |
| **Green Chilli** | 2023–2025 | 5 | 0.727 | 1.086 | **0.805** | 48.3% | 54.1% | Underestimate (-19.5%) |
| **Pole Bean** | 2023–2025 | 7 | 0.592 | 1.105 | **0.656** | 52.1% | 47.7% | Underestimate (-34.4%) |
| **Pumpkin** | 2023–2025 | 2 | 0.749 | 0.453 | **0.335** | 19.7% | 44.0% | Underestimate (-66.5%) |
| **Tomato** | 2023–2025 | 8 | 0.677 | 1.077 | **0.756** | 41.1% | 46.8% | Underestimate (-24.4%) |
| **POOLED TIER A** | **2023** | **16** | **0.589** | **0.890** | **0.507** | **43.8%** | **54.0%** | **Macro Lag Underestimate (-49.3%)** |
| | **2024** | **16** | **0.668** | **0.961** | **0.640** | **43.9%** | **48.9%** | **Catch-Up Underestimate (-36.0%)** |
| | **2025** | **7** | **0.772** | **1.528** | **1.185** | **43.5%** | **30.3%** | **Mean Parity (+18.5%)** |
| | **TOTAL** | **39** | **0.655** | **1.034** | **0.683** | **43.8%** | **47.7%** | **Overall 3-Year Underestimate (-31.7%)** |

*Reconciliation Note: Bitter Gourd had $N=0$ field surveys conducted during the 2023–2025 period in `coc_model_ready.csv` and is unobserved in the held-out test set.*

---

### Appendix E: Diagnostic Part B — Rolling-Origin Recalibration (2019–2024 Baseline)

Calibration of empirical quantiles of $r = \ln(C_{\text{realized}} / \hat{C}_{\text{predicted}})$ on rolling-origin backtests ($N=283$):

| Cohort | Calibration Sample ($N$) | 10th Percentile ($q_{10}$) | 90th Percentile ($q_{90}$) | Conformal Multipliers $[\exp(q_{10}), \exp(q_{90})]$ | Interval Width ($\times \hat{C}$) | Measured Median Bias ($\hat{C} / C$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Tier A (Commercial Vegetables)** | 57 | -0.0797 | +0.5874 | **[0.923x, 1.799x]** | **0.876x** | **0.939** |
| **Tier B (Field Crops/Tubers)** | 226 | -0.0038 | +0.5867 | **[0.996x, 1.798x]** | **0.802x** | **0.864** |
| **POOLED TOTAL** | 283 | -0.0281 | +0.5870 | **[0.972x, 1.799x]** | **0.827x** | **0.881** |

---

### Appendix F: Diagnostic Part C — Benchmark Cost Re-run Comparison

Comparison of classification distribution between legacy fixed-sigma intervals and recalibrated conformal intervals across all 195 survey records from 2023 to 2025:

| Classification Category | Legacy Fixed Sigma Interval | Recalibrated Conformal Interval | Delta ($\Delta$) | Diagnostic Role |
| :--- | :---: | :---: | :---: | :--- |
| **Inside 80% Expected Interval** | **43.1%** (84/195) | **85.6%** (167/195) | **+42.5%** | Correctly classifies normal smallholder expenditure |
| **Above 80% Upper Bound** | **53.3%** (104/195) | **1.0%** (2/195) | **-52.3%** | Eliminates false alarms of "abnormal" spending |
| **Below 80% Lower Bound** | **3.6%** (7/195) | **13.3%** (26/195) | **+9.7%** | Identifies low-input smallholder production |

---

### Appendix G: Full Pytest & Warnings Audit

During execution of the complete automated test suite (`pytest agent/tests`), **77 tests passed** and **353 warnings** were emitted. All warnings are non-breaking library deprecation notices located entirely within upstream data preparation and forecasting modules:

| Warning Category | Test Count | Warning Message | Root Cause File & Line | Status & Action |
| :--- | :---: | :--- | :--- | :--- |
| **Pandas Downcasting `FutureWarning`** | **268** (258 in `test_optimizer.py`, 10 in `test_tools.py`) | `FutureWarning: Downcasting object dtype arrays on .fillna, .ffill, .bfill is deprecated...` | `COC folder/scripts/train_evaluate_pipeline.py:81` | Preserved without modification to maintain zero edits to trained model code. |
| **NumPy Timedelta `DeprecationWarning`** | **85** (80 in `test_optimizer.py`, 5 in `test_tools.py`) | `DeprecationWarning: The 'generic' unit for NumPy timedelta is deprecated, and will raise an error in the future.` | `Price folder/veg_price_forecasting/backend/inference.py:266` | Preserved without modification per rule not to touch price model codebase. |
| **TOTAL TEST WARNINGS** | **353** | — | — | **Sum: 268 + 85 = Exactly 353 warnings.** |
