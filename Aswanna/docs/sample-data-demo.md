# Aswanna presentation sample data

Verified on 30 October 2026 in the integrated, direct-access workspace.

## Requested work and status

| Item | Status | Evidence |
| --- | --- | --- |
| Add sample records for the forms | DONE | Farmer and land setup, active cultivation cycle, expenses, two harvests, two sales and notes are saved. Setup and expense edit forms were inspected in the browser. |
| Provide a receipt to scan | DONE | [Sample receipt PNG](../../demo-assets/Aswanna-Sample-Receipt-12800.png), created by scripts/create_demo_receipt.py. |
| Scan and show the receipt | DONE | Uploaded through Receipt Scanner; vendor, date and amount read correctly. Fertilizer category selected manually, values accepted and saved once. Expense Records showed 9 entries and LKR 80,800. |

## What is in the demo

The fictional farmer is **PH-DEMO Farmer (presentation only)**. Land **DEMO-01** is one irrigated acre in Badulla, with an active tomato/Yala cycle starting 1 August 2026. These choices demonstrate record keeping, not agronomic suitability.

| Measure | Before scanning | After the receipt was saved once |
| --- | ---: | ---: |
| Expense entries | 8 | 9 |
| Recorded cultivation cost | LKR 68,000 | LKR 80,800 |
| Sales income | LKR 108,000 | LKR 108,000 |
| Profit so far | LKR 40,000 | LKR 27,200 |
| Harvested quantity | 750 kg | 750 kg |
| Sold quantity | 700 kg | 700 kg |

The original eight expenses cover machinery, seed, fertilizer, labour, fuel, irrigation and crop protection. The harvests are 400 kg and 350 kg; sales are 400 kg for LKR 60,000 and 300 kg for LKR 48,000. The cycle remains active; this is a partial-season bookkeeping example, not a final season return.

## How to present the forms

1. Open **Farm Records Setup**. The farmer name, district and address are filled. Step 3 shows the demo land, acreage and irrigation. Do not add personal identity information for this demonstration.
2. Open **Expense Records** and choose **Edit** on an existing row to show a populated expense form. The seed-and-trays example has LKR 8,500 and an activity selection. Cancel or navigate away if no edit is intended.
3. Open **Harvest & Sales Records** to show the two harvests and two sales. Open **Farm Activity Calendar** and **Farm Notes** to demonstrate the same season's records.
4. Open **Receipt Scanner**, select the supplied PNG and press **Scan Bill**. Expected shop: PH-DEMO FARM SHOP; date: 29 October 2026; amount: LKR 12,800. Choose placeholder activity **PH-04** and category **Fertilizer**, review the values, then explicitly accept.
5. The supplied receipt has **already been saved once** in this workspace. For another live scan, stop at the review screen unless you intentionally want another expense. Re-scanning a new image draft is not duplicate detection.
6. Open **Season Financial Summary** to show cost LKR 80,800, sales LKR 108,000 and profit so far LKR 27,200. Refresh if an already-open view still shows an older total.

## What the scanner actually did

The receipt contains two fictional fertilizer lines: 2 × LKR 4,000 and 1 × LKR 4,800, totalling **LKR 12,800**. It also shows cash LKR 15,000 and change LKR 2,200.

The browser scan correctly extracted **PH-DEMO FARM SHOP**, **2026-10-29** and **12800**. The category initially remained **Other** with a low-confidence message and `sum_mismatch` warning. The category was changed to **Fertilizer** during review; the amount and date needed no correction. Values were accepted explicitly and the normal Save Expense action was used once. This is a successful reviewed scan, not a claim of fully automatic parsing or perfect line reconciliation.

## Data integrity and assumptions

- All demonstration prices, wages and quantities are fictional. **CONFIRM WITH DoA** before using any as official agricultural data.
- PH-01, PH-02, PH-04, PH-07, PH-08 and PH-10 are explicitly flagged placeholders; see [open-questions.md](open-questions.md). No official activity codes were invented.
- The loader uses the same validated API endpoints as the forms, stable clientRequestId values and server-computed totals. It was run twice and retained eight original expenses, with no duplicate harvests or sales. It does not clear existing collections or run the imported destructive seed script.
- Activity placeholders are inserted only after checking the local MongoDB runtime path, and their writes are audited. Existing confirmed activity codes are not overwritten.
- No NIC, telephone, official government subdivisions, fabricated ML baselines or fabricated accuracy history were added. The real cost-prediction baseline remains separate from demonstration actual expenses.
- An English/Sinhala/Tamil demo-data banner identifies the fictional workspace throughout integrated Aswanna screens.

