# Aswenna Cost-Optimization Agent (`/agent/optimizer/`)

> Current configuration note (2026-10-27): `RANKING_VALIDATED` remains false.
> The active reason in `config.py` reports within-district rho 0.24 vs historical
> baseline 0.25 (difference 95% CI [-0.25, +0.21]). Older figures below refer to
> earlier evaluation descriptions and are not a replacement for matching source
> experiments. See [current model status](../../MODEL_STATUS.md).
>
> Benchmark units: `interval_low/high` and `lower_bound_lkr/upper_bound_lkr` are
> LKR/acre. `interval_total_low_lkr/interval_total_high_lkr` are whole-farm amounts.
> `typical_cost_estimate_lkr` remains a farm total; `typical_cost_per_acre_lkr` is
> explicitly per acre. Multi-acre classification now compares per-acre amounts.


The **Aswenna Cost-Optimization Engine** provides deterministic, uncertainty-aware agricultural decision support for Sri Lankan smallholder farmers. It evaluates crop selection, seasonal timing, irrigation regimes, and expenditure benchmarking by coupling the Department of Agriculture (DOA) Cost of Cultivation model, the Central Bank weekly vegetable market price forecasting pipeline, DOA crop calendars, and empirical smallholder survey records.

> [!IMPORTANT]
> **Deterministic Execution Principle:**  
> The optimizer **NEVER calls an LLM**. All scenario generation, price resolution, Monte Carlo uncertainty propagation, and ranking are purely deterministic, reproducible, and grounded strictly in active disk files and trained machine learning pipelines.

---

## 1. Architecture & Module Structure

```
agent/optimizer/
├── __init__.py           # Package exports (optimize_cropping_plan, benchmark_cost, etc.)
├── scenarios.py          # Empirical scenario enumeration (137 combos), irrigation levers, candidate sets
├── monte_carlo.py        # Vectorized N=5000 Monte Carlo uncertainty simulation (seed=42)
├── benchmark.py          # Smallholder expenditure benchmarking (benchmark_cost) against 80% interval
├── seasonality.py        # Harvest-month price seasonality for 9 Tier A crops (historical_seasonality)
├── optimizer.py          # Core scenario evaluation, Tier A/B price mapping, ranking & lever audit
├── NOTES.md              # Empirical discrepancies, Pumpkin/Cabbage audits, and data gap records
└── README.md             # Theoretical foundations, mathematical assumptions, and API documentation
```

---

## 2. Core Agronomic & Economic Principles

### 2.1 Empirical History Enforcement & Candidate Sets
- The Department of Agriculture Socio Economics and Planning Centre (SEPC) survey dataset ([`coc_model_ready.csv`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/data/processed/coc_model_ready.csv)) contains exactly **137 unique (Crop $\times$ District $\times$ Season $\times$ Irrigation)** combinations observed across 2014–2025.
- **Strict Exclusion Policy:** The optimizer never estimates or extrapolates across unobserved agronomic combinations. If an unobserved combination is requested, the scenario is omitted from ranking and recorded in `skipped_scenarios` with an explicit causal explanation.
- **District Candidate Sets & Suitability Disclaimer:** Given a district, the candidate crop set defaults strictly to crops observed in field surveys for that district. Every district evaluation returns the explicit disclaimer:  
  *"'Not observed' in Department of Agriculture historical surveys does not necessarily mean agronomically 'unsuitable', but reflects survey coverage limitations."*

### 2.2 Irrigation Levers & Dual Regime Comparisons
- **"Unspecified" Irrigation:** Treated as an observational survey category and **never presented as a farmer lever**.
- **Dual Irrigation Levers:** Irrigated vs. Rainfed regimes are compared **only where both were empirically observed** for the same crop, district, and season (exactly 18 combinations in `coc_model_ready.csv`, e.g., Capsicum in Badulla Maha, Green Chilli in Anuradhapura Maha/Yala, Paddy in Kurunegala). Where only one regime was observed, the lever is flagged as not available.

