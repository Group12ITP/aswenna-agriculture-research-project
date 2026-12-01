# Farmer knowledge and optimization assistant

Updated 2026-10-28. The app now combines the existing cost/optimizer tools with
source-bound farmer question tools. These use registered local data and Python
arithmetic, without a paid retrieval service or generated agricultural numbers.
They work in both app modes, even when Ollama is unavailable. The existing
legacy model route remains available for other recognized/fallback workflows.
Direct cost answers now use the exact Cost Estimator calculation rather than an
optimizer-adjusted typical-cost figure. See `ENGINE_ALIGNMENT_REPORT.md` for
model parity, coverage and the reported potato/Badulla correction.

## Connected evidence

| Collection | Use in the app |
| --- | --- |
| 25 calendar JSON records with crop/zone metadata (26 files including the separate IPM file) | Zone-filtered seed references, varieties, planting windows, operations, spacing where recorded, historical weather context |
| `COC folder/data/processed/coc_model_ready.csv`, 641 rows | Exact crop/district/season/irrigation matches, observed crop coverage, historical seed use and fertilizer spending components |
| Existing CBSL price service, 32 vegetables, 464 weeks / 14,848 records | Latest stored retail observation and frozen model forecasts with origin/target dates |
| Existing cost and optimizer tools | Cultivation cost, break-even, expenditure benchmarking, historical scenario comparison, price seasonality |

The source calendars are transcriptions, generally dated 2013, pending crop-expert
review. `source_file`, tile references, and survey workbook/sheet/year metadata
are preserved. Source citations open registered evidence through
`GET /api/agent/sources/{opaque_id}`. Paths supplied by a user are never opened.
The app does not claim that every raw workbook, image, PDF, README or transcript
has been indexed or independently verified. Raw materials remain available for
review and subsequent curated ingestion; research logs are not farmer evidence.

## Farmer questions supported

- **“I am from Kandy. What is best suited for me?”** Returns crops observed in
  Kandy cost surveys and calendar entries explicitly naming Kandy's local zones.
  Asks for local zone, season, water access, soil/drainage, area and budget.
  It does not declare a universally best crop or treat survey absence as
  agricultural unsuitability. In the current survey, Kandy records cover Paddy
  and Tomato; calendars separately mention several other crops and local zones.
- **“Seed kg for two acres of hybrid maize in the dry zone?”** Returns
  5–7 kg/acre × 2 acres = 10–14 kg, retaining the printed range rather than the
  stored midpoint of 6. The source image
  `data-source/tiles/maize_dry/06_varieties_fertilizer_spacing.png` was visually
  checked for this example. Other varieties/methods remain distinct alternatives.
- **“What will fertilizer cost?”** Requests missing farm details for an exact
  historical survey lookup, or accepts explicit total kg and current quoted
  LKR/kg for purchase arithmetic. Example: `urea 100 kg at LKR 150/kg and TSP
  50 kg at LKR 200/kg` gives LKR 25,000 for those products only. This is not a
  dose recommendation, and acreage is not applied a second time.
- **“Seed for tomato in Kandy?”** When no planting calendar exists, the agent
  can show matched historical survey seed use after district, season, irrigation
  and area are supplied. It labels this as observed use, not a planting rate.
  It never assumes a bag or plant is a kilogram.
- **“When to plant maize in the dry zone for Maha?”** Returns matching calendar
  windows and their transcription verification status, with citations.
- **“Latest tomato price?” / “Tomato forecast in four weeks?”** Uses the current
  stored price service. The parser currently expects numerical horizons such as
  `4 weeks` (or `next week`). A dated retail observation is not called today's
  live price; an elapsed forecast target is explicitly marked archived.

Calendar passage retrieval currently uses structured topic selection and lexical
matching, not unrestricted neural document Q&A. If no passage matches, the app
says so. Arbitrary agricultural questions, disease diagnoses, fertilizer-dose
changes, and guaranteed crop suitability/profit remain outside validated coverage.

## Data handling decisions

