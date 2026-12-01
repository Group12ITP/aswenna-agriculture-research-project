# Aswanna integration and receipt scanner verification

> **Current access mode:** Login and registration are removed from the integrated app at the user's request. It now opens a shared local workspace directly. See [direct-access.md](direct-access.md) for the current behavior and verification; sign-in instructions below document the earlier integration.

Verified on 30 October 2026 (Asia/Colombo).

## Item-by-item status

| Requested item | Status | Evidence |
| --- | --- | --- |
| Add the friend's working sections to the main application | DONE | `profit_engine/frontend/src/features/aswanna/navigation.js`, `AswannaWorkspace.jsx`, main `Sidebar.jsx`, and `profit_engine/aswanna_api.py`; browser shows the Receipt Scanner workspace in the main app, with the imported sidebar removed. |
| Investigate and fix receipt scanner issues | DONE for the identified defects | `Aswanna/client/src/pages/BillScanPage.jsx`, `client/src/lib/receiptDraft.js`, `bill-service/ocr.py`, `bill-service/main.py`, and regression tests. Local OCR correctly read a synthetic printed receipt's 12,800 LKR total and 2026-10-30 date. This is a functional check, not an accuracy benchmark. |

## What is integrated

The main navbar now includes Farm Expense Tracker, Expense Records, Receipt Scanner, Harvest & Sales Records, Budget & Spending Alerts, Farm Activity Calendar, Season Financial Summary, Farm Notes, Crop Budget Comparison, and Farm Records Setup.

The original React 18 client is mounted inside the main React 19 application using a same-origin workspace frame. Its layout and dependencies remain isolated. The imported sidebar and header are removed in integrated mode; the main project's navbar remains authoritative. A small account/logout control remains because the farm ledger is authenticated.

The main API proxies `/api/aswanna/*` to the imported Node API and `/aswanna/*` to its built frontend. Authorization headers and raw receipt bytes are preserved; no user identity or token is injected. Account ownership, audit logging, soft deletion, integer money rules, idempotency and server-side totals remain in the existing ledger implementation.

The imported cost-baseline model runs separately in its original Python module namespace. It does not replace the main Cost Estimator, agent, price predictor, or the first friend's input/disease engines. The imported baseline retains its own reference-year and exchange-rate defaults. Category breakdowns include the original illustrative allocations and are not separate learned category predictions. The cost-baseline live check returned a real positive estimate with correctly ordered bounds.

## Receipt defects fixed

1. The dedicated receipt page omitted `activityCode` when saving a worked-day expense. It now fetches the existing activity list, requires a selection, and submits it through the normal expense endpoint. The validator was not relaxed.
2. The review page read `row.date`, while the server mapping provides `dateISO`. It now preserves the extracted date. Missing dates remain reviewable instead of being silently replaced by today's date in the review page.
3. `ExpenseForm` referenced `isEditMode` without defining it. The edit/create state is now derived from the route id. The scanner's “Edit in Full Form” handoff now carries its reviewed draft into that form.
4. Request ids were regenerated for every save attempt. A receipt draft now retains a UUID across retries, so the existing server uniqueness constraint can prevent duplicate saves.
5. Review payloads reject missing activity selection, invalid dates, unsupported categories and non-positive/fractional rupee amounts. Date and money validation use the existing shared validators and cost schema limits; totals still come only from `shared/calc.js` on the server.
6. Old scan results are cleared before rescanning. An older upload response cannot replace a newly selected file's review. Preview URLs are cleaned up, and the original image is shown for review.
7. Oversized chunked uploads previously paused the stream and could wait forever for an `end` event. They now return 413 promptly and discard extra chunks.
8. The native OCR adapter referenced a nonexistent `pytesseract.TesseractTimeoutError`. It now recognizes the actual runtime timeout path.
9. Native OCR line grouping used only `line_num`, which can repeat in separate blocks. It now uses page, block, paragraph and line identifiers.
10. Phone EXIF orientation is applied before metadata is removed. Images with a valid-looking signature but invalid pixel data, or excessive pixel dimensions, return a client error.
11. A local Tesseract.js CPU fallback runs when native Tesseract is absent. English and Sinhala official model files are installed locally; the request path does not download models or send receipt images to an external OCR API. Native Tesseract remains supported when configured.

## First use and operation

1. Open a new Farm Records section in the main navbar, then sign in or register your own Aswanna account.
2. Complete the farm/profile/land/cycle setup. Records are kept in the local persistent database under `.runtime/aswanna/database`, or an explicitly configured `ASWANNA_MONGODB_URI`.
3. Import the confirmed activity-code list using the existing `Aswanna/server/scripts/importActivityCodes.js` workflow before saving worked-day expenses. No activity codes or financial records are seeded by this integration.
4. Scan a clear printed PNG/JPEG receipt (maximum 5 MB), verify the date, category and whole-rupee amount, select its activity and explicitly accept/save. Manual expense entry remains available when OCR is unavailable.

Build the imported UI with `npm run build:integrated` from `Aswanna`. Run the main app as usual. The main API starts the Node ledger, receipt service and imported baseline worker on private loopback ports. Process watchers stop the imported application workers when their main API exits. Model and service startup failures remain visible in `.runtime/aswanna/` logs.

On a fresh machine, install the Aswanna workspaces (`npm install`), the bill-service Python requirements in the main API environment, and run `node scripts/setup_receipt_ocr.mjs` from the project root to install the official OCR language assets. The current machine has these dependencies prepared. `ASWANNA_JWT_SECRET` and `ASWANNA_MONGODB_URI` can be supplied for an independently managed deployment; this local integration stores its generated session secret only in ignored runtime storage. Do not publish or commit runtime secrets or database files.

## Language handling

The imported workspace follows the main language switch without reloading the current form. English/Sinhala use the imported resources. Receipt review labels and main navigation have Tamil translations; other imported Tamil strings reuse matching existing project translations and fall back to English where a translation is unavailable. This is partial Tamil coverage, not a claim of a fully translated imported module. Native-speaker review remains required.

## Validation summary

- Full Aswanna `npm test`: 21 backend suites / 465 tests and 24 client suites / 141 tests, exit 0.
- A subsequent client `npm test` includes the dedicated receipt-page regression; see its complete output below for the latest count.
- Main frontend: 14 suites / 90 tests passed; production build passed.
- Receipt service: 54 tests passed, exit 0.
- Bridge: 4 tests passed, exit 0.
- Sinhala label and locale parity check passed, exit 0.
- Both frontend production builds passed, with existing bundle-size warnings.
- Live integration: built page/assets returned 200; seven protected endpoints returned 401 without authentication; imported baseline `/health` and real `/predict` checks passed.
- A synthetic printed English receipt was recognized locally as 12,800 LKR, dated 2026-10-30. No real farmer receipt was uploaded during these checks.

