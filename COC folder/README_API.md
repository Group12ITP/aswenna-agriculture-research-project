# Cultivation Cost and Integrated Application API

Current contracts reviewed 2026-10-27. The workspace has two similarly named
`prediction_api.py` files. Choose the entrypoint deliberately.

## Integrated application

From the workspace root:

```powershell
python -m uvicorn prediction_api:app --host 127.0.0.1 --port 8000
```

The root alias imports `profit_engine.api:app`. Its API is used by
`profit_engine/frontend`; Vite proxies `/api` and `/health` to port 8000.
Swagger is available at `http://127.0.0.1:8000/docs`.

| Method | Path | Contract |
| --- | --- | --- |
| GET | `/health` | Inspect `cost_model_loaded` and `price_forecaster_loaded`; a responding API does not establish every model is available |
| GET | `/api/metadata` | Survey-derived catalogs/profiles and logistics metadata |
| POST | `/api/cost/predict` | Base cost plus yield/acreage scenario adjustments |
| POST | `/api/optimizer/benchmark` | Optimizer comparison of reported full economic cost, LKR/acre |
| GET | `/api/price/vegetables` | Retail commodity catalog |
| GET | `/api/price/forecast` | Retail forecast plus history; query `vegetable`, `horizon`, `model` |
| POST | `/api/advisory-predict` | Illustrative production, price, logistics, and selling-channel scenario |

### Cost request example

```json
{
  "crop": "Tomato",
  "district": "Badulla",
  "season": "Maha",
  "irrigation_type": "Irrigated",
  "year_start": 2026,
  "usd_lkr_rate": 310.0,
  "acreage": 2.0,
  "custom_yield_kg": null
}
```

Send this body to `/api/cost/predict`. `custom_yield_kg`, when present, is
**kg/acre**, not the farm's total harvest. The exchange rate is a supplied
scenario input; this example does not establish a current market rate.

Important response fields:

- `base_planning_cost_per_acre`: unadjusted model estimate, LKR/acre.
- `predicted_cost_incl_imputed_per_acre`: scenario-adjusted economic cost per acre.
- `total_cost_incl_imputed`: full-farm economic cost.
- `total_cost_excl_cash`: approximate cash cost using the crop survey ratio.
- `interval_80`: base model interval in LKR/acre, before yield and acreage adjustments.
- `cost_breakdown`: historical component allocations rather than separately predicted amounts.

The base interval method is a regime-stratified multiplicative log-residual
interval, not the optimizer's conformal method. See [MODEL_STATUS.md](../MODEL_STATUS.md).

### Benchmark request example

```json
{
  "crop": "Tomato",
  "district": "Badulla",
  "season": "Maha",
  "irrigation_type": "Irrigated",
  "reported_cost": 600000,
  "area_acres": 2,
  "reference_year": 2026,
  "usd_lkr_rate": 310.0
}
```

Send to `/api/optimizer/benchmark`. `reported_cost` is **economic LKR/acre**,
including imputed resources; do not submit a cash-only total as the same measure.
`classification` is `below`, `inside`, or `above` the benchmark interval. It does
not identify the cause of a difference or prescribe input reductions.

`interval_low/high` are LKR/acre; `interval_total_low_lkr/high_lkr` are full-farm
amounts. `typical_cost_per_acre_lkr` is per acre, while the retained
`typical_cost_estimate_lkr` field is a farm total. Coverage and bias notes should
be shown with the result. Custom-yield/scale adjustments are separate from this
base-model benchmark.

### Price and advisory semantics

Price requests use the commodity catalog name, e.g.
`/api/price/forecast?vegetable=Tomato%20No1.&horizon=4&model=selected`.
Supported horizons are 1, 4, 8, 12; model options are `selected`, `naive`, and
`seasonal_mean_4yr`. Forecasts are retail references, not current wholesale quotes.
The price response's 95% interval is null because it is not calibrated.

Advisory requests accept the cost context plus logistics and optional
`custom_market_price` (quoted LKR/kg) and `custom_buyer_price` (farm gate offer).
Without a market quote, revenue uses an explicitly labelled retail proxy.
Without a buyer offer, the collector reference is a historical crop-level median.
Responses include `evidence`, price basis, origin/target dates, and stale-date
flags. Profit is illustrative and `channel_decision.preferred_channel` is null;
no validated selling recommendation is returned.

### Coverage errors and unavailable models

All three unified cost-related endpoints validate the exact
crop/district/season/irrigation combination against the loaded survey rows.
An unobserved combination returns HTTP 422 with:

```json
{
  "detail": {
    "code": "NOT_OBSERVED",
    "message": "This crop, district, season, and irrigation combination is not observed in the cost survey records. Your location has not been changed. This does not establish agricultural suitability.",
    "supported_options": []
  }
}
```

`supported_options` contains observed district/season/irrigation records for
that crop when available. No district substitution is performed. General input
validation also returns HTTP 422; unavailable inference returns HTTP 503.
Failed cost/price inference is not replaced with fabricated uncertainty ranges.

## Standalone cost research API

`COC folder/prediction_api.py` retains the historical `/predict`, `/metadata`, and
`/health` interface. Start it separately from the root on a different port:

```powershell
python -m uvicorn prediction_api:app --app-dir "COC folder" --host 127.0.0.1 --port 8001
```

Its request uses fields such as `prev_season_cost`, unlike the integrated
scenario contract. The unified API's coverage guards and response fields should
not be assumed for this legacy service. Consult its Swagger at
`http://127.0.0.1:8001/docs` and the source before using it independently.
Both services import the current cost inference module; older documentation
showing `gb_tuned_v1` does not identify the current deployed artifact.