## Files changed

- `scripts/prepare_aswanna_demo.mjs`: additive, repeatable loader and inspect mode.
- `scripts/create_demo_receipt.py`: reproducible sample receipt generator.
- `scripts/configure_aswanna_demo.mjs`: demo disclosure translations.
- `scripts/check_aswanna_demo.py`: verifies the saved season totals through the API.
- `scripts/write_aswanna_demo_report.py`: generates this report with full captured verification output.
- `demo-assets/Aswanna-Sample-Receipt-12800.png`: receipt for upload or printing.
- `Aswanna/client/src/components/DemoDataNotice.jsx`, `layouts/AppShell.jsx` and `i18n/locales/{en,si,ta}.json`: visible sample-data disclosure.
- `Aswanna/docs/open-questions.md` and this report: placeholder documentation and evidence.

## Validation and full output

Client npm test: **26 suites, 144 tests passed, exit code 0**. Integrated production build: **exit code 0**. Sinhala label/parity check: **exit code 0**. Existing React Router and test translation warnings are retained below. No tests were skipped or validators relaxed.

The npm commands were invoked using the installed npm CLI through Node; they executed the package's npm scripts. API verification after saving confirmed exactly nine expenses and the totals above.

### Client npm test output (exit 0)

```text

> client@1.0.0 test
> vitest run --minWorkers=1 --maxWorkers=2


 RUN  v2.1.9 C:/Users/MSI/Desktop/Research/Profit Folder/Aswanna/client

stderr | src/test/SetupWizard.test.jsx > SetupWizard Component Tests per Step > Step 1: Farmer Profile > validates required name field
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

 ✓ src/test/SetupWizard.test.jsx (10 tests) 2394ms
   ✓ SetupWizard Component Tests per Step > Step 1: Farmer Profile > validates required name field 563ms
   ✓ SetupWizard Component Tests per Step > Step 3: Land Details > detects duplicate landCode in repeatable land rows 382ms
 ✓ src/test/VoiceExpenseEntry.test.jsx (17 tests) 3282ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 2. Typed text path (no mic) -> extraction -> pending table 525ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 8. Partial failure: 2 of 3 succeed, 1 fails -> table keeps only the failed row and does not re-save successes on retry 395ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 10. Follow-up command: ambiguity never modifies a row until user taps a choice 304ms
 ✓ src/test/BillScan.test.jsx (6 tests) 580ms
stderr | src/test/VoiceDatasetCollection.test.jsx > VoiceDatasetCollectionPage Component (Phase 2) > renders consent confirmation card when participant has not yet consented
react-i18next:: useTranslation: You will need to pass in an i18next instance by using initReactI18next { code: 'NO_I18NEXT_INSTANCE' }

 ✓ src/test/VoiceDatasetCollection.test.jsx (5 tests) 592ms
stdout | src/test/VoiceExpenseEntryWhisper.test.jsx > VoiceExpenseEntry - Whisper Mode Plumbing Tests (TASK W1) > records audio with MediaRecorder and invokes /api/voice/transcribe on stop
[ASR Confidence Check] {
  meanAvgLogprob: -0.3,
  maxNoSpeechProb: 0.05,
  minAvgLogprobThreshold: -1,
  maxNoSpeechThreshold: 0.6,
  flagged: false,
  thresholdOrigin: 'library defaults, NOT tuned'
}

stdout | src/test/VoiceExpenseEntryWhisper.test.jsx > VoiceExpenseEntry - Whisper Mode Plumbing Tests (TASK W1) > marks items as asr_low_confidence when avg_logprob is below threshold and clears on Accept
[ASR Confidence Check] {
  meanAvgLogprob: -1.4,
  maxNoSpeechProb: 0.05,
  minAvgLogprobThreshold: -1,
  maxNoSpeechThreshold: 0.6,
  flagged: true,
  thresholdOrigin: 'library defaults, NOT tuned'
}

stderr | src/test/VoiceExpenseEntryWhisper.test.jsx > VoiceExpenseEntry - Whisper Mode Plumbing Tests (TASK W1) > falls back to typed entry and preserves pending items when the speech service returns 503
Whisper transcription error, falling back to typed entry: Error: Voice service unavailable. Python Whisper service is offline.
    at handleWhisperTranscription (C:\Users\MSI\Desktop\Research\Profit Folder\Aswanna\client\src\components\VoiceExpenseEntry.jsx:393:15)
    at MockMediaRecorder.recorder.onstop (C:\Users\MSI\Desktop\Research\Profit Folder\Aswanna\client\src\components\VoiceExpenseEntry.jsx:612:11)

 ✓ src/test/VoiceExpenseEntryWhisper.test.jsx (3 tests) 675ms
 ✓ src/test/BudgetOverview.test.jsx (7 tests) 636ms
 ✓ src/test/deleteUndo.test.jsx (7 tests) 182ms
stderr | src/test/ExpenseForm.test.jsx > ExpenseForm Unit & Integration Tests > toggles no_work dayStatus hiding cost sections
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

 ✓ src/test/ExpenseForm.test.jsx (4 tests) 1061ms
   ✓ ExpenseForm Unit & Integration Tests > toggles no_work dayStatus hiding cost sections 460ms
   ✓ ExpenseForm Unit & Integration Tests > displays mapped server field error next to activity select on submission failure 341ms
 ✓ src/test/CropRecommendation.test.jsx (6 tests) 599ms
 ✓ src/test/validation.test.jsx (7 tests) 326ms
stderr | src/test/ActivityCalendar.test.jsx > ActivityCalendarPage Component > renders 13-month grid with activity codes and greys out invalid days
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

 ✓ src/test/ActivityCalendar.test.jsx (2 tests) 353ms
 ✓ src/test/CycleSummary.test.jsx (3 tests) 316ms
 ✓ src/test/CycleNotes.test.jsx (3 tests) 380ms
stderr | src/test/DailyCostTrackerHub.test.jsx > DailyCostTrackerHub Page > renders all 5 numbered sections
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

 ✓ src/test/DailyCostTrackerHub.test.jsx (4 tests) 399ms
stdout | src/test/asrConfidence.test.js > applyAsrConfidence pure function (TASK W1) > preserves items when confidence is good (mean avg_logprob >= -1.0, max no_speech <= 0.6)
[ASR Confidence Check] {
  meanAvgLogprob: -0.385,
  maxNoSpeechProb: 0.1,
  minAvgLogprobThreshold: -1,
  maxNoSpeechThreshold: 0.6,
  flagged: false,
  thresholdOrigin: 'library defaults, NOT tuned'
}

stdout | src/test/asrConfidence.test.js > applyAsrConfidence pure function (TASK W1) > flags all rows with asr_low_confidence and needs_review when mean avg_logprob is below threshold
[ASR Confidence Check] {
  meanAvgLogprob: -1.325,
  maxNoSpeechProb: 0.12,
  minAvgLogprobThreshold: -1,
  maxNoSpeechThreshold: 0.6,
  flagged: true,
  thresholdOrigin: 'library defaults, NOT tuned'
}

stdout | src/test/asrConfidence.test.js > applyAsrConfidence pure function (TASK W1) > flags all rows when max no_speech_prob exceeds threshold
[ASR Confidence Check] {
  meanAvgLogprob: -0.275,
  maxNoSpeechProb: 0.78,
  minAvgLogprobThreshold: -1,
  maxNoSpeechThreshold: 0.6,
  flagged: true,
  thresholdOrigin: 'library defaults, NOT tuned'
}

stdout | src/test/asrConfidence.test.js > applyAsrConfidence pure function (TASK W1) > verifies that confirm remains blocked when asr_low_confidence is present until accepted
[ASR Confidence Check] {
  meanAvgLogprob: -2.1,
  maxNoSpeechProb: 0.85,
  minAvgLogprobThreshold: -1,
  maxNoSpeechThreshold: 0.6,
  flagged: true,
  thresholdOrigin: 'library defaults, NOT tuned'
}

 ✓ src/test/asrConfidence.test.js (5 tests) 11ms
 ✓ src/test/CostImpactCard.test.jsx (3 tests) 363ms
 ✓ src/test/ForecastCard.test.jsx (6 tests) 100ms
 ✓ src/test/HarvestSales.test.jsx (3 tests) 582ms
 ✓ src/test/FilterBar.test.jsx (5 tests) 160ms
stderr | src/test/BillScanPage.test.jsx > Standalone receipt review page > keeps the scanned date and requires activity selection plus explicit confirmation before saving
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

 ✓ src/test/BillScanPage.test.jsx (1 test) 617ms
   ✓ Standalone receipt review page > keeps the scanned date and requires activity selection plus explicit confirmation before saving 615ms
 ✓ src/test/AlertsPage.test.jsx (4 tests) 505ms
 ✓ src/test/StatusBadge.test.jsx (8 tests) 70ms
 ✓ src/test/WorkspaceAccess.test.jsx (2 tests) 63ms
 ✓ src/test/formatters.test.js (11 tests) 30ms
 ✓ src/test/i18n.test.js (3 tests) 33ms
 ✓ src/test/receiptDraft.test.js (9 tests) 9ms

 Test Files  26 passed (26)
      Tests  144 passed (144)
   Start at  00:57:18
   Duration  60.44s (transform 2.42s, setup 10.97s, collect 19.97s, tests 14.32s, environment 51.30s, prepare 8.34s)
```