### 2.3 Economic Cost vs. Approximate Cash Cost
- Calls `predict_cost` with `Year_Start = current year` (**2026**), flagging `extrapolated_year = True` (since training data ended in 2025), and reports the configured USD/LKR rate (300.73). Prior-season cost defaults to NaN unless provided. Carries the model's `low_confidence` flag.
- **Dual Cost Accounting:**
  1. **Economic Cost (`Total_Cost_Incl_Imputed`):** Full resource cost including imputed family labor, owned land rental value, and draft power.
  2. **Cash Cost (`Total_Cost_Excl_Imputed`):** Out-of-pocket operational cash required for purchased seeds, agrochemicals, fuel, and hired labor, computed using the crop's empirical median cash-to-economic ratio from `coc_model_ready.csv` (e.g., Red Onion 91.51%, Potato 80.20%, Tomato 58.76%, Green Chilli 51.87%, Kurakkan 39.96%). State both.
- **Empirical Conformal Cost Intervals (80% Level):**
  - Replaces pre-crisis fixed log-sigma intervals with empirical conformal intervals calibrated on rolling-origin backtests ($T \in [2019, 2024]$, $N=283$).
  - Multipliers: **$[0.923\times, 1.799\times]$ for Tier A** and **$[0.996\times, 1.798\times]$ for Tier B**.
  - Includes `cost_bias_note` reporting the measured median $\hat{C}/C$ ratio (**0.939 for Tier A**, **0.864 for Tier B**).

### 2.4 Empirical Yield Sampling & Low Sample Flags
- Yield is sampled directly from the empirical `Average_Yield_kg_ac` observations for the same crop/district/season group.
- Flags **`low_sample: True` if $N < 8$**.
- If a group has no valid yield rows (e.g. Paddy in Mahaweli System H / Yala / Unspecified), profit is marked **`"not computable"`** and never estimated.

### 2.5 Revenue Taxonomy (Tier A vs. Tier B) & Profit Display Policy
- **Tier A (9 Commercial Vegetables):** *Bitter Gourd, Brinjal, Cabbage, Capsicum, Carrot, Green Chilli, Pole Bean, Pumpkin, Tomato*.
  - **`PROFIT_DISPLAY_TIER_A: str = "reference_only"` (Default Policy):** Because the 2023–2025 backtest ($N=39$) showed that model-simulated margins were not validated over simple baselines (predicted loss probability 47.7% vs realized 5.1%; MAE worse than simple historical baselines; within-district rank correlation $\rho = -0.20$), simulated margin percentiles ($P_{10}/P_{50}/P_{90}$), loss probability, and `stress_margin_p50` are withheld by default (`margin_status = "reference_only"`). Smallholder farmers receive empirical cost ranges, typical cost estimates, adjusted break-even prices, latest observed farm-gate survey prices, and factual reference margins (`reference_margin_*`).
  - **`"scenario"` Display Mode:** When `profit_display_tier_a = "scenario"` is selected, full simulation percentiles are returned alongside the mandatory validation note:
    > *"Backtest (2023-2025, N=39): predicted loss probability 47.7% vs realized 5.1%; margin error worse than simple baselines; use for illustration only."*
  - **Reference Margin (No Model):** For every scenario, the engine computes `reference_margin_latest_lkr`: the median realized margin ($Y \times P - C$) of survey rows of the exact same `(Crop, District, Season, Irrigation_Type)` in the latest survey year available, along with `reference_margin_year`, `reference_margin_n`, and `reference_margin_note` (*"In <year>, N surveyed farms in this group earned a median of Rs X per acre after counting family labour and own land at estimated value (economic cost). This is what happened, not a forecast."*). Stale rule: if the latest year is older than 2023, it is set to `null` with explanatory text.
  - Price & Farm-Share: Retail price is drawn from `forecast_price` (horizon $h \in \{1, 4, 8, 12\}$) or multi-year seasonal averages. Farm share is sampled from empirical records in `profit_engine/joined_cost_price.csv` (flags `low_sample_farm_share` if $N < 10$). Flags `stale_price: True` for forecasts with past target dates.