The imported test runner's hard-coded `d:/Aswanna` temp/cache paths were replaced with workspace-relative locations. Its root `npm test` now propagates failures from both workspaces rather than always exiting successfully. A stale router mock was updated to provide `useLocation`. The receipt evaluation fixture now verifies that an existing research split lock is unchanged instead of incorrectly requiring that the user's lock file not exist; no research lock was removed and no test was excluded.

## Changed files

Main project: `profit_engine/aswanna_api.py`, `profit_engine/api.py`, `profit_engine/test_aswanna_api.py`, `profit_engine/frontend/vite.config.js`, `src/App.jsx`, `src/components/layout/Sidebar.jsx`, `src/features/aswanna/{navigation.js,AswannaWorkspace.jsx}`, `src/i18n/overrides.js`, and `src/services/__tests__/aswannaIntegration.test.js`.

Aswanna server: `package.json`, `package-lock.json`, `server/package.json`, `scripts/test-all.cjs`, `server/src/{app.js,integrated.js}`, `server/src/routes/billScan.js`, and `server/tests/setup.js`.

Aswanna client: `vite.config.js`, `src/{App.jsx,IntegrationBridge.jsx,integration.js}`, `src/layouts/AppShell.jsx`, `src/utils/api.js`, `src/components/VoiceExpenseEntry.jsx`, `src/pages/{BillScanPage.jsx,ExpenseForm.jsx,Login.jsx}`, `src/lib/receiptDraft.js`, `src/i18n/i18n.js`, `src/i18n/locales/{en.json,si.json,ta.json}`, and tests `receiptDraft.test.js`, `BillScanPage.test.jsx`, `CostImpactCard.test.jsx`.

Receipt service: `main.py`, `ocr.py`, `ocr_wasm.cjs`, tests `test_image_validation.py` and the isolated-lock fixture in `test_eval_bills.py`.

Integration support scripts: `scripts/run_aswanna_service.py`, `setup_receipt_ocr.mjs`, `localize_aswanna.mjs`, `inspect_aswanna_runtime.py`, `check_receipt_runtime.py`, `check_aswanna_http.py`, and `write_aswanna_report.py`. Runtime downloads, dependencies and generated builds are ignored, not copied into application source.

## Assumptions, remaining work and risks

- **CONFIRM WITH DoA:** The original project's unconfirmed form meanings, official activity list, and illustrative category allocation ratios still need stakeholder confirmation. They were not invented or relabelled as validated data during integration.
- Existing accounts/data from the friend's computer are not migrated. Provide an authorized database connection/export if those records must be brought across; `.env` files and personal records were not copied.
- A real farmer account/cycle and a confirmed activity list are required for real ledger entry. Browser verification stopped at the protected sign-in screen; scanner review/save behavior is also covered by component/API tests, not claimed as a manual test on a farmer's account.
- Printed Sinhala OCR assets are installed, but Sinhala accuracy and handwriting accuracy have not been measured in this task. Handwritten receipts and a broad real-receipt benchmark remain outside the verified scope. Existing evaluation split locks were preserved.
- Full Tamil translation of the imported screens remains to be reviewed/completed. Optional voice dataset collection, local speech-model deployment and original Coming Soon pages are not exposed as new features by this integration.
- Existing large frontend bundle warnings remain. This task did not retrain models or evaluate the imported forecast's research claims.

## Suggested next step

Use your own account to configure a real cultivation cycle and import the confirmed activity list. Then collect consented printed English/Sinhala receipt examples for a field evaluation of date, total, category accuracy and latency before presenting OCR accuracy claims in the research report.

## OCR provenance