### Integrated build output (exit 0)

```text

> aswanna@1.0.0 build:integrated
> npm run build --workspace=client -- --mode integrated


> client@1.0.0 build
> vite build --mode integrated

vite v5.4.21 building for integrated...
transforming...
../node_modules/zod/v4/core/regexes.js (74:0): A comment

"/** Anchors a pattern source. The interpolation lives here rather than at the call site because
 * esbuild will not drop a `@__PURE__` call whose own argument interpolates a variable, but it
 * will drop `anchor(dateSource)`. Keeping it inline pinned `date` into every bundle. */"

in "../node_modules/zod/v4/core/regexes.js" contains an annotation that Rollup cannot interpret due to the position of the comment. The comment will be removed to avoid issues.
../node_modules/zod/v4/core/util.js (400:0): A comment

"// Wrapped in a `@__PURE__` IIFE: esbuild never tree-shakes a top-level initializer that contains a member access on `Number`, so the bare object literal survived into every bundle."

in "../node_modules/zod/v4/core/util.js" contains an annotation that Rollup cannot interpret due to the position of the comment. The comment will be removed to avoid issues.
✓ 2398 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                               0.85 kB │ gzip:   0.47 kB
dist/assets/index-n0OYM0LW.css               40.65 kB │ gzip:   7.47 kB
dist/assets/VoiceCapturePage-CJb9gHZp.js     21.52 kB │ gzip:   5.90 kB
dist/assets/index-6DR8MQ2d.js             1,163.78 kB │ gzip: 333.88 kB

(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rollupOptions.output.manualChunks to improve chunking: https://rollupjs.org/configuration-options/#output-manualchunks
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.
✓ built in 22.17s
```