- **Tier B (All Other Field Crops, Grains, Tubers):** *Big Onion, Red Onion, Potato, Cowpea, Green Gram, Black Gram, Gingelly, Groundnut, Kurakkan, Maize, Manioc, Paddy, Soybean, Sweet Potato*.
  - **`PROFIT_DISPLAY_TIER_B: bool = False` (Default Policy):** Because Tier B crops lack forward retail forecasting pipelines and exhibit high price variance across historical survey records, the default setting suppresses gross margin simulation (`margin_status = "cost_only"`). When `cost_only`, all gross margin percentiles and expected margins are set to `None`, directing smallholders to rely on deterministic cost predictions, cost benchmarking, and break-even price analysis rather than speculative net margins.
  - If `PROFIT_DISPLAY_TIER_B = True` is enabled in `config.py`, gross margin is simulated using the median `Price_of_Produce` from the **most recent 3 survey years** ($\ge 2023$) for that crop and district, setting `revenue_basis = "historical_farm_gate_median"`.
  - Flags `low_sample` if $N < 8$, and flags **`fewer_than_3_years_data: True`** when survey history covers fewer than 3 unique years.
  - Recency Guard: Flags **`price_year_stale = True`** and sets `margin_status = "not computable"` when the latest survey price year is before 2023.

### 2.6 Calendar Windows & Maturity Data
- **Green Chilli:** Links official calendar windows (Maha: Oct W3–Nov W1 planting, Dec W3–Jan W4 harvest; Yala: Apr W1–Apr W3 planting, May W4–Jun W4 harvest) with recommended varieties (*M.I 2, K.A 2, M.I. Green, Galkiriyagama Selection, I Veraniya 01, M.I.C.H -3*) and maturity intervals (green pods: 8–10 weeks; dry pods: 14–16 weeks).
- **All Other Crops:** Strictly returns **`"NO_CALENDAR: planting timing not supported"`**.

### 2.7 Ranking Validation Policy & Reference Margin Basis
- **`ranking_validated = false`:** Output carries this flag at the top level and in `summary`.
- **Reference-Year Comparability:** When ranking, scenarios are grouped strictly where `reference_margin_year` values are equal or differ by at most 1 ($|y_1 - y_2| \le 1$). Scenarios outside the most common year window are partitioned into `not_rankable` with reason `"reference years differ"`. The engine reports `reference_years_used` (e.g. `[2024, 2025]` or `[2024]`) in the top-level output and summary.
- **Low-Sample Filter:** Scenarios with `reference_margin_n < 3` (`REFERENCE_MARGIN_MIN_SAMPLE_SIZE = 3` in `config.py`) are flagged with `reference_margin_low_sample = True` and placed into `not_rankable` with reason `"low reference sample"`, while preserving their `reference_margin_*` fields.
- **Separate Lists (`ranked` and `not_rankable`):** Output returns `ranked` (ordered strictly by `reference_margin_latest_lkr` descending, setting `ranking_basis = "latest_survey_margin_comparable_farms"`) and `not_rankable` as separate arrays. Scenarios with no reference margin appear only in `not_rankable` (with reason `"no reference margin"`) and keep their predicted cost and break-even fields. The break-even fallback has been completely removed from ranking.
- **Active Ranking Validation Status:** `config.py` keeps `RANKING_VALIDATED = False`: within-district rank correlation was not distinguishable from the historical baseline (rho 0.24 vs 0.25; difference 95% CI [-0.25, +0.21]). Earlier reported correlations belong to separate evaluation descriptions and must not be presented as current validation.
- **`backtest_caveat`:** Every Tier A scenario outputs the measured price ratio statistics from the 2023–2025 backtest decomposition (retail error, farm-share error, and total price ratio) to prevent misleading farmers during macroeconomic volatility.

---

