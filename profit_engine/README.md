# Aswenna (අස්වැන්න) — Profit & Advisory Engine Documentation
## Scenario Formulations, Yield Scaling & Marketing Channel Comparison

> For full architectural and econometric documentation, see the root [README.md](../README.md).

### Shared cultivation accounting

The unified cost and profit endpoints use `get_crop_cost_profile` and
`resolve_cost_prediction` in `api.py`. Both read crop-level benchmark yields,
cash-to-economic median ratios, and normalized component shares from
`COC folder/data/processed/coc_model_ready.csv`. Metadata exposes those same
profiles. This matches the optimizer's crop-level median-of-ratios convention
for cash accounting; it does not change the optimizer's separate simulation,
calibration, or profit display policies.

Component breakdowns are historical allocations rather than independently
predicted costs. Cost model failures return HTTP 503 instead of substituting a
historical median with a fabricated uncertainty range. Existing `interval_80`
fields still describe the base model cost per acre; yield and acreage scenario
adjustments are not separately calibrated prediction intervals.

Regression checks: `python -m pytest profit_engine/test_cost_consistency.py -q`.

### Price basis and illustrative profit scenarios

The price pipeline produces retail forecasts, not economic centre wholesale
quotes. `POST /api/advisory-predict` accepts an optional positive
`custom_market_price` in LKR/kg. Market-channel revenue uses that quote when
provided; otherwise it uses an explicitly labelled retail proxy. The frontend
provides this input in the results channel comparison.

Responses include `evidence`, price origin/target dates, a stale-target flag,
and price-basis fields. Profit results are illustrative scenarios and channel
recommendations are not validated (`preferred_channel` is null). Historical
collector prices remain crop-level medians unless a buyer offer is supplied.
Legacy retail price fields retain the retail forecast; the selected market
quote is exposed separately as `selling_price_lkr_kg` and
`market_selling_price_lkr_kg`.

Price inference failures return HTTP 503. Synthetic uncertainty ranges and
the handcrafted weekly profit trajectory have been removed. The optimizer's
separate default reference-only/cost-only policies remain in force; this
calculator's scenario arithmetic is not a replacement for validated forecasts.

### Browser plan saving

Journey inputs/progress and cost/profit calculator inputs auto-save locally in
this browser under versioned `aswenna.plan.v1.*` keys. Restoring a journey rebuilds
its calendar plan; calculator results are recalculated when the relevant page
opens. Predictions, market quotes, fuel prices, exact location coordinates, and
API state are not persisted. Explicit calculator URL parameters override saved
values. This is local storage, not account synchronization or a server backup.

The dashboard header offers **Clear saved plans**. It removes only these saved
plan keys and keeps the current session open; future input changes save again.
Blocked storage and invalid saved data do not prevent using the application.

### Optimizer cost benchmarking

Cost estimator results include **Compare Your Cultivation Cost**, backed by
`POST /api/optimizer/benchmark`. Supply `reported_cost` as full economic cost in
LKR/acre, including estimated family labour and owned land. The endpoint rejects
unobserved crop/district/season/irrigation combinations rather than changing the
district. It delegates classification and calibration to the existing optimizer.

Benchmark `interval_low`, `interval_high`, and `lower_bound_lkr`/`upper_bound_lkr`
are per-acre amounts (`interval_unit = LKR/acre`). Whole-farm intervals are
`interval_total_low_lkr`/`interval_total_high_lkr`. The legacy
`typical_cost_estimate_lkr` remains a farm total; `typical_cost_per_acre_lkr` is
explicitly per acre. This corrects the former multi-acre classification bug.
Custom yield and acreage economies are estimator scenario adjustments and are
not applied to the optimizer's base-model benchmark.

---

## 1. Quick Reference: Illustrative Scenario Equations

The harvest share, elasticities, leafy-crop rates, fuel/wear/gate fees, and
handling-loss assumptions are configured scenario values. These equations do
not validate causal savings, yield improvements, or a preferred selling channel.
See [deployed model status](../MODEL_STATUS.md) for uncertainty definitions.

### A. Dual-Tier Yield & Scale Cost Adjustment
$$\text{Cost/ac}(Y, A) = C_{\text{base}} \times \left[ (1 - \alpha) + \alpha \cdot \left(\frac{Y}{Y_{\text{bench}}}\right)^\eta \right] \times \left(\frac{A}{1.0}\right)^\epsilon$$

