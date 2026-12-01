# Aswenna (අස්වැන්න): Agricultural Decision Support System

Sri Lankan agriculture research project combining cultivation cost estimation,
retail vegetable price forecasting, farm calendars, illustrative profit scenarios,
and an optimizer under development. Current implementation reviewed: 2026-10-27.

The imported input/labour planner, budget checks, scenario comparisons, model
insights and three-crop leaf checks now run inside the main app. See
[Research feature integration](RESEARCH_INTEGRATION.md) for startup, model assets,
verification and the distinction between input expenditure and total cultivation
cost.

## Current application

| Component | Implementation | Current behavior |
| --- | --- | --- |
| Integrated frontend | `profit_engine/frontend` | React/Vite; cost, price, profit, logistics, and farm journey pages |
| Unified API | `profit_engine/api.py` | Root `prediction_api.py` forwards to this FastAPI application |
| Cultivation cost research | `COC folder` | DOA/SEPC survey model; 23 surveyed crops; ExtraTrees deployment |
| Retail price research | `Price folder/veg_price_forecasting` | 32 commodity series; selected models at horizons 1, 4, 8, 12 |
| Farm journey | Frontend journey feature and calendar services | Historical calendar planning; locally saved inputs/progress |
| Deterministic optimizer | `agent/optimizer` | Survey-constrained comparisons, expenditure benchmarks, break-even analysis |
| Conversational agent | `agent/llm_agent` | Integrated assistant in Advisory & Insights, plus separate research API/CLI |

[MODEL_STATUS.md](MODEL_STATUS.md) records verified artifacts, uncertainty methods,
and deployment limitations. [ADVICE_EVIDENCE_AUDIT.md](ADVICE_EVIDENCE_AUDIT.md)
records the farmer-facing advice audit and outstanding source-review needs.

## Cost estimation and uncertainty

The deployed cost artifact is `COC folder/models/best_model_pipeline.pkl`, containing
an ExtraTrees regressor in a transformed-target pipeline. Older GradientBoosting
results are historical experiments, not the deployed model identity.

The base inference service produces nominal 80% multiplicative log-residual
intervals stratified by macroeconomic regime. The optimizer uses a separate
empirical conformal cost calibration. These are different methods; do not pool
their coverage or performance claims.

The integrated calculators derive crop-level cash ratios, component allocations,
and benchmark yields from `coc_model_ready.csv`. Labour/material/machinery shares
are historical accounting allocations, not independently predicted components.
Full economic cost includes imputed resources; approximate cash cost excludes them.

Custom expected yield and acreage adjust the base cost using an illustrative
harvest share of 0.30, harvest elasticity of 0.85, and acreage elasticity of -0.06.
These are scenario parameters, not estimated causal effects. Base intervals remain
in LKR/acre before those adjustments. See [profit engine formulas](profit_engine/README.md).

All unified cost, profit, and benchmark endpoints reject unobserved
crop/district/season/irrigation combinations with HTTP 422 `NOT_OBSERVED`, returning
observed options. They do not move the farmer to another district. Lack of survey
coverage does not establish agricultural unsuitability.

## Prices and illustrative profit

The forecast series is **retail**, not a farm gate or economic centre wholesale
quote. The price service loads frozen models and a precomputed forecast cache.
The reviewed data origin is 2026-08-25; forecasts are not live market observations.
Check origin and target dates before using any projection.

The profit calculator accepts a quoted economic centre selling price. Without a
quote, it explicitly labels the retail forecast as an illustrative selling-price
proxy. Collector prices default to historical crop-level survey medians. Revenue,
handling loss, transport, and leafy-crop income depend on scenario assumptions;
no validated selling recommendation is returned.

The optimizer defaults remain separate: Tier A margins are historical references,
Tier B outputs are cost-only, and `ranking_validated` is false. Simulated scenario
arithmetic must not be described as a validated profit forecast or crop ranking.

## Farm journey and saved plans

Calendar entries retain historical source metadata. Missing variety details, seed
rates, harvest dates, or fertilizer timing remain unavailable rather than being
invented. Calendar transcription and retained rates still need crop-expert review.
Calendar weather icons are seasonal context, not a weather forecast.

Journey progress and calculator inputs save to this browser. Predictions, quotes,
fuel prices, exact coordinates, and API state are temporary. The dashboard header
can clear saved plans. This is not account synchronization or a server backup.

The assistant also accepts Sinhala/English voice input with local Whisper
transcription, editable review, and optional recording upload. See
[voice setup and evaluation](VOICE_INPUT.md); voice recognition requires its
optional runtime and model files and has separate accuracy acceptance checks.

## Run the integrated application

Use the existing compatible Python environment containing the cost and price
research dependencies. A clean environment installation has not been validated.
From the workspace root, start the API:

```powershell
python -m uvicorn prediction_api:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
cd profit_engine/frontend
npm run dev -- --host 127.0.0.1
```

The frontend proxies `/api` and `/health` to port 8000. Open the URL printed by Vite.
To manage the Sinhala call agent's officer handoff, use **Call availability** in the Aswanna sidebar. See the [integrated call setup](telephony/README.md#use-call-availability-in-the-main-aswanna-app).
The integrated chat route is `/api/agent/chat`; the standalone research API is
separate. See [completion criteria and setup](AGENT_COMPLETION.md) and
[agent documentation](agent/llm_agent/README.md).
Standalone research frontends and APIs are not the integrated app's entrypoints.

## Unified API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/health` | Model loading state; inspect individual flags |
| GET | `/api/metadata` | Survey catalogs, cost profiles, fleet and centre metadata |
| POST | `/api/cost/predict` | Cultivation cost and yield/acreage scenario |
| POST | `/api/optimizer/benchmark` | Reported economic cost in LKR/acre against optimizer calibration |
| GET | `/api/price/vegetables` | Retail commodity catalog |
| GET | `/api/price/forecast` | Retail forecast and historical series |
| POST | `/api/advisory-predict` | Illustrative cost/price/logistics/channel scenario |
| GET | `/api/agent/info` | Assistant configuration and review limitations; not a connectivity probe |
| POST | `/api/agent/chat` | Guarded hybrid or offline-template assistant turn |

See [API examples](COC%20folder/README_API.md). Model inference failures return
HTTP 503 rather than a fabricated cost/price fallback and uncertainty range.

## Verification

```powershell
python -m pytest profit_engine/test_cost_consistency.py profit_engine/test_explainer_cache.py agent/tests/test_benchmark_units.py -q
```

From `profit_engine/frontend`, run `npm test` and `npm run build`.
Tests cover contracts and regressions; they do not independently validate model
accuracy, agronomic recommendations, or future profits. Historical experiment
metrics must be cited with their evaluation split and source artifact.