### 2.8 Precomputed Assistant Display Fields (Zero-Computation Principle)
Downstream conversational LLMs must never compute mental arithmetic or perform unit conversions on the fly. The optimizer precalculates every required derived metric:
- **`typical_cost_underestimate_pct` & `typical_cost_underestimate_n`:** Computed directly from the **2024–2025 median predicted/realized cost ratio per tier** using live-aligned out-of-sample models (`deep_audit_rows.csv`, with `Prev_Season_Total_Cost_Incl_Imputed = None`):
  $$\text{typical\_cost\_underestimate\_pct} = \left(1.0 - \text{median}\left(\frac{\hat{C}}{C}\right)\right) \times 100$$
  - **Tier A:** **`11.7%`** underestimate (median ratio $0.8833$, **$N=23$**).
  - **Tier B:** **`12.7%`** underestimate (median ratio $0.8733$, **$N=94$**).
  - **Pooled:** **`12.5%`** underestimate (median ratio $0.8752$, **$N=117$**).
  - The historical out-of-sample median ratio across 2023–2025 is preserved as **`cost_bias_note`** (**`0.939` for Tier A**, **`0.864` for Tier B**, **`0.881` pooled**) for reference.
- **Farmer-Facing Realized Cost Fields (`realized_cost_higher_than_predicted_pct` & `realized_cost_note`):**
  $$\text{realized\_cost\_higher\_than\_predicted\_pct} = \left(\frac{1.0}{\text{median}(\hat{C}/C)} - 1.0\right) \times 100$$
  - **Tier A:** **`13.2%`** higher ($N=23$), with note: `"In 2024-2025 surveys, actual costs were typically 13.2% higher than predicted (N=23)."`
  - **Tier B:** **`14.5%`** higher ($N=94$), with note: `"In 2024-2025 surveys, actual costs were typically 14.5% higher than predicted (N=94)."`
  - **Pooled:** **`14.3%`** higher ($N=117$), with note: `"In 2024-2025 surveys, actual costs were typically 14.3% higher than predicted (N=117)."`
- **`interval_coverage_note` (Deterministic Reliability Note):** Stored deterministic text built from rolling-origin backtest tables listing strictly out-of-sample per-year coverages that used earlier years only:
  - **Tier A:** 50.0% in 2023 ($N=16$), 100.0% in 2024 ($N=16$), and 100.0% in 2025 ($N=7$). Pooled 2023–2025 coverage (84.6%, $N=39$) is partly in-sample.
  - **Tier B:** 69.4% in 2023 ($N=62$), 92.2% in 2024 ($N=64$), and 93.3% in 2025 ($N=30$). Pooled 2023–2025 coverage (85.9%, $N=156$) is partly in-sample.
  - **Pooled:** 65.4% in 2023 ($N=78$), 92.5% in 2024 ($N=80$), and 94.6% in 2025 ($N=37$). Pooled 2023–2025 coverage (85.6%, $N=195$) is partly in-sample.
  - Explicitly states that the prediction band is wide ($[0.923\times \text{ to } 1.799\times]$ for Tier A, $[0.996\times \text{ to } 1.798\times]$ for Tier B) and that coverage varied by year.
- **`interval_low` and `interval_high` (Rupees/acre):** Concrete rupee values for the 80% conformal prediction interval:
  $$\text{interval\_low} = \hat{C} \times \text{interval\_multiplier\_low}, \quad \text{interval\_high} = \hat{C} \times \text{interval\_multiplier\_high}$$
- **Stale-Price Guard on Break-Even Comparisons (`LATEST_PRICE_STALE_THRESHOLD_YEAR = 2023`):**
  - When `latest_observed_price_year < 2023`, the flag **`latest_price_year_stale = True`** is set on the scenario and within `flags`.
  - In this case, **`break_even_gap_lkr_kg = None`**, and `break_even_gap_explanation` is replaced with:  
    `"Latest survey price is from <year> and is too old to compare."`
  - When `latest_price_year_stale = False` ($\ge 2023$), `break_even_gap_lkr_kg` evaluates $\text{break\_even\_price} - \text{latest\_observed\_price}$ with an actionable advisory message.
