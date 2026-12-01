# Agent engine alignment and speech audit

Date: 2026-10-28. Scope: actual prediction routing, model/agent parity, supported
combinations and local transcription latency. This audit follows the reported
potato/Badulla failure. Earlier scripted conversation checks did not establish
that the agent matched the standalone estimator's calculations.

## Findings and corrections

1. Direct agent cost answers previously passed through the optimizer. Although
   that path called the COC ML model, it used different reference-year/exchange
   inputs, linear area scaling and a calibrated typical-cost adjustment. The
   Cost Estimator screen used different defaults and acreage/yield sensitivity.
   Its displayed amount could therefore differ from the agent's amount.
2. `profit_engine/cost_engine.py` now contains the shared cost calculation.
   `/api/cost/predict` and the agent's direct `estimate_cost` adapter use it.
   The agent's short answer shows the **predicted full economic total**, with
   cash cost separately labelled, rather than replacing it with an optimizer
   typical-cost amount. The default estimator inputs are 2025 and USD/LKR 310;
   explicit supported year/rate inputs are retained in the engine facts.
3. Cost predictions do not use calendar economic tables, planting windows, or
   crop maturity. Calendars remain separate historical agronomic references.
   Scenario comparison and expenditure benchmark tools retain their separate
   historical/research meaning; this change does not validate profit rankings.
4. `Unspecified` irrigation is preserved as an observed survey category rather
   than converted to `Irrigated`. If it is the only recorded category for a
   confirmed crop/district/season, it can be used as the survey label without
   inferring the farmer's physical irrigation. Other missing water regimes need
   confirmation. Unobserved requests retain their district and show observed
   alternatives; they are not extrapolated silently.
5. The exact reported question, `what is the cost to plant potato in badualla
   irrigated 1 acres`, recognizes Badulla and asks for the missing season, not a
   zone. A `Maha` follow-up returns the Cost Estimator prediction.
6. An engine confidence value is now included explicitly in the tool facts.
   The numerical guard initially rejected the new text's “80%” because that
   value was absent from the facts. It was grounded in metadata, not allowlisted
   or bypassed.
7. Total-area scenario intervals are separately labelled and transformed using
   the same calculation as the point total. The existing `interval_80` remains
   the unadjusted model's per-acre interval. Acreage/yield sensitivity is an
   existing calculator assumption, not independently validated causal savings.
   Very small areas are no longer silently increased to 0.1 acres.
8. The price agent already called the application's frozen forecaster service.
   A full sweep found eight public API failures for Drumstick and Beans Butter:
   historical missing values were emitted as NaN and broke JSON serialization.
   Missing history values are now excluded as explicit counted gaps, not filled
   with zero or invented observations. Forecast point values remain unchanged.
   Explicit retail questions for the commodity named `Cabbage Seed` route to
   the retail engine rather than the seed-quantity tool.
9. The legacy standalone price adapter no longer invents ±20% ranges when the
   engine lacks a calibrated interval. Missing bounds remain null.

## Live engine checks

| Check | Result |
| --- | --- |
| All observed crop/district/season/irrigation combinations | 137/137 matched the Cost Estimator |
| All retail commodities × horizons 1, 4, 8, 12 | 128/128 matched the price endpoint |
| Exact reported question + Maha follow-up | Passed |
| Selected engine, speech, conversation, presentation and cost-contract tests | 111 passed |
| Current frontend suite | 62 passed |
| Frontend production build | Passed; existing bundle-size warnings remain |

Cost parity compares economic total, cash total, scenario bounds, irrigation and
engine inputs using alternating 0.5/2-acre requests, plus the reported one-acre
example. Price parity compares point, interval, origin and target. Results are
integration checks, not prediction accuracy estimates. These do not test every
exchange rate, year, yield assumption or possible free-form wording.

Inputs and detailed outputs:

- `scripts/audit_agent_engines.py`: actual survey coverage and parser inventory.
- `scripts/evaluate_engine_alignment.py`: real endpoint comparisons. The
  `--prices-only` option retains the earlier passed cost sweep while repeating
  price checks after a price-service fix.
- `.runtime/engine-alignment.json`: detailed results (ignored by Git).
- `profit_engine/test_engine_alignment.py`: regression tests including the user
  question, Unspecified irrigation, missing price history and confidence metadata.

The stored price origin remains 2026-08-25. Matching the price engine does not
make its cached forecasts live market quotations. Dated/expired forecasts and
the national retail versus farm-gate distinction remain visible.

## Speech latency

The RTX 2050 has 4 GB of GPU memory. Optional NVIDIA CUDA 12/cuDNN 9 runtime
wheels were installed in `.venv-voice`, enabling CTranslate2 GPU inference.
The PyTorch installation was not replaced. Recognition models, beam size 5,
explicit language, transcription task and VAD were retained. CPU used INT8;
GPU used INT8/FP16, so output need not be bit-identical.

| Public clip | Warm CPU recognition | Warm GPU recognition |
| --- | ---: | ---: |
| Sinhala, 4.3 seconds | 5.210 s | 1.655 s |
| English, 11 seconds | 15.390 s | 0.755 s |

These isolated warm inference measurements exclude model loading. In a separate
actual HTTP upload check, Sinhala took 2.464 s and English 1.451 s after warmup;
the warmup requests took 4.311 s and 9.006 s respectively. Preloading while a
user prepares/records can move model loading out of the post-recording wait.
First inference, contention, clip length, hardware and language changes affect
timing. These two public clips do not establish farmer-domain recognition quality;
the Sinhala sample may overlap training and still contains transcription errors.

Runtime behaviour:

- Default `ASR_DEVICE=auto` selects GPU when compatible local libraries and a
  CUDA device are available. CPU remains supported with `ASR_DEVICE=cpu` and
  `ASR_COMPUTE_TYPE=int8`.
- A GPU load/inference runtime failure falls back to CPU; it never returns a
  fabricated transcript. Only one language model is retained on the small GPU.
- `POST /api/speech/warmup?language=si|en` prepares local files only; no audio is
  uploaded and no model download occurs. Warmup does not evict a model during
  active transcription.
- Upload results contain decode/load/recognition timing metadata. The UI shows
  elapsed recognition time and retains editable review before sending.
- Optional GPU setup: install `requirements-voice-gpu.txt` inside the voice
  environment. These are vendor acceleration libraries, not an additional
  open-source speech model or a paid API requirement for farmers.

The runtime requirements follow [faster-whisper's GPU documentation](https://github.com/SYSTRAN/faster-whisper#gpu).
Local timing artifacts are `.runtime/speech-runtime-cpu.json`,
`.runtime/speech-runtime-cuda.json` and `.runtime/voice-http-final.json`.

## Remaining research work

Broader independently collected farmer/officer questions, native Sinhala review,
domain speech recordings, expert verification of calendar units, current market
data and a user-device pilot are still needed. No models were retrained and no
new agronomic suitability, treatment or guaranteed-profit claims were added.
Browser automation was unavailable during this audit; live verification here was
through the application HTTP endpoints and frontend build/tests, not a new phone
microphone test.