- No district or agro-ecological zone substitution. A district's default zone
  is not silently used for knowledge questions.
- Printed seed ranges override stored point midpoints. Maize relay gingelly
  entries and separate economic-budget seed lines are excluded from maize-rate
  calculations. Hectare areas are converted explicitly.
- Survey fertilizer figures use quantity × unit price per product. Full-product
  totals take precedence over basal/top breakdowns to avoid double counting.
  Basal/top stages are used only when both stage quantities and needed prices
  exist. Missing components are unknown, not zero; outputs say subtotal.
- `Fertilizer_Cost_Pct_of_Total` is **not used**. In the preprocessing scripts it
  equals `Material_Cost / Total_Cost_Incl_Imputed`, which includes seed and other
  materials and cannot establish fertilizer spending alone.
- Historical survey prices and poster economics are never treated as current
  supplier quotes. A new fertilizer budget does not silently reuse a previous
  purchase quote.
- Forecasts retain model origin, target, price basis and supplied intervals.
  Missing intervals remain missing. Current deployment's origin is 2026-08-25;
  for example its four-week target is already past on the report date.
- Only the last six user questions provide explicit farm context to supported
  tools. Assistant-generated text is never parsed as farm evidence. Recognized
  details are displayed for review; **Start a new farm conversation** clears
  in-memory turns. Changing district clears the prior zone/irrigation.
  Supported cost, comparison and spending questions use the same confirmed farm
  context. Missing district/season/irrigation/area is requested, not defaulted.
  Half/quarter-acre wording, fractions, corrections and explicit resets are
  supported. Spending comparisons require an explicit total or per-acre basis.
  Scenario comparisons retain the tool's per-acre basis rather than scaling
  historical ranking to the user's acreage. Unrecognised free-form questions
  can still fall back to the legacy model route; this is not unlimited memory.
- English source passages are shown honestly when Sinhala translation has not
  been reviewed. This change does not establish Sinhala dialogue accuracy.

## Verification and remaining acceptance

### Answer display

The app leads with a short answer derived directly from tool facts, followed by
a brief explanation and any needed next step. Essential historical-price,
partial-bill, seed-review and suitability qualifications remain visible.
The full original response is retained under **More explanation**; source
links and technical tool names are under **Sources & calculation details**.
Read-aloud uses the short, qualified answer by default, with a separate full
explanation playback button. Calendar month/week objects are displayed as month
names where possible. Short-form Sinhala rewriting awaits native review, so
existing Sinhala source wording is preserved.

Unit/contract checks cover source ranges, missing fields, no cross-district
fallback, units, purchase arithmetic, bounded context, citation access, stale
forecasts and preservation of existing cost contracts. Run:

```powershell
.\.venv-voice\Scripts\python.exe -m pytest profit_engine/test_farmer_knowledge.py profit_engine/test_assistant_api.py agent/tests/test_agent_cost_contracts.py agent/tests/test_benchmark_units.py -q
.\.venv-voice\Scripts\python.exe scripts/evaluate_farmer_knowledge.py
```

The live script checks ten cases against localhost and saves detailed responses
to `.runtime/knowledge-acceptance.json` (ignored by Git). It is an integration
smoke check, not a held-out agricultural, language or usability evaluation.

The expanded conversation regression set is
`agent/eval/farmer_conversations.json`. Run
`scripts/evaluate_farmer_conversations.py` against the local API to test spelling,
units, multi-turn corrections, cross-tool context, abstention and reset handling.
It stores case/turn-level evidence in `.runtime/farmer-conversations.json`.
These developer-authored examples must not be presented as unseen farmer accuracy.

Before farmer release: review original poster transcriptions and inconsistent
units with a crop expert; expand verified structured records from the remaining
raw sources; collect representative farmer questions and Sinhala phrasing;
measure retrieval relevance, source correctness, abstention, numerical accuracy
and successful clarification. Update price data for current decisions. Agree
acceptance thresholds before claiming the agent can answer any related question.