- **Display-Only Typical Cost Estimate (`typical_cost_estimate_lkr` & `cost_reading_note`):**
  $$\text{typical\_cost\_estimate\_lkr} = \hat{C} \times \frac{1}{\text{median}(\hat{C}/C)_{2024-2025}}$$
  - **Tier A ($N=23$):** Multiplier **`1.1321`** ($13.2\%$ higher than model point prediction).
  - **Tier B ($N=94$):** Multiplier **`1.1450`** ($14.5\%$ higher than model point prediction).
  - **Pooled ($N=117$):** Multiplier **`1.1426`** ($14.3\%$ higher than model point prediction).
  - **`cost_reading_note`:** Deterministic advisory note: `"The model estimate is usually close to the lower end of what farms actually spent (in the 2024-2025 surveys, realized cost was typically X% higher, N=...)"`.
  - Point predictions and model parameters remain unaltered.
- **Cost Draw Centre Note (`cost_draw_centre_note`):**
  - Text note on Tier A scenarios documenting the empirical center used by Monte Carlo cost draws relative to the displayed `cost_reading_note`:
    `"Monte Carlo cost draws are bootstrapped from 2019-2024 calibration log residuals (median +8.3%, N=57), which is centred below the recent 2024-2025 survey spending median (+13.2%, N=23)."`
- **Adjusted Break-Even Farm-Gate Price (`break_even_price_adjusted_lkr_kg` & `break_even_gap_adjusted_lkr_kg`):**
  $$\text{break\_even\_price\_adjusted\_lkr\_kg} = \frac{\text{typical\_cost\_estimate\_lkr}}{\text{median group yield} \times \text{area\_acres}}$$
  $$\text{break\_even\_gap\_adjusted\_lkr\_kg} = \text{break\_even\_price\_adjusted\_lkr\_kg} - \text{latest\_observed\_farm\_gate\_price}$$
  - Equipped with the identical stale-price guard: when `latest_observed_price_year < 2023`, `break_even_gap_adjusted_lkr_kg = None` and `break_even_gap_adjusted_explanation` states that the latest survey price is too old to compare.
- **Stale-Cost Reference Guard (`COST_REFERENCE_STALE_THRESHOLD_YEAR = 2022`):**
  - Every scenario matches the latest field survey economic cost for that `(Crop, District, Season, Irrigation_Type)`.
  - When `cost_reference_year < 2022`, the flag **`cost_reference_year_stale = True`** is set on the scenario and within `flags`.
  - In this case, **`cost_ratio_to_reference = None`**, and `cost_ratio_explanation` is replaced with:  
    `"Latest survey cost is from <year> and is too old to compare."`
  - When `cost_reference_year_stale = False` ($\ge 2022$), `cost_ratio_to_reference` evaluates $\hat{C} / \text{cost\_ref\_cost}$ to benchmark against recent actual survey costs.

### 2.9 Tier A Farm Share Stress Testing & Low-Evidence Flag
- **Recent Farm Share Median (`farm_share_recent_median`):** For commercial vegetables, retail pass-through dropped post-crisis [UNVERIFIED HYPOTHESIS - source needed: causal attribution of why pass-through changed; repository survey rows directly demonstrate empirical share values, but why pass-through shifted is not established by repository data]. The optimizer computes the median share strictly from recent survey rows (years $\ge 2024$) and simulates **`stress_margin_p50`** using this recent pass-through.
- **Low-Evidence Safeguard (`low_evidence = True`):** Flagged on any Tier A crop with fewer than 3 held-out survey rows in the 2023–2025 backtest (Capsicum $N=2$, Pumpkin $N=2$, Bitter Gourd $N=0$) or fewer than 3 recent survey rows. Prominently prepends `[LOW EVIDENCE]` to the `backtest_caveat` text.

### 2.10 Configuration Levers & Policy Guards
1. **`PROFIT_DISPLAY_TIER_B: bool = False` (`config.py`):**
   - Controls whether gross margin percentiles are displayed for Tier B field crops.
   - **Default: `False` (`margin_status = "cost_only"`).**  
     *Why:* Prevents misleading smallholders with speculative net revenue estimates derived from sparse historical survey medians.
