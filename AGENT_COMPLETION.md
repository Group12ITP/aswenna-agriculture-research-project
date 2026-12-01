# Cost assistant completion checklist

Updated 2026-10-27. “Finished” has two distinct acceptance levels.

## Integrated research prototype

- [x] Deterministic cost/benchmark/reference tools and output policies exist.
- [x] Agent supports hybrid slot extraction, deterministic templates, and numerical guards.
- [x] Main app includes the assistant under Advisory & Insights.
- [x] Unified `/api/agent/chat` accepts bounded questions and explicit hybrid/template modes.
- [x] App-facing request schema rejects guard/tool bypass controls and mock modes.
- [x] Failed or numerically invalid answers return an error rather than a success response.
- [x] Local logging and Sinhala draft status are visible in the interface.
- [x] Real local model was reached through the browser interface.
- [x] Live testing found and corrected total-cost field mapping in the tool adapter.
- [x] Final real-model acceptance cases recorded after that correction: cost,
      multi-acre benchmark, unsupported survey combination, supported options,
      unsupported intervention, and injection/refusal handling.
- [x] Confirm the corrected cost totals in the browser and preserve review evidence.

The integrated prototype checklist above is complete. The six recorded English
smoke cases passed on the installed `qwen2.5:3b` model (0.02–4.88 seconds per
request in this run). Offline templates also passed a separate endpoint check.
The injection case returned supported cost facts rather than the requested
invented profit; it was not scored as a full conversational refusal.
Results are saved in
`agent/llm_agent/eval/integrated_acceptance_2026-10-27.json`.
These cases are integration smoke checks, not a held-out accuracy evaluation. A successful unit suite alone does not establish language-model accuracy.
Offline template recognition is limited and must not be reported as model quality.
Supported knowledge, cost, comparison and spending questions now use bounded
carry-over of explicit user farm details. Unrecognized questions can still use
the legacy model route; this does not provide unlimited conversational memory.

## Farmer-ready release

Sinhala response templates, per-answer bilingual switching and an offline
eSpeak NG voice fallback were added on 2026-10-28. See `SINHALA_RESPONSES.md`.
Numbers are preserved from validated responses; native language and pronunciation
review are still required, and original calendar excerpts are not silently translated.

The app-facing agent now also supports separate-plot land and budget comparisons
after an estimate, using the original crop's cash budget or an explicit budget.
See `RESOURCE_PLANNING.md`. Its historical objective and bounded grid search do
not validate maximum future profit, physical resource feasibility or mixed-farm
returns. Existing release gates below still apply.

Source-bound farmer question tools were added on 2026-10-28 alongside the existing
optimizer. See `FARMER_KNOWLEDGE.md` for connected evidence, tested examples and
remaining coverage limits. The conversation milestone adds a shared explicit
context bridge for cost/comparison/spending tools, corrections and resets.
See `REPORT_HANDOFF.md` for the current evaluation evidence and report wording.

Voice-input scope added: Sinhala/English recording and editable transcription
are implemented separately from the cost reasoning tools. See `VOICE_INPUT.md`.
Microphone permission/device checks and domain-specific speech accuracy are
additional acceptance gates; they do not change the earlier text-agent milestone.

- [ ] Native Sinhala reviewer signs off the template and response review sheets.
- [ ] Sinhala/English farmer speech evaluation and real phone microphone checks
      pass agreed acceptance thresholds (see `VOICE_SMOKE_REPORT.md`).
- [ ] Crop expert reviews retained calendar transcription, units, and source mappings.
- [ ] Fresh held-out real-model evaluation is run on the final code/configuration,
      with factual correctness, routing, refusals, latency, and failure handling reported.
- [ ] Deployment configuration, dependency installation, logging retention, and
      model/service readiness are validated for the intended host.
- [ ] Representative farmers review usability and understand historical references,
      cost uncertainty, and the difference between retail forecasts and selling offers.

These release checks need human/external evidence; they are not implied by a
working prototype. No fixed release date is justified until reviewers and the
acceptance results are available.

## Running the integrated assistant

Start the installed Ollama service and choose an installed model. For example,
in PowerShell at the workspace root:

```powershell
$env:LLM_MODEL='qwen2.5:3b'
python -m uvicorn prediction_api:app --host 127.0.0.1 --port 8000
```

Run the frontend as described in `README.md`, then open Advisory & Insights.
Hybrid mode requires the configured local model. Offline templates explicitly
skip language-model generation. Model configuration shown by `/api/agent/info`
is not a connectivity check. The standalone `/agent/chat` research service retains
ablation controls and is separate from the guarded `/api/agent/chat` app route.
