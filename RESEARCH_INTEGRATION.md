# Imported research features

The main Aswenna frontend now contains the five feature pages from the
research model folder. It uses the existing main navbar, header, language switch
and footer. The friend's standalone React layout and Express proxy are not used.

| Main tab | Included functionality |
|---|---|
| Input & Labour Planner | Predicted seed/fertilizer quantities, labour-days and wages; tree, DL and ensemble; live quantity overrides and input expenditure |
| Input Budget Check | Budget against point/range estimates; cash view and planting-material coverage boundaries |
| Leaf Disease Check | Paddy, manioc/cassava and tomato; image upload, quality hints, optional camera capture, confidence/uncertainty and source advice |
| Input Plan Comparisons | Save up to four browser-local scenarios, compare compatible profiles, export and reload plans |
| Input Model Insights | Existing evaluation, crop coverage, wage history and explainability panels |

## Running

Use the existing two startup commands from the repository root / frontend:

    .venv-voice\Scripts\python.exe -m uvicorn prediction_api:app --host 127.0.0.1 --port 8000

    cd profit_engine/frontend
    npm run dev -- --host 127.0.0.1 --port 5174

If dependencies are missing, install requirements-research.txt with the same
Python used for the main API. The existing torch installation enables the
optional DL/ensemble families. No retraining or npm install in the friend's
frontend/backend is required for this integration.

The main API automatically starts one private model worker on an available
127.0.0.1 port when its features are first requested. First use loads model files.
The worker stops with the main API. Its model imports and working directory are
isolated from the main cost and price engines. The main API forwards only an
explicit set of routes under /api/research, including multipart image uploads.
There is no separately exposed fixed port or external model service.

Keep the research model folder in place, including its outputs/models,
quantile_dl/dl or models/dl, outputs/disease, data, pricing.py and training/model
helper modules. These are runtime assets, not frontend source dependencies.
Worker diagnostics are in .runtime/research/worker.log.

## Scope and research boundaries

- This component estimates seed, fertilizer and labour expenditure. It excludes
  machinery, fuel and other complete production costs, so it is not interchangeable
  with the main cultivation cost estimator.
- Seed/fertilizer prices use the imported survey/pricing assumptions and retain
  their placeholder/survey notices. This is not a new live input-price forecasting
  model. Wage predictions and input-quantity models are the existing trained ones.
- Disease results are possible visual matches, not diagnoses. Cassava and tomato
  remain experimental. Existing thresholds, advice provenance, uncertainty and
  local officer referral messages are retained.
- The main language preference controls the imported pages. Original Sinhala copy
  is reused; Tamil copy is a draft using the shared offline catalog. Unreviewed
  source advice and technical details may remain English.
- These models are exposed as UI/API features. This change does not silently add
  disease diagnosis or fertilizer-dose recommendations to the cost agent.

## Changes made while integrating

Imported React source is in profit_engine/frontend/src/features/research.
Styles are scoped under .research-workspace so they cannot replace the main app's
theme. Internal navigation maps to the main tab IDs without a second router.
One shared simulation/scenario state remains active between the five tabs.

The integration corrects duplicate/stale slider requests, cancels stale disease
requests when crop/photo changes, distinguishes labour-days from workers, and
retains model/supplier/working-day settings in saved plans. Empty initial results
show loading instead of a misleading zero-cost estimate. Leaf checks have their
own crop selector and do not depend on a successful cost simulation.

One additive field in the original Python disease response exposes its actual
decision threshold. The gauge previously fell back to 60% even when the
configured model threshold was 80%; the UI now receives the threshold used for
the decision.

The friend's original source, nested Git repository and model artifacts remain
in place. Future changes to that source are not automatically synchronized with
the imported UI copy.

## Verification

Integration verification: 79 frontend tests, 26 original disease tests and
4 backend bridge tests passed. Production build, lint and catalog fidelity checks
passed. The build retains the existing large-chunk warnings for lazy model/3D
and language bundles.

- Real tree, DL and ensemble inference through the main API.
- Quantity override preserved exactly.
- ONNX inference for all three crops and invalid-file rejection.
- Synthetic upload fixture verifies request plumbing only, not disease accuracy.
- Backend bridge contracts cover route isolation, methods, multipart forwarding,
  response status preservation, upload size and missing-folder handling.
- Frontend contracts cover same-origin requests, upload headers, readable
  validation errors, main navigation mappings and worker-count semantics.
- Browser checks cover the main navbar, simulation, budget, temporary scenario
  save/compare/delete, insights and leaf upload.

Rerun:

    .venv-voice\Scripts\python.exe -m pytest profit_engine/test_research_api.py -q
    .venv-voice\Scripts\python.exe scripts/check_research_http.py --base http://127.0.0.1:8000/api/research

From profit_engine/frontend:

    npm test
    npm run i18n:check
    npm run build

The one-time UI import helper refuses to overwrite imported edits. New English
research copy can be added to the shared translation source using
scripts/add_research_translations.mjs from the frontend directory, followed by
the existing translation review/fidelity workflow.