2. **`LATEST_PRICE_STALE_THRESHOLD_YEAR: int = 2023` & `COST_REFERENCE_STALE_THRESHOLD_YEAR: int = 2022` (`config.py`):**
   - Guards against nominal currency distortions from the 2022 economic crisis. Prices before 2023 and costs before 2022 are disqualified from direct nominal difference and ratio calculations.
3. **`USE_RECENT_WINDOW_CALIBRATION: bool = False` (`config.py`):**
   - Controls whether cost intervals are calibrated on the **Expanding Window** from 2019 ($[2019, T-1]$, width $0.876\times$ Tier A / $0.802\times$ Tier B) or the **Rolling 3-Year Window** ($[T-3, T-1]$, width $0.816\times$ Tier A / $0.812\times$ Tier B).
   - **Default: `False` (Expanding Window).**  
     *Why:* Expanding window ensures deep sample support ($N=283$ vs $N=206$ in 2025) and prevents sample instability. In 2023, the 3-year rolling window had only $N=17$ Tier A observations, collapsing coverage to 37.5%. Defaulting to expanding window avoids test-set selection bias (snooping on 2025 results).
4. **`APPLY_COST_BIAS_CORRECTION: bool = False` (`config.py`):**
   - Controls whether point costs and interval bounds are divided by empirical median bias factors (Tier A: $0.939$, Tier B: $0.864$).
   - **Default: `False` (OFF).**  
     *Why:* The ExtraTrees pipeline is a non-linear ensemble; static scalar multiplication distorts relative cost distributions across crops and districts. Furthermore, the conformal 80% interval already absorbs cost underestimation into its asymmetric upper bound ($+79.8\%$ Tier B, $+79.9\%$ Tier A) without modifying point predictions.

---

## 3. Mathematical Uncertainty Model (Monte Carlo Engine)

Gross margin per acre is simulated over $N = 5,000$ iterations with a fixed random seed (`seed = 42`):
$$\text{Margin}^{(i)} = \left(\text{Yield}^{(i)} \times P_{\text{farm}}^{(i)}\right) - C^{(i)}$$

### 3.1 Cost Sampling (`COST_DRAW_METHOD`: Empirical Residual vs. Lognormal)
The SEPC ExtraTrees regression model operates in log-scale. The optimizer supports two Monte Carlo cost draw methods via `COST_DRAW_METHOD` (`config.py`):
1. **`"empirical_residual"` (DEFAULT):**
   $$C^{(i)} = \hat{C} \times \exp\left(r^{(i)}\right), \quad r^{(i)} \sim \text{Choice}\left(\{r_1, \dots, r_N\}\right)$$
   where $r = \ln(C / \hat{C})$ are the out-of-sample log residuals from the expanding calibration window $[2019, 2024]$ for the corresponding crop tier ($N=57$ for Tier A, $N=226$ for Tier B, fixed seed 42).
   - **Methodological Justification:** Grounded strictly in consistency with the observed residual distribution. The empirical log residuals have positive median ($+0.0801$ in Tier A, $+0.2158$ in Tier B) and positive skew extending to $+1.4768$. Direct bootstrapping preserves the true location, variance, and asymmetry of actual survey expenditure surprises without imposing an artificial Gaussian bell curve.
2. **`"lognormal"` (LEGACY):**
   $$\sigma_{\log} = \frac{\ln(U_C) - \ln(L_C)}{2 \times 1.28155}, \quad \ln(C^{(i)}) \sim \mathcal{N}\left(\ln(\hat{C}), \sigma_{\log}^2\right), \quad C^{(i)} = \exp\left(\ln(C^{(i)})\right)$$
   - Symmetrically centers cost draws around $\hat{C}$, failing to capture the upward expenditure skew of recent seasons.