### Sinhala check output (exit 0)

```text

> aswanna@1.0.0 check:sinhala
> node shared/scripts/checkSinhala.js

✅ All Sinhala label & locale key parity checks passed successfully.
```

### Live API verification after receipt save (exit 0)

```text
Baseline ready: {"model_version": "extratrees_champion_v2", "request_id": "b2548fd4-1216-4c06-8f68-ee51c674430b", "reference_year": 2025, "low_confidence": false, "low_confidence_reason": null, "breakdown_source": "historical_district_crop_ratio", "district_policy_used": "exact", "derived": true, "acreage_scaled": false, "lag_saturation_detected": false, "lag_saturation_note": null, "warnings": [], "totalPredictedCost": 567311, "intervalLow": 469862, "intervalHigh": 684970, "rawPerAcreCost": 567310.6, "acres": 1}
{
  "expenseCount": 9,
  "summary": {
    "cycleId": "6ae39df785ce748fc85f8723",
    "totalCost": 80800,
    "totalIncome": 108000,
    "profit": 27200,
    "totalHarvest": 750,
    "totalSold": 700,
    "costPerKg": 107.73,
    "hasSales": true,
    "soldExceedsHarvest": false,
    "warningFlag": false,
    "categoryActuals": {
      "fertilizer": 21800,
      "labour": 18000,
      "agrochemical": 2500,
      "irrigation": 3200,
      "fuel": 4800,
      "seed": 8500,
      "machinery": 22000
    },
    "harvestCount": 2,
    "saleCount": 2,
    "cycleStatus": "active"
  }
}
```

## Not done, risks and suggested next step

No real farmer data was entered, no season was closed, and no external payment was made. This synthetic printed English receipt does not measure accuracy on handwritten, photographed, Sinhala or Tamil receipts. Line reconciliation and category inference still require review on this example. Previously cached financial summaries may require refreshing after a save.

For the presentation, use the populated forms and scan preview without saving this receipt again. For research evaluation, next collect consented real receipts and measure amount/date/category accuracy and correction time across languages and photo conditions.