- [Tesseract.js documentation](https://github.com/naptha/tesseract.js)
- [Official Tesseract fast language models](https://github.com/tesseract-ocr/tessdata_fast)

## Full verification output

The following outputs are included in full, with no suite/test exclusions. Each completed command below exited with code 0. The network-sandbox attempt could not connect to temporary MongoDB and was rerun successfully with local networking enabled; it is not counted as a passing run.

### Full Aswanna npm test (server and client)

Command exit code: **0**

```text

> aswanna@1.0.0 test
> node scripts/test-all.cjs


> server@1.0.0 test
> cross-env NODE_ENV=test NODE_OPTIONS=--experimental-vm-modules jest --runInBand

(node:5708) ExperimentalWarning: VM Modules is an experimental feature and might change at any time
(Use `node --trace-warnings ...` to show where the warning was created)
PASS tests/api.test.js (44.051 s)
PASS tests/validationMatrix.test.js (17.021 s)
PASS tests/datasetCollectionSecurity.test.js (10.639 s)
  ● Console

    console.error
      UNHANDLED ERROR: Error: Simulated Database Persistence Failure
          at Object.<anonymous> (C:\Users\MSI\Desktop\Research\Profit Folder\Aswanna\server\tests\datasetCollectionSecurity.test.js:743:32)
          at processTicksAndRejections (node:internal/process/task_queues:105:5)

      132 |   const isDev = process.env.NODE_ENV !== 'production';
      133 |   if (isDev) {
    > 134 |     console.error('UNHANDLED ERROR:', err);
          |             ^
      135 |   }
      136 |   return res.status(500).json({
      137 |     error: {

      at errorHandler (src/utils/errors.js:134:13)
      at Layer.handle_error (../node_modules/express/lib/router/layer.js:71:5)
      at trim_prefix (../node_modules/express/lib/router/index.js:326:13)
      at ../node_modules/express/lib/router/index.js:286:9
      at Function.process_params (../node_modules/express/lib/router/index.js:346:12)
      at next (../node_modules/express/lib/router/index.js:280:10)
      at Layer.handle_error (../node_modules/express/lib/router/layer.js:67:12)
      at trim_prefix (../node_modules/express/lib/router/index.js:326:13)
      at ../node_modules/express/lib/router/index.js:286:9
      at Function.process_params (../node_modules/express/lib/router/index.js:346:12)
      at next (../node_modules/express/lib/router/index.js:280:10)
      at Layer.handle_error (../node_modules/express/lib/router/layer.js:67:12)
      at trim_prefix (../node_modules/express/lib/router/index.js:326:13)
      at ../node_modules/express/lib/router/index.js:286:9
      at Function.process_params (../node_modules/express/lib/router/index.js:346:12)
      at next (../node_modules/express/lib/router/index.js:280:10)
      at ../node_modules/express/lib/router/index.js:646:15
      at next (../node_modules/express/lib/router/index.js:265:14)
      at next (../node_modules/express/lib/router/route.js:141:14)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:37:11)

    console.log
      ASWANNA VOICE DATASET: HMAC SECRET KEY ROTATION

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:38:11)

    console.log
      Dry Run: NO (Live database mutation)

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:39:11)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:40:11)

    console.log
      Found 1 total participant consent records.

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:43:11)

    console.log
      Speaker [REDACTED_USER_ID]: spk_098ceb92e5 -> spk_63d8981b8d

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:62:13)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:114:11)

    console.log
      Rotation completed.

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:115:11)

    console.log
      Consents rotated: 1

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:116:11)

    console.log
      Recordings updated: 1

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:117:11)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:118:11)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:37:11)

    console.log
      ASWANNA VOICE DATASET: HMAC SECRET KEY ROTATION

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:38:11)

    console.log
      Dry Run: NO (Live database mutation)

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:39:11)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:40:11)

    console.log
      Found 1 total participant consent records.

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:43:11)

    console.log
      Speaker [REDACTED_USER_ID]: spk_63d8981b8d -> spk_098ceb92e5

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:62:13)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:114:11)

    console.log
      Rotation completed.

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:115:11)

    console.log
      Consents rotated: 1

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:116:11)

    console.log
      Recordings updated: 1

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:117:11)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:118:11)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:37:11)

    console.log
      ASWANNA VOICE DATASET: HMAC SECRET KEY ROTATION

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:38:11)

    console.log
      Dry Run: NO (Live database mutation)

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:39:11)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:40:11)

    console.log
      Found 1 total participant consent records.

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:43:11)

    console.log
      Speaker [REDACTED_USER_ID]: spk_604d1cb606 -> spk_604d1cb606

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:62:13)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:114:11)

    console.log
      Rotation completed.

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:115:11)

    console.log
      Consents rotated: 0

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:116:11)

    console.log
      Recordings updated: 1

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:117:11)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:118:11)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:37:11)

    console.log
      ASWANNA VOICE DATASET: HMAC SECRET KEY ROTATION

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:38:11)

    console.log
      Dry Run: NO (Live database mutation)

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:39:11)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:40:11)

    console.log
      Found 1 total participant consent records.

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:43:11)

    console.log
      Speaker [REDACTED_USER_ID]: spk_604d1cb606 -> spk_2642c203e4

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:62:13)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:114:11)

    console.log
      Rotation completed.

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:115:11)

    console.log
      Consents rotated: 1

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:116:11)

    console.log
      Recordings updated: 1

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:117:11)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:118:11)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:37:11)

    console.log
      ASWANNA VOICE DATASET: HMAC SECRET KEY ROTATION

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:38:11)

    console.log
      Dry Run: NO (Live database mutation)

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:39:11)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:40:11)

    console.log
      Found 1 total participant consent records.

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:43:11)

    console.log
      Speaker [REDACTED_USER_ID]: spk_f01a204e6b -> spk_bdf43a5987

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:62:13)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:114:11)

    console.log
      Rotation completed.

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:115:11)

    console.log
      Consents rotated: 1

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:116:11)

    console.log
      Recordings updated: 1

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:117:11)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:118:11)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:37:11)

    console.log
      ASWANNA VOICE DATASET: HMAC SECRET KEY ROTATION

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:38:11)

    console.log
      Dry Run: NO (Live database mutation)

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:39:11)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:40:11)

    console.log
      Found 1 total participant consent records.

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:43:11)

    console.log
      Speaker [REDACTED_USER_ID]: spk_bdf43a5987 -> spk_f01a204e6b

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:62:13)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:114:11)

    console.log
      Rotation completed.

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:115:11)

    console.log
      Consents rotated: 1

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:116:11)

    console.log
      Recordings updated: 1

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:117:11)

    console.log
      ======================================================================

      at rotatePseudonymizationKeys (scripts/rotateVoicePseudonymizationKey.js:118:11)

    console.log
      ======================================================================

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:37:11)

    console.log
      ASWANNA VOICE DATASET: RETENTION & PURGE AUDIT

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:38:11)

    console.log
      ======================================================================

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:39:11)

    console.log
      Execution Mode: DRY RUN (No data or files modified)

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:40:11)

    console.log
      Current Timestamp: 2026-10-29T18:58:53.002Z

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:41:11)

    console.log
      Soft-Delete Cutoff (30 days): 2026-09-29T18:58:53.002Z

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:42:11)

    console.log
      Found 1 expired or aged soft-deleted recording(s).

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:59:11)

    console.log
      ======================================================================

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:88:11)

    console.log
      PURGE SUMMARY:

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:89:11)

    console.log
        Target Records:         1

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:90:11)

    console.log
        Records Removed:        0

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:91:11)

    console.log
        Media Files Unlinked:   0

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:92:11)

    console.log
        Storage Space Reclaimed: 0.02 MB

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:93:11)

    console.log
      ======================================================================

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:94:11)

    console.log
      ======================================================================

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:37:11)

    console.log
      ASWANNA VOICE DATASET: RETENTION & PURGE AUDIT

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:38:11)

    console.log
      ======================================================================

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:39:11)

    console.log
      Execution Mode: EXECUTE (Live purge enabled)

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:40:11)

    console.log
      Current Timestamp: 2026-10-29T18:58:53.012Z

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:41:11)

    console.log
      Soft-Delete Cutoff (30 days): 2026-09-29T18:58:53.012Z

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:42:11)

    console.log
      Found 1 expired or aged soft-deleted recording(s).

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:59:11)

    console.log
      ======================================================================

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:88:11)

    console.log
      PURGE SUMMARY:

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:89:11)

    console.log
        Target Records:         1

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:90:11)

    console.log
        Records Removed:        1

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:91:11)

    console.log
        Media Files Unlinked:   1

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:92:11)

    console.log
        Storage Space Reclaimed: 0.02 MB

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:93:11)

    console.log
      ======================================================================

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:94:11)

PASS tests/recommendation.test.js (17.475 s)
PASS tests/billScan.test.js (15.681 s)
PASS tests/forecast.test.js (13.655 s)
PASS tests/so1RealIntegration.test.js (16.491 s)
PASS tests/phase3.test.js (17.466 s)
PASS tests/voicePipelineRegression.test.js (10.187 s)
PASS tests/voiceProxy.test.js (10.723 s)
PASS tests/datasetCollection.test.js (36.882 s)
PASS tests/devVoiceCapture.test.js (28.069 s)
PASS tests/generativeNumberParser.test.js (16.612 s)
PASS tests/voiceExtract.test.js (6.603 s)
PASS tests/logic.test.js (6.52 s)
PASS tests/coverage.test.js (5.125 s)
PASS tests/voiceCommand.test.js
PASS tests/evalHarness.test.js
PASS tests/evaluatorMetrics.test.js
PASS tests/so1Contract.test.js
PASS tests/sinhalaNumbers.test.js

Test Suites: 21 passed, 21 total
Tests:       465 passed, 465 total
Snapshots:   0 total
Time:        292.564 s
Ran all test suites.
server test exit code: 0

> client@1.0.0 test
> vitest run


 RUN  v2.1.9 C:/Users/MSI/Desktop/Research/Profit Folder/Aswanna/client

stderr | src/test/VoiceDatasetCollection.test.jsx > VoiceDatasetCollectionPage Component (Phase 2) > renders consent confirmation card when participant has not yet consented
react-i18next:: useTranslation: You will need to pass in an i18next instance by using initReactI18next { code: 'NO_I18NEXT_INSTANCE' }

stderr | src/test/SetupWizard.test.jsx > SetupWizard Component Tests per Step > Step 1: Farmer Profile > validates required name field
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

stdout | src/test/VoiceExpenseEntryWhisper.test.jsx > VoiceExpenseEntry - Whisper Mode Plumbing Tests (TASK W1) > records audio with MediaRecorder and invokes /api/voice/transcribe on stop
[ASR Confidence Check] {
  meanAvgLogprob: -0.3,
  maxNoSpeechProb: 0.05,
  minAvgLogprobThreshold: -1,
  maxNoSpeechThreshold: 0.6,
  flagged: false,
  thresholdOrigin: 'library defaults, NOT tuned'
}

 ✓ src/test/deleteUndo.test.jsx (7 tests) 839ms
 ✓ src/test/validation.test.jsx (7 tests) 1892ms
   ✓ Validation UI and i18n Integration > renders inline validation error messages in English 617ms
   ✓ Validation UI and i18n Integration > renders and dismisses WarningBanner with translated keys 497ms
stderr | src/test/ActivityCalendar.test.jsx > ActivityCalendarPage Component > renders 13-month grid with activity codes and greys out invalid days
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

stderr | src/test/ExpenseForm.test.jsx > ExpenseForm Unit & Integration Tests > toggles no_work dayStatus hiding cost sections
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

 ✓ src/test/CropRecommendation.test.jsx (6 tests) 2559ms
   ✓ CropRecommendation Page Component > renders recommendation header and all numbered sections 724ms
   ✓ CropRecommendation Page Component > renders ranked crop cards with reliability badges and plain language reasons 551ms
   ✓ CropRecommendation Page Component > renders district, season, and irrigation filter dropdown selectors 427ms
   ✓ CropRecommendation Page Component > renders Section 3 Unavailable Crops with crop name and failure reason 470ms
 ✓ src/test/VoiceDatasetCollection.test.jsx (5 tests) 2739ms
   ✓ VoiceDatasetCollectionPage Component (Phase 2) > renders consent confirmation card when participant has not yet consented 1043ms
   ✓ VoiceDatasetCollectionPage Component (Phase 2) > enables submission when consent is checked and transitions to recording interface 558ms
   ✓ VoiceDatasetCollectionPage Component (Phase 2) > allows switching between Prompted Speech and Natural Speech modes 379ms
   ✓ VoiceDatasetCollectionPage Component (Phase 2) > allows participant to open revocation modal and withdraw consent 601ms
stdout | src/test/VoiceExpenseEntryWhisper.test.jsx > VoiceExpenseEntry - Whisper Mode Plumbing Tests (TASK W1) > marks items as asr_low_confidence when avg_logprob is below threshold and clears on Accept
[ASR Confidence Check] {
  meanAvgLogprob: -1.4,
  maxNoSpeechProb: 0.05,
  minAvgLogprobThreshold: -1,
  maxNoSpeechThreshold: 0.6,
  flagged: true,
  thresholdOrigin: 'library defaults, NOT tuned'
}

 ✓ src/test/BillScan.test.jsx (6 tests) 1785ms
   ✓ Bill Scan Client Integration Tests (TASK BILL-4 & BILL-4b) > 1. Hides Scan Bill button when VITE_BILL_SCAN is off / unset 342ms
   ✓ Bill Scan Client Integration Tests (TASK BILL-4 & BILL-4b) > 3. Renders single row into review table from a mocked bill-scan response 359ms
   ✓ Bill Scan Client Integration Tests (TASK BILL-4 & BILL-4b) > 4. Saves items to POST /expenses only when user confirms and after Accept tap 437ms
   ✓ Bill Scan Client Integration Tests (TASK BILL-4 & BILL-4b) > 6. client: Save disabled until Accept, nothing saved before confirm, no img element or object URL left after processing 493ms
 ✓ src/test/BudgetOverview.test.jsx (7 tests) 3248ms
   ✓ BudgetOverview Page Component > renders Cost Impact Summary title and KPI section 492ms
   ✓ BudgetOverview Page Component > renders category variance table with status badges and estimated split badge 684ms
   ✓ BudgetOverview Page Component > renders SO1 prediction interval panel and within-interval information badge 498ms
   ✓ BudgetOverview Page Component > renders SO1 metadata banners for low confidence, extrapolation, and lag saturation 534ms
   ✓ BudgetOverview Page Component > renders missing baseline message and Retry Baseline button when variance status is missing_baseline 714ms
   ✓ BudgetOverview Page Component > invokes retry baseline API when Retry Baseline button is clicked 301ms
 ✓ src/test/ActivityCalendar.test.jsx (2 tests) 2465ms
   ✓ ActivityCalendarPage Component > renders 13-month grid with activity codes and greys out invalid days 1673ms
   ✓ ActivityCalendarPage Component > opens day details modal when clicking on a day with expenses 783ms
stderr | src/test/VoiceExpenseEntryWhisper.test.jsx > VoiceExpenseEntry - Whisper Mode Plumbing Tests (TASK W1) > falls back to typed entry and preserves pending items when the speech service returns 503
Whisper transcription error, falling back to typed entry: Error: Voice service unavailable. Python Whisper service is offline.
    at handleWhisperTranscription (C:\Users\MSI\Desktop\Research\Profit Folder\Aswanna\client\src\components\VoiceExpenseEntry.jsx:393:15)
    at MockMediaRecorder.recorder.onstop (C:\Users\MSI\Desktop\Research\Profit Folder\Aswanna\client\src\components\VoiceExpenseEntry.jsx:612:11)

 ✓ src/test/VoiceExpenseEntryWhisper.test.jsx (3 tests) 3311ms
   ✓ VoiceExpenseEntry - Whisper Mode Plumbing Tests (TASK W1) > records audio with MediaRecorder and invokes /api/voice/transcribe on stop 1131ms
   ✓ VoiceExpenseEntry - Whisper Mode Plumbing Tests (TASK W1) > marks items as asr_low_confidence when avg_logprob is below threshold and clears on Accept 1429ms
   ✓ VoiceExpenseEntry - Whisper Mode Plumbing Tests (TASK W1) > falls back to typed entry and preserves pending items when the speech service returns 503 744ms
 ✓ src/test/ExpenseForm.test.jsx (4 tests) 5241ms
   ✓ ExpenseForm Unit & Integration Tests > toggles no_work dayStatus hiding cost sections 2115ms
   ✓ ExpenseForm Unit & Integration Tests > adds and removes repeatable input lines 1365ms
   ✓ ExpenseForm Unit & Integration Tests > displays mapped server field error next to activity select on submission failure 1747ms
 ✓ src/test/SetupWizard.test.jsx (10 tests) 6643ms
   ✓ SetupWizard Component Tests per Step > Step 1: Farmer Profile > validates required name field 1462ms
   ✓ SetupWizard Component Tests per Step > Step 1: Farmer Profile > rejects future date of birth 590ms
   ✓ SetupWizard Component Tests per Step > Step 1: Farmer Profile > validates NIC format (9 digits + V/X or 12 digits) 633ms
   ✓ SetupWizard Component Tests per Step > Step 1: Farmer Profile > validates phone format (10 digits starting with 0) 854ms
   ✓ SetupWizard Component Tests per Step > Step 2: Machinery Owned > allows empty machinery list and navigates on Next 429ms
   ✓ SetupWizard Component Tests per Step > Step 2: Machinery Owned > supports adding repeatable machinery rows and validates required purchase year if filled 711ms
   ✓ SetupWizard Component Tests per Step > Step 3: Land Details > requires at least one land with valid landCode and extent 434ms
   ✓ SetupWizard Component Tests per Step > Step 3: Land Details > detects duplicate landCode in repeatable land rows 828ms
   ✓ SetupWizard Component Tests per Step > Step 4: Start Cultivation Cycle > creates and activates cycle, displaying baselineStatus 399ms
 ✓ src/test/VoiceExpenseEntry.test.jsx (17 tests) 10200ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 2. Typed text path (no mic) -> extraction -> pending table 1585ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 3. Three-expense example from problem statement gives 3 rows and total 4500.00 1106ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 4. Edit a row -> recalculates total and subtotals 715ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 5. Delete a row -> recalculates 592ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 6. Row with status needs_review -> Confirm button disabled with warning message 528ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 7. Repeated tap on Confirm while save is in flight does not POST twice 424ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 8. Partial failure: 2 of 3 succeed, 1 fails -> table keeps only the failed row and does not re-save successes on retry 948ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 9. SpeechRecognition permission denied -> surfaces error, leaves typed fallback intact 457ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 10. Follow-up command: ambiguity never modifies a row until user taps a choice 764ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 11. Follow-up command: undo restores previous pending rows 655ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 12. Follow-up command: query displays answer without mutating rows 446ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 13. Follow-up command: add keeps existing pending rows (appends without replacing) 443ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 14. Unsaved pending rows survive an unrecognized command or notice 417ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 16. Review UI (TASK V5): highlights needs_review rows with plain-word reasons in English and Sinhala 336ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 17. Implausible amount override (TASK V5.1): "accept amount" requires explicit tap and is never applied automatically 487ms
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

 ✓ src/test/asrConfidence.test.js (5 tests) 63ms
 ✓ src/test/ForecastCard.test.jsx (6 tests) 495ms
 ✓ src/test/CycleSummary.test.jsx (3 tests) 1341ms
   ✓ CycleSummaryPage Component > renders summary tiles and shows profit when sales exist 477ms
   ✓ CycleSummaryPage Component > handles Close Cycle with confirmation dialog 762ms
 ✓ src/test/CycleNotes.test.jsx (3 tests) 1242ms
   ✓ CycleNotesPage Component > renders notes form generated from schema with existing notes 391ms
   ✓ CycleNotesPage Component > submits updated notes successfully 741ms
 ✓ src/test/FilterBar.test.jsx (5 tests) 755ms
   ✓ FilterBar > calls setFilters with correct category on category change 349ms
 ✓ src/test/StatusBadge.test.jsx (8 tests) 293ms
 ✓ src/test/CostImpactCard.test.jsx (3 tests) 1781ms
   ✓ CostImpactCard Component in ExpenseForm > renders Cost Impact Summary section 806ms
   ✓ CostImpactCard Component in ExpenseForm > shows full predicted total, expected-to-date, variance %, and tier badge as separate values 553ms
   ✓ CostImpactCard Component in ExpenseForm > renders category expected-to-date and dynamic inline warning above +15% 417ms
 ✓ src/test/HarvestSales.test.jsx (3 tests) 2644ms
   ✓ HarvestSales Component > renders harvest and sales sections with computed totals 869ms
   ✓ HarvestSales Component > submits a new harvest round 1193ms
   ✓ HarvestSales Component > triggers soft delete and toast undo callback on harvest delete 573ms
stderr | src/test/DailyCostTrackerHub.test.jsx > DailyCostTrackerHub Page > renders all 5 numbered sections
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

 ✓ src/test/DailyCostTrackerHub.test.jsx (4 tests) 1593ms
   ✓ DailyCostTrackerHub Page > renders all 5 numbered sections 596ms
   ✓ DailyCostTrackerHub Page > displays summary tiles including remaining budget and status badge 407ms
   ✓ DailyCostTrackerHub Page > renders quick action buttons: Add New Expense and View All Expenses 404ms
 ✓ src/test/AlertsPage.test.jsx (4 tests) 1434ms
   ✓ AlertsPage Component > renders alerts header and overspend alert cards 683ms
   ✓ AlertsPage Component > renders severity and resolved status filter dropdowns in the UI 447ms
 ✓ src/test/formatters.test.js (11 tests) 91ms
 ✓ src/test/i18n.test.js (3 tests) 61ms
 ✓ src/test/receiptDraft.test.js (9 tests) 15ms

 Test Files  24 passed (24)
      Tests  141 passed (141)
   Start at  00:32:38
   Duration  35.89s (transform 12.12s, setup 28.77s, collect 63.01s, tests 52.73s, environment 130.82s, prepare 26.62s)

client test exit code: 0

```

### Latest imported client npm test, including the dedicated receipt-page regression

Command exit code: **0**

```text

> client@1.0.0 test
> vitest run


 RUN  v2.1.9 C:/Users/MSI/Desktop/Research/Profit Folder/Aswanna/client

stderr | src/test/ActivityCalendar.test.jsx > ActivityCalendarPage Component > renders 13-month grid with activity codes and greys out invalid days
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

stderr | src/test/VoiceDatasetCollection.test.jsx > VoiceDatasetCollectionPage Component (Phase 2) > renders consent confirmation card when participant has not yet consented
react-i18next:: useTranslation: You will need to pass in an i18next instance by using initReactI18next { code: 'NO_I18NEXT_INSTANCE' }

 ✓ src/test/deleteUndo.test.jsx (7 tests) 762ms
stderr | src/test/SetupWizard.test.jsx > SetupWizard Component Tests per Step > Step 1: Farmer Profile > validates required name field
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

 ✓ src/test/ActivityCalendar.test.jsx (2 tests) 1868ms
   ✓ ActivityCalendarPage Component > renders 13-month grid with activity codes and greys out invalid days 1224ms
   ✓ ActivityCalendarPage Component > opens day details modal when clicking on a day with expenses 639ms
 ✓ src/test/validation.test.jsx (7 tests) 1932ms
   ✓ Validation UI and i18n Integration > renders inline validation error messages in English 579ms
   ✓ Validation UI and i18n Integration > renders and dismisses WarningBanner with translated keys 568ms
stdout | src/test/VoiceExpenseEntryWhisper.test.jsx > VoiceExpenseEntry - Whisper Mode Plumbing Tests (TASK W1) > records audio with MediaRecorder and invokes /api/voice/transcribe on stop
[ASR Confidence Check] {
  meanAvgLogprob: -0.3,
  maxNoSpeechProb: 0.05,
  minAvgLogprobThreshold: -1,
  maxNoSpeechThreshold: 0.6,
  flagged: false,
  thresholdOrigin: 'library defaults, NOT tuned'
}

 ✓ src/test/CropRecommendation.test.jsx (6 tests) 2851ms
   ✓ CropRecommendation Page Component > renders recommendation header and all numbered sections 934ms
   ✓ CropRecommendation Page Component > renders ranked crop cards with reliability badges and plain language reasons 603ms
   ✓ CropRecommendation Page Component > renders district, season, and irrigation filter dropdown selectors 567ms
   ✓ CropRecommendation Page Component > renders cost interval and data quality / low confidence badges 417ms
stdout | src/test/VoiceExpenseEntryWhisper.test.jsx > VoiceExpenseEntry - Whisper Mode Plumbing Tests (TASK W1) > marks items as asr_low_confidence when avg_logprob is below threshold and clears on Accept
[ASR Confidence Check] {
  meanAvgLogprob: -1.4,
  maxNoSpeechProb: 0.05,
  minAvgLogprobThreshold: -1,
  maxNoSpeechThreshold: 0.6,
  flagged: true,
  thresholdOrigin: 'library defaults, NOT tuned'
}

 ✓ src/test/VoiceDatasetCollection.test.jsx (5 tests) 2794ms
   ✓ VoiceDatasetCollectionPage Component (Phase 2) > renders consent confirmation card when participant has not yet consented 1173ms
   ✓ VoiceDatasetCollectionPage Component (Phase 2) > enables submission when consent is checked and transitions to recording interface 506ms
   ✓ VoiceDatasetCollectionPage Component (Phase 2) > allows switching between Prompted Speech and Natural Speech modes 423ms
   ✓ VoiceDatasetCollectionPage Component (Phase 2) > allows participant to open revocation modal and withdraw consent 543ms
 ✓ src/test/BillScan.test.jsx (6 tests) 1731ms
   ✓ Bill Scan Client Integration Tests (TASK BILL-4 & BILL-4b) > 1. Hides Scan Bill button when VITE_BILL_SCAN is off / unset 377ms
   ✓ Bill Scan Client Integration Tests (TASK BILL-4 & BILL-4b) > 3. Renders single row into review table from a mocked bill-scan response 357ms
   ✓ Bill Scan Client Integration Tests (TASK BILL-4 & BILL-4b) > 6. client: Save disabled until Accept, nothing saved before confirm, no img element or object URL left after processing 494ms
stderr | src/test/ExpenseForm.test.jsx > ExpenseForm Unit & Integration Tests > toggles no_work dayStatus hiding cost sections
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

stderr | src/test/VoiceExpenseEntryWhisper.test.jsx > VoiceExpenseEntry - Whisper Mode Plumbing Tests (TASK W1) > falls back to typed entry and preserves pending items when the speech service returns 503
Whisper transcription error, falling back to typed entry: Error: Voice service unavailable. Python Whisper service is offline.
    at handleWhisperTranscription (C:\Users\MSI\Desktop\Research\Profit Folder\Aswanna\client\src\components\VoiceExpenseEntry.jsx:393:15)
    at MockMediaRecorder.recorder.onstop (C:\Users\MSI\Desktop\Research\Profit Folder\Aswanna\client\src\components\VoiceExpenseEntry.jsx:612:11)

 ✓ src/test/VoiceExpenseEntryWhisper.test.jsx (3 tests) 2843ms
   ✓ VoiceExpenseEntry - Whisper Mode Plumbing Tests (TASK W1) > records audio with MediaRecorder and invokes /api/voice/transcribe on stop 1075ms
   ✓ VoiceExpenseEntry - Whisper Mode Plumbing Tests (TASK W1) > marks items as asr_low_confidence when avg_logprob is below threshold and clears on Accept 964ms
   ✓ VoiceExpenseEntry - Whisper Mode Plumbing Tests (TASK W1) > falls back to typed entry and preserves pending items when the speech service returns 503 799ms
 ✓ src/test/BudgetOverview.test.jsx (7 tests) 3118ms
   ✓ BudgetOverview Page Component > renders Cost Impact Summary title and KPI section 364ms
   ✓ BudgetOverview Page Component > renders category variance table with status badges and estimated split badge 655ms
   ✓ BudgetOverview Page Component > renders SO1 prediction interval panel and within-interval information badge 453ms
   ✓ BudgetOverview Page Component > renders SO1 metadata banners for low confidence, extrapolation, and lag saturation 557ms
   ✓ BudgetOverview Page Component > renders missing baseline message and Retry Baseline button when variance status is missing_baseline 732ms
   ✓ BudgetOverview Page Component > invokes retry baseline API when Retry Baseline button is clicked 323ms
 ✓ src/test/ExpenseForm.test.jsx (4 tests) 4396ms
   ✓ ExpenseForm Unit & Integration Tests > toggles no_work dayStatus hiding cost sections 1757ms
   ✓ ExpenseForm Unit & Integration Tests > adds and removes repeatable input lines 1289ms
   ✓ ExpenseForm Unit & Integration Tests > displays mapped server field error next to activity select on submission failure 1337ms
 ✓ src/test/SetupWizard.test.jsx (10 tests) 6379ms
   ✓ SetupWizard Component Tests per Step > Step 1: Farmer Profile > validates required name field 1287ms
   ✓ SetupWizard Component Tests per Step > Step 1: Farmer Profile > rejects future date of birth 464ms
   ✓ SetupWizard Component Tests per Step > Step 1: Farmer Profile > validates NIC format (9 digits + V/X or 12 digits) 705ms
   ✓ SetupWizard Component Tests per Step > Step 1: Farmer Profile > validates phone format (10 digits starting with 0) 828ms
   ✓ SetupWizard Component Tests per Step > Step 2: Machinery Owned > allows empty machinery list and navigates on Next 379ms
   ✓ SetupWizard Component Tests per Step > Step 2: Machinery Owned > supports adding repeatable machinery rows and validates required purchase year if filled 848ms
   ✓ SetupWizard Component Tests per Step > Step 3: Land Details > requires at least one land with valid landCode and extent 375ms
   ✓ SetupWizard Component Tests per Step > Step 3: Land Details > computes live acres when extentValue and unit change 412ms
   ✓ SetupWizard Component Tests per Step > Step 3: Land Details > detects duplicate landCode in repeatable land rows 816ms
 ✓ src/test/VoiceExpenseEntry.test.jsx (17 tests) 9117ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 2. Typed text path (no mic) -> extraction -> pending table 1752ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 3. Three-expense example from problem statement gives 3 rows and total 4500.00 837ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 4. Edit a row -> recalculates total and subtotals 617ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 5. Delete a row -> recalculates 550ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 6. Row with status needs_review -> Confirm button disabled with warning message 454ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 7. Repeated tap on Confirm while save is in flight does not POST twice 593ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 8. Partial failure: 2 of 3 succeed, 1 fails -> table keeps only the failed row and does not re-save successes on retry 878ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 9. SpeechRecognition permission denied -> surfaces error, leaves typed fallback intact 313ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 10. Follow-up command: ambiguity never modifies a row until user taps a choice 665ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 11. Follow-up command: undo restores previous pending rows 470ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 12. Follow-up command: query displays answer without mutating rows 344ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 13. Follow-up command: add keeps existing pending rows (appends without replacing) 336ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 14. Unsaved pending rows survive an unrecognized command or notice 402ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 16. Review UI (TASK V5): highlights needs_review rows with plain-word reasons in English and Sinhala 324ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 17. Implausible amount override (TASK V5.1): "accept amount" requires explicit tap and is never applied automatically 309ms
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

 ✓ src/test/asrConfidence.test.js (5 tests) 43ms
 ✓ src/test/ForecastCard.test.jsx (6 tests) 734ms
   ✓ ForecastCard Component > renders loading skeleton when isLoading is true 472ms
 ✓ src/test/CycleSummary.test.jsx (3 tests) 1931ms
   ✓ CycleSummaryPage Component > renders summary tiles and shows profit when sales exist 1096ms
   ✓ CycleSummaryPage Component > handles Close Cycle with confirmation dialog 720ms
 ✓ src/test/CycleNotes.test.jsx (3 tests) 1573ms
   ✓ CycleNotesPage Component > renders notes form generated from schema with existing notes 656ms
   ✓ CycleNotesPage Component > submits updated notes successfully 786ms
 ✓ src/test/FilterBar.test.jsx (5 tests) 875ms
   ✓ FilterBar > calls setFilters when search input changes 373ms
   ✓ FilterBar > calls setFilters with correct category on category change 377ms
 ✓ src/test/CostImpactCard.test.jsx (3 tests) 1514ms
   ✓ CostImpactCard Component in ExpenseForm > renders Cost Impact Summary section 726ms
   ✓ CostImpactCard Component in ExpenseForm > shows full predicted total, expected-to-date, variance %, and tier badge as separate values 520ms
 ✓ src/test/HarvestSales.test.jsx (3 tests) 2158ms
   ✓ HarvestSales Component > renders harvest and sales sections with computed totals 745ms
   ✓ HarvestSales Component > submits a new harvest round 993ms
   ✓ HarvestSales Component > triggers soft delete and toast undo callback on harvest delete 405ms
stderr | src/test/BillScanPage.test.jsx > Standalone receipt review page > keeps the scanned date and requires activity selection plus explicit confirmation before saving
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

stderr | src/test/DailyCostTrackerHub.test.jsx > DailyCostTrackerHub Page > renders all 5 numbered sections
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

 ✓ src/test/AlertsPage.test.jsx (4 tests) 1256ms
   ✓ AlertsPage Component > renders alerts header and overspend alert cards 434ms
   ✓ AlertsPage Component > renders severity and resolved status filter dropdowns in the UI 489ms
 ✓ src/test/StatusBadge.test.jsx (8 tests) 299ms
 ✓ src/test/BillScanPage.test.jsx (1 test) 1332ms
   ✓ Standalone receipt review page > keeps the scanned date and requires activity selection plus explicit confirmation before saving 1328ms
 ✓ src/test/DailyCostTrackerHub.test.jsx (4 tests) 1447ms
   ✓ DailyCostTrackerHub Page > renders all 5 numbered sections 501ms
   ✓ DailyCostTrackerHub Page > displays summary tiles including remaining budget and status badge 352ms
   ✓ DailyCostTrackerHub Page > renders quick action buttons: Add New Expense and View All Expenses 392ms
 ✓ src/test/formatters.test.js (11 tests) 57ms
 ✓ src/test/i18n.test.js (3 tests) 48ms
 ✓ src/test/receiptDraft.test.js (9 tests) 12ms

 Test Files  25 passed (25)
      Tests  142 passed (142)
   Start at  00:39:14
   Duration  50.57s (transform 13.45s, setup 46.30s, collect 91.34s, tests 51.07s, environment 216.11s, prepare 38.96s)


```

### Receipt service pytest

Command exit code: **0**

```text
......................................................                   [100%]
54 passed in 9.06s

```

### Same-origin bridge pytest

Command exit code: **0**

```text
....                                                                     [100%]
4 passed in 9.31s

```

### Live HTTP and imported model checks

Command exit code: **0**

```text
{"service": "Aswanna", "static_assets": 2, "protected_endpoints": 7, "status": "passed"}
{"imported_cost_baseline": "passed", "predicted_cost": 549627.5}

```

### Imported client production build

Command exit code: **0**

```text

> aswanna@1.0.0 build:integrated
> npm run build --workspace=client -- --mode integrated


> client@1.0.0 build
> vite build --mode integrated

vite v5.4.21 building for integrated...
transforming...
../node_modules/zod/v4/core/util.js (400:0): A comment

"// Wrapped in a `@__PURE__` IIFE: esbuild never tree-shakes a top-level initializer that contains a member access on `Number`, so the bare object literal survived into every bundle."

in "../node_modules/zod/v4/core/util.js" contains an annotation that Rollup cannot interpret due to the position of the comment. The comment will be removed to avoid issues.
../node_modules/zod/v4/core/regexes.js (74:0): A comment

"/** Anchors a pattern source. The interpolation lives here rather than at the call site because
 * esbuild will not drop a `@__PURE__` call whose own argument interpolates a variable, but it
 * will drop `anchor(dateSource)`. Keeping it inline pinned `date` into every bundle. */"

in "../node_modules/zod/v4/core/regexes.js" contains an annotation that Rollup cannot interpret due to the position of the comment. The comment will be removed to avoid issues.
✓ 2397 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                               0.85 kB │ gzip:   0.47 kB
dist/assets/index-n0OYM0LW.css               40.65 kB │ gzip:   7.47 kB
dist/assets/VoiceCapturePage-ClY9xbWr.js     21.52 kB │ gzip:   5.89 kB
dist/assets/index-DetE6oEf.js             1,168.43 kB │ gzip: 334.08 kB

(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rollupOptions.output.manualChunks to improve chunking: https://rollupjs.org/configuration-options/#output-manualchunks
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.
✓ built in 56.08s

```

### Main frontend production build

Command exit code: **0**

```text
vite v8.3.3 building client environment for production...
transforming...
✓ 3291 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                  1.25 kB │ gzip:   0.70 kB
dist/assets/aswenna-logo-white-CTWGE5Hj.png     78.58 kB
dist/assets/CocReportsPage-Bomjm49N.css          7.34 kB │ gzip:   2.13 kB
dist/assets/ModelRegistryPage-CInCJEiO.css       7.48 kB │ gzip:   1.96 kB
dist/assets/HomePage-BZyKL0IB.css               13.65 kB │ gzip:   3.35 kB
dist/assets/CostEstimatorPage-Cx70rB6D.css      21.63 kB │ gzip:   3.94 kB
dist/assets/AdvisoryPage-8xPMfs8h.css           23.56 kB │ gzip:   5.65 kB
dist/assets/PriceForecastPage-BVVTnwaQ.css      28.76 kB │ gzip:   5.26 kB
dist/assets/JourneyPage-BmIYczfR.css            52.40 kB │ gzip:   8.82 kB
dist/assets/ResearchWorkspace-vLICB13o.css      60.83 kB │ gzip:   9.94 kB
dist/assets/index-52WCCWao.css                  76.54 kB │ gzip:  13.94 kB
dist/assets/minus-D_N71PTd.js                    0.14 kB │ gzip:   0.15 kB
dist/assets/plus-B4ZPX8mo.js                     0.18 kB │ gzip:   0.16 kB
dist/assets/clock-yo3NrvEB.js                    0.19 kB │ gzip:   0.18 kB
dist/assets/search-BKsstNOK.js                   0.20 kB │ gzip:   0.18 kB
dist/assets/trending-down-BF9ToqaE.js            0.20 kB │ gzip:   0.18 kB
dist/assets/play-D0iV1xJ8.js                     0.21 kB │ gzip:   0.19 kB
dist/assets/circle-check-EpRqaYEf.js             0.23 kB │ gzip:   0.20 kB
dist/assets/circle-check-big-F1wMejPE.js         0.24 kB │ gzip:   0.21 kB
dist/assets/upload-x9wWcsQY.js                   0.25 kB │ gzip:   0.20 kB
dist/assets/download-BEf6CTXj.js                 0.26 kB │ gzip:   0.21 kB
dist/assets/external-link-fY9ZGcO3.js            0.28 kB │ gzip:   0.21 kB
dist/assets/circle-question-mark-DQ2NbqOd.js     0.31 kB │ gzip:   0.24 kB
dist/assets/book-open-BbrVhxYt.js                0.31 kB │ gzip:   0.24 kB
dist/assets/vanilla-DZJGj1NY.js                  0.32 kB │ gzip:   0.23 kB
dist/assets/triangle-alert-C4CKQWJo.js           0.32 kB │ gzip:   0.24 kB
dist/assets/leaf-BIiA-wWJ.js                     0.33 kB │ gzip:   0.25 kB
dist/assets/x-DSwJMRAG.js                        0.33 kB │ gzip:   0.23 kB
dist/assets/fuel-P4cu3iqH.js                     0.34 kB │ gzip:   0.24 kB
dist/assets/shield-check-LhMOdZcQ.js             0.34 kB │ gzip:   0.26 kB
dist/assets/grid-3x3-sFStYWNu.js                 0.35 kB │ gzip:   0.24 kB
dist/assets/store-DzlKs4eN.js                    0.52 kB │ gzip:   0.30 kB
dist/assets/printer-CeUneQn1.js                  0.55 kB │ gzip:   0.34 kB
dist/assets/cpu-DO1vy7O7.js                      0.67 kB │ gzip:   0.30 kB
dist/assets/layers-BzLCemqr.js                   0.71 kB │ gzip:   0.38 kB
dist/assets/react-CpqFUHG7.js                    0.80 kB │ gzip:   0.51 kB
dist/assets/rotate-ccw-C9M3FgMX.js               0.88 kB │ gzip:   0.46 kB
dist/assets/shield-alert-CXWbvC5J.js             1.05 kB │ gzip:   0.52 kB
dist/assets/refresh-cw-CIXFVHl8.js               1.07 kB │ gzip:   0.54 kB
dist/assets/AswannaWorkspace-Cvril1jQ.js         2.10 kB │ gzip:   1.10 kB
dist/assets/costStore-CkhByQ97.js                2.51 kB │ gzip:   1.04 kB
dist/assets/LogisticsPage-ZHCZrvlu.js            3.33 kB │ gzip:   1.11 kB
dist/assets/calculatorStore-Cp6V6OAg.js          4.51 kB │ gzip:   1.85 kB
dist/assets/advisory_data-CTFr8jeJ.js           18.79 kB │ gzip:   3.99 kB
dist/assets/AdvisoryPage-CtiM4Ji7.js            51.51 kB │ gzip:  16.42 kB
dist/assets/PriceForecastPage-D00yVOf0.js       58.25 kB │ gzip:  15.60 kB
dist/assets/jsx-runtime-Ds_o9BMb.js             61.12 kB │ gzip:  17.36 kB
dist/assets/FieldScene-DmCG0d9c.js              64.93 kB │ gzip:  19.23 kB
dist/assets/ModelRegistryPage-BBw7lUwz.js       69.87 kB │ gzip:  15.03 kB
dist/assets/CostEstimatorPage-mcoc4W7b.js       70.14 kB │ gzip:  16.65 kB
dist/assets/ProfitCalculatorPage-DBMCLtpY.js   114.66 kB │ gzip:  29.20 kB
dist/assets/HomePage-ZI0HiMun.js               184.25 kB │ gzip:  63.47 kB
dist/assets/ResearchWorkspace-lmgi0HZP.js      218.53 kB │ gzip:  52.76 kB
dist/assets/cropDistricts-BJlahIF6.js          226.45 kB │ gzip:  72.99 kB
dist/assets/index-DHgezuux.js                  235.07 kB │ gzip:  75.23 kB
dist/assets/CocReportsPage-CQGVLAEi.js         335.20 kB │ gzip:  49.84 kB
dist/assets/JourneyPage-XMe6r467.js            544.65 kB │ gzip:  89.84 kB
dist/assets/si-BGNEBvI4.js                     732.93 kB │ gzip: 184.40 kB
dist/assets/ta-tvrDssGL.js                     831.73 kB │ gzip: 193.10 kB
dist/assets/react-three-fiber.esm-D05OTzoT.js  910.25 kB │ gzip: 241.21 kB

[plugin builtin:vite-reporter] 
(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rolldownOptions.output.codeSplitting to improve chunking: https://rolldown.rs/reference/OutputOptions.codeSplitting
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.
✓ built in 14.15s
[33m[PLUGIN_TIMINGS] [0mJavaScript callbacks ran for 2.5s of this 14.1s build (18%).
1 callback is listed without a time. Its calls overlapped, so the time inside one call includes work from other calls. To find its cost, profile the build with `node --cpu-prof`:
  - plugin vite:css transform (14 calls)
See https://rolldown.rs/reference/InputOptions.checks#bundlertimings for more details.


```

### Sinhala label and locale parity check

Command exit code: **0**

```text

> aswanna@1.0.0 check:sinhala
> node shared/scripts/checkSinhala.js

✅ All Sinhala label & locale key parity checks passed successfully.

```