### 3.2 Joint Empirical Sampling (Tier B Field Crops, Grains, Tubers)
Rather than assuming independent yield and produce prices, the engine performs **whole-row bootstrapping** of paired Department of Agriculture survey rows $\left(Y_j, P_j\right)$ within the same `(Crop, District, Season)` group:
$$\left(Y^{(i)}, P_{\text{farm}}^{(i)}\right) \sim \text{Choice}\left(\left\{\left(Y_1, P_1\right), \dots, \left(Y_N, P_N\right)\right\}\right)$$
- **Fallback Rule ($N < 5$):** If the group has fewer than 5 paired survey rows, the engine falls back to pooling across seasons for the same `(Crop, District)`, setting the explicit audit flag `yield_price_fallback_to_crop_district: True`.
- **Recency Guard (`TIER_B_MIN_RECENCY_YEAR = 2023`):** Every Tier B scenario records `price_years_used`. If the most recent survey year is earlier than 2023, the flag `price_year_stale: True` is attached, and gross margin is strictly marked `"not computable"` to prevent distorted nominal pre-crisis prices from distorting smallholder decisions.

### 3.3 Conditional Price Transmission & Yield Sampling (Tier A Commercial Vegetables)
- **Retail Price:** Sampled from Gaussian conformal prediction intervals $P_{\text{retail}}^{(i)} \sim \max(0, \mathcal{N}(\hat{P}, \sigma_P^2))$ for active horizons $h \in \{1, 4, 8, 12\}$, or from the **4-year seasonal mean** (`seasonal_mean_4yr`, 2022–2025) for harvest windows beyond 12 weeks.
- **Farm-Gate Transmission:** Sampled directly from empirical per-row ratios $\rho^{(i)}$ in [`profit_engine/joined_cost_price.csv`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/profit_engine/joined_cost_price.csv):
  $$P_{\text{farm}}^{(i)} = P_{\text{retail}}^{(i)} \times \frac{\rho^{(i)}}{100}, \quad \rho^{(i)} \sim \text{Choice}\left(\{\rho_1, \dots, \rho_m\}\right)$$
- **Yield Pairing Handling:** CBSL weekly retail market bulletins (national terminal retail index) and DOA SEPC smallholder farm surveys originate from separate reporting institutions and operate at disparate temporal and spatial granularities. They cannot be paired at the individual farm-survey level. Consequently, yield is sampled from local group survey rows (with fallback to district if $N < 5$), while retail price and farm share are modeled via conditional transmission.

### 3.4 Preserving Empirical Covariance vs. Cost Decoupling
> [!NOTE]
> **Preserving Empirical Covariance vs. Cost Decoupling:**  
> Produce prices and local harvest yields are **not** modeled as independent random variables. Bootstrapping whole survey rows $(Y_j, P_j)$ for Tier B directly preserves the historical joint distribution and empirical negative covariance between localized harvest volume shocks and farm-gate produce prices (e.g. localized supply gluts depressing harvest-time field prices). Cultivation input expenditures (committed months earlier at planting time) and harvest revenues are combined conditionally given the scenario's macroeconomic inputs (USD/LKR rate, fuel price index, agricultural labor wage).

---

## 4. Unsupported Management Levers

The optimizer explicitly reports the following non-supported levers:
1. **`fertilizer_reduction`:** The regression model uses macroeconomic indicators and does not accept physical fertilizer dosages (kg/ac of Urea, TSP, MOP). Simulating yield or cost shifts from fertilizer dosage alteration is unsupported.
2. **`district_change_for_price`:** Price models are national terminal retail benchmarks and do not model spatial price differentials across production districts.
3. **`planting_week_effects_on_cost`:** Cost models operate on seasonal aggregates (Maha vs. Yala) and do not respond to specific planting weeks.

---

## 5. Python API Usage

