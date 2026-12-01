# Development milestone handoff for report work

Date: 2026-10-28. Status: the farmer-conversation regression and correction
milestone is complete. Report work can proceed. This is a research prototype,
not a declaration of farmer-ready deployment or validated agricultural advice.

Subsequent audit: `ENGINE_ALIGNMENT_REPORT.md` records corrections to model
alignment, Unspecified irrigation, price-history failures and speech latency.
Use that newer audit alongside this earlier conversation milestone; the
conversation checks alone did not prove parity with the prediction engines.

Separate-plot planning was added subsequently on 2026-10-28. See
[`RESOURCE_PLANNING.md`](RESOURCE_PLANNING.md) for the land/cash constraints,
5% allocation grid, up-to-three-crop search, shared cost calculation and the
historical-reference objective. This is not validated future-profit maximization.
The developer-authored real-data checks returned three options for Badulla,
two for Anuradhapura, and a no-evidence response for the tested Matale combination.
Land/budget constraints and number validation passed in all three cases; results
are saved locally in `.runtime/resource-planning-evaluation.json`.

## Completed in this milestone

Later Sinhala extension: `SINHALA_RESPONSES.md` describes fact-based Sinhala
answers, English/සිංහල switching and offline synthetic speech. These implementation
checks do not establish native fluency or farmer speech intelligibility.

- Created 31 explicit regression scenarios containing 44 user conversation turns.
- Added worded areas, half/quarter acres, decimal/mixed fractions and hectare
  conversion. The latest explicit correction replaces the previous value.
- Corrected negated district/crop/method names and no-irrigation wording.
  Changed districts clear prior zone and irrigation details for confirmation.
- Connected supported cost, expenditure benchmarking and scenario-comparison
  requests to the same bounded explicit farm context as knowledge questions.
- Missing cost inputs are confirmed instead of silently assigning a district,
  season, water regime or acreage. Ambiguous crop/district alternatives ask a
  clarification question.
- Total versus per-acre spending must be stated before benchmarking. A supplied
  whole-farm total is converted deterministically to the tool's per-acre input.
- Context resets clear previous farm values and topic inheritance. Comparisons
  retain their per-acre historical basis rather than pretending to scale a crop
  ranking to the user's acreage.
- Added explicit maize Sinhala spelling variants after a regression found an
  unrecognised unspaced spelling. This validates one keyword route, not Sinhala
  language quality.
- Retained numerical checking for cost/comparison/benchmark tool responses and
  existing source-based abstention when evidence is missing or unsupported.

## Evaluation evidence

| Check | Result | Interpretation |
| --- | --- | --- |
| Conversation regression against the running local API | 31/31 scenarios; 44 turns passed | Developer-authored integration/regression checks |
| Selected backend, API, presentation and existing cost/acreage contracts | 72 passed | Software behaviour covered by these tests |
| Existing frontend suite | 51 passed | Existing frontend regression checks |
| Frontend production build | Passed | Buildable application; bundle-size warnings remain |

The live conversation run used the app's **templates** mode and real registered
data/tools. Known knowledge and cost conversation routes do not require language
model generation. The legacy model route remains for other recognized/fallback
workflows. Do not describe these results as language-model accuracy, independent
retrieval accuracy, agronomic certification, or held-out farmer evaluation.

Test inputs: `agent/eval/farmer_conversations.json`.

Detailed local outputs: `.runtime/farmer-conversations.json`. This file records
case/turn IDs, tool calls, farm context, facts, full responses, short presentations,
latency and any failed checks. It is ignored by Git. Preserve a reviewed export
with research materials if the report needs a reproducible appendix.

Reproduction after starting the unified backend:

```powershell
.\.venv-voice\Scripts\python.exe -X utf8 scripts/evaluate_farmer_conversations.py
.\.venv-voice\Scripts\python.exe -m pytest profit_engine/test_farmer_conversations.py profit_engine/test_farmer_knowledge.py profit_engine/test_assistant_api.py profit_engine/test_answer_presentation.py agent/tests/test_agent_cost_contracts.py agent/tests/test_benchmark_units.py -q
```

## Suggested report wording

The research prototype integrates agricultural cost and historical scenario tools
with source-bound responses drawn from registered crop calendars and cultivation
survey records. A bounded conversational context retains explicit user-provided
farm details and supports corrections to area, location, water regime and planting
method. Clarification is requested when required inputs or spending units are
unclear. Responses present a concise result first, with explanations and source
details available on demand. In a developer-authored regression run, all 31
scenarios comprising 44 conversation turns passed their predefined software
checks. These results demonstrate integration behaviour under the scripted test
conditions; they do not establish general agricultural accuracy or farmer-ready
usability.

## Claims to avoid

- The agent can answer every agricultural question or has indexed every raw file.
- A crop is proven best for a district or a particular farmer's field.
- Historical survey input use is a recommended fertilizer or seed prescription.
- Stored retail observations/forecasts are current farm-gate offers.
- Scripted regression success is unseen farmer accuracy or Sinhala ASR accuracy.
- A ready interface means the system is validated for farmer deployment.

## Still requiring external evidence

1. Crop-expert review of original calendar transcriptions, seed/fertilizer units,
   reference years, field relevance and suitable decision boundaries.
2. Native Sinhala review of dialogue wording and short answers; representative
   speech recordings and real phone microphone tests.
3. Held-out farmer/officer questions, including accents, paraphrases, code switching,
   noisy audio, retrieval relevance, factual accuracy and successful clarification.
4. A usability pilot, current supplier/buyer quotes and refreshed price data for
   present-day decisions; deployment and research log-retention checks.

Related implementation records: `FARMER_KNOWLEDGE.md`, `VOICE_INPUT.md`,
`VOICE_SMOKE_REPORT.md`, `AGENT_COMPLETION.md`, `MODEL_STATUS.md`, and
`ADVICE_EVIDENCE_AUDIT.md`.