- $C_{\text{base}}$: ExtraTrees Champion predicted base cost per acre (LKR)
- $\alpha = 0.30$: Variable harvest/handling cost share (Department of Agriculture)
- $1 - \alpha = 0.70$: Fixed pre-harvest area-based cost share
- $\eta = 0.85$: Harvest labor elasticity
- $\epsilon = -0.06$: Farm size scale elasticity
- $Y$: Realized / expected yield (kg/acre)
- $Y_{\text{bench}}$: Historical crop median benchmark yield (kg/acre)
- $A$: Farm acreage

$$\text{Total Cost}_{\text{Economic}} = \text{Cost/ac}(Y, A) \times A$$
$$\text{Cost per kg produced} = \frac{\text{Total Cost}_{\text{Economic}}}{Y \times A}$$

---

### B. Leafy Greens Border Cash Flow
$$\text{Bunches per cycle} = A_{\text{perches}} \times 35.0$$
$$\text{Total Bunches Season} = \text{Bunches per cycle} \times 4$$
$$\text{Gross Revenue}_{\text{Leafy}} = \text{Total Bunches} \times P_{\text{bunch}}$$
$$\text{Input Cost}_{\text{Leafy}} = A_{\text{perches}} \times 800.0\text{ LKR}$$
$$\text{Net Income}_{\text{Leafy}} = \text{Gross Revenue}_{\text{Leafy}} - \text{Input Cost}_{\text{Leafy}}$$
$$\Pi_{\text{Household}} = \Pi_{\text{Main Crop}} + \text{Net Income}_{\text{Leafy}}$$

---

### C. Selling Channel Comparison & Break-Even Logistics
- **Channel A: Sell to Collector at Farm Gate**:
  $$\text{Gross Revenue}_A = Y_{\text{total}} \times P_{\text{farm\_gate}}$$
  $$\text{Logistics Deduction} = 0, \quad \text{Spoilage Loss} = 0$$
  $$\Pi_A = \text{Gross Revenue}_A - \text{Total Cost}$$

- **Channel B: Transport to Dedicated Economic Centre**:
  $$\text{Deliverable Yield} = Y_{\text{total}} \times (1 - L_{\text{post\_harvest}})$$
  $$\text{Gross Revenue}_B = \text{Deliverable Yield} \times P_{\text{scenario selling}}$$
  The scenario selling price is the supplied market quote, or an explicitly labelled retail proxy.
  $$\text{Trips} = \max\left(1, \left\lceil \frac{Y_{\text{total}}}{\text{Payload}} \right\rceil\right)$$
  $$\text{Total Distance} = \text{Trips} \times 2 \times D_{\text{one\_way}}$$
  $$\text{Logistics Deduction}_B = \left(\frac{\text{Total Distance}}{\text{FE}} \times P_{\text{fuel}}\right) + (\text{Total Distance} \times 8.0) + (\text{Trips} \times 600.0)$$
  $$\Pi_B = \text{Gross Revenue}_B - \text{Logistics Deduction}_B - \text{Total Cost}$$

- **Scenario Return Difference & Max Allowable Freight**:
  $$\Delta \Pi = \Pi_B - \Pi_A$$
  $$\text{Max Allowable Freight} = \frac{\text{Gross Revenue}_B - \text{Gross Revenue}_A}{Y_{\text{total}}} \quad (\text{LKR/kg})$$

---

### D. On-Farm Cost vs. Total Outlay & Hydrological Regime
1. **Cost Scope Difference**:
   - **Cost Engine (Tab 2)**: Computes on-farm cultivation production cost only ($\text{LKR } 545,461$).
   - **Profit Engine (Tab 1 — Channel B)**: Computes Total Economic Outlay = $\text{On-Farm Cost } (\text{LKR } 545,461) + \text{Logistics Freight } (\text{LKR } 15,070) = \mathbf{\text{LKR } 560,531}$.
   - **Profit Engine (Tab 1 — Channel A)**: Logistics is zero, matching $\mathbf{\text{LKR } 545,461}$.
2. **Irrigation Regime**:
   Both Tab 1 and Tab 2 support active selection between **`Irrigated`**, **`Rainfed`**, and **`Unspecified`**, driving the ExtraTrees hydrological feature weights.
