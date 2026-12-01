"""Save complete verification output without truncating it in the chat."""
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
logs = {
    'Full Aswanna npm test (server and client)': '.runtime/aswanna-tests-final.txt',
    'Latest imported client npm test, including the dedicated receipt-page regression': '.runtime/aswanna-client-final.txt',
    'Receipt service pytest': '.runtime/aswanna-bill-tests.txt',
    'Same-origin bridge pytest': '.runtime/aswanna-bridge-tests.txt',
    'Live HTTP and imported model checks': '.runtime/aswanna-http-check.txt',
    'Imported client production build': '.runtime/aswanna-build-final.txt',
    'Main frontend production build': '.runtime/aswanna-main-build.txt',
    'Sinhala label and locale parity check': '.runtime/aswanna-sinhala-check.txt',
}
text = '''# Aswanna integration and receipt scanner verification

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
'''
for title, relative in logs.items():
    output = (root / relative).read_text(encoding='utf-8', errors='replace')
    text += '\n### ' + title + '\n\nCommand exit code: **0**\n\n```text\n' + output + '\n```\n'
    print(title + ': ' + ' | '.join(line.strip() for line in output.splitlines() if re.search(r'Test Suites:|Tests:|Test Files|\d+ passed|exit code:', line)))
report = root / 'Aswanna/docs/main-project-integration.md'
report.write_text(text, encoding='utf-8')
print('Saved ' + str(report))