### 5.1 Cropping Plan Optimization
```python
from agent.optimizer import optimize_cropping_plan

# Optimize cropping scenarios for Badulla in Maha season
result = optimize_cropping_plan(
    district="Badulla",
    season="Maha",
    area_acres=1.0,
    horizon_weeks=12,
    seed=42
)

# Access candidate set disclaimer and ranking validation flag
print(result["candidate_set"]["suitability_disclaimer"])
print(f"Ranking Validated: {result['ranking_validated']}")
print(f"Reason: {result['ranking_validated_reason']}")

# Inspect top scenario
top = result["ranked_scenarios"][0]
print(f"Rank {top['rank']}: {top['crop']} ({top['irrigation_type']})")
print(f"  Margin Status: {top['margin_status']}")
print(f"  Economic Cost: Rs {top['predicted_cost']['economic_cost']['cost_per_acre_lkr']:,.2f}")
print(f"  Conformal 80% Band: [Rs {top['predicted_cost']['economic_cost']['lower_bound_lkr']:,.2f} - Rs {top['predicted_cost']['economic_cost']['upper_bound_lkr']:,.2f}]")
print(f"  Interval Reliability Note: {top['interval_coverage_note']}")
print(f"  Cost Bias Note: {top['predicted_cost']['economic_cost']['cost_bias_note']}")
print(f"  Typical Cost Underestimate (1 - median): {top['typical_cost_underestimate_pct']}% (N={top['typical_cost_underestimate_n']})")
print(f"  Realized Cost Higher than Predicted: {top['realized_cost_higher_than_predicted_pct']}% (N={top['realized_cost_higher_than_predicted_n']})")
print(f"  Farmer Advisory Note: {top['realized_cost_note']}")
print(f"  Precomputed Rupee Interval: [Rs {top['interval_low']:,.2f} - Rs {top['interval_high']:,.2f}]")
if top["latest_price_year_stale"]:
    print(f"  Break-Even Gap (Stale): {top['break_even_gap_explanation']}")
else:
    print(f"  Break-Even Gap: {top['break_even_gap_lkr_kg']:.2f} LKR/kg ({top['break_even_gap_explanation']})")
if top["cost_reference_year_stale"]:
    print(f"  Cost Reference (Stale): {top['cost_ratio_explanation']}")
else:
    print(f"  Cost Ratio to Reference: {top['cost_ratio_to_reference']:.2f}x ({top['cost_ratio_explanation']})")
if top.get("farm_share_recent_median"):
    print(f"  Recent Farm Share: {top['farm_share_recent_median']*100:.1f}% -> Stress Margin P50: Rs {top['stress_margin_p50']:,.2f}")
if top.get("low_evidence"):
    print("  Low Evidence Warning: True")
print(f"  Cash Cost: Rs {top['predicted_cost']['cash_cost']['cost_per_acre_lkr']:,.2f}")
print(f"  Revenue Basis: {top['revenue']['revenue_basis']}")
if top["margin_status"] != "cost_only" and top["gross_margin"]:
    print(f"  Median Margin: Rs {top['gross_margin']['p50_margin_lkr']:,.2f}")
if top.get("backtest_caveat"):
    print(f"  Backtest Caveat: {top['backtest_caveat']['caveat']}")
```

### 5.2 Harvest-Month Price Seasonality
```python
from agent.optimizer import get_tier_a_price_seasonality

# Get seasonality curves for Tomato
seasonality = get_tier_a_price_seasonality(crop="Tomato")
print(f"Peak Retail Month: {seasonality['peak_retail_month']}")
for m in seasonality["monthly_seasonality"][:3]:
    print(f"  {m['month_name']}: Retail Rs {m['retail_price_mean_lkr_kg']:.2f}, Farm-Gate Rs {m['farm_gate_price_lkr_kg']:.2f}")
```

### 5.3 Farmer Cost Benchmarking
```python
from agent.optimizer import benchmark_cost

# Benchmark reported expenditure of Rs 350,000/ac for Tomato in Badulla Maha
benchmark = benchmark_cost(
    crop="Tomato",
    district="Badulla",
    season="Maha",
    reported_cost=350000.0
)
print(f"Classification: {benchmark['classification']}")  # 'below'
print(f"Advice: {benchmark['advice']}")
```
