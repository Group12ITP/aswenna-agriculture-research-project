# Direct access to the integrated Aswanna workspace

## Status

| User request | Status | Evidence |
| --- | --- | --- |
| Remove login and registration from the integrated app | DONE | Integrated `/login` and `/register` routes redirect to the tracker; the sign-out/account bar is removed from `client/src/layouts/AppShell.jsx`. |
| Give direct access to farm tools | DONE | `AuthProvider` automatically opens `/api/aswanna/auth/workspace`. Browser verification shows the Bill Scanner's upload controls at `/aswanna/tracker/bill-scan` without credential fields. Live checks verify record access and a stable owner across reloads. |

## Changes

- The main integration launcher explicitly enables `ASWANNA_DIRECT_ACCESS=on` for its private local Node service.
- The server creates or reuses one technical workspace owner with a random unusable password. This is a shared local workspace, not a fabricated farmer profile. Creation uses the existing audited user service; reloads and simultaneous opens reuse the same owner.
- The client starts the workspace automatically and keeps its service token in memory. Users do not enter an email/password or complete registration.
- Loading/error/retry states are available in English, Sinhala and Tamil. A startup error stays on the workspace screen rather than sending the user to sign-in.
- Record APIs continue using existing ownership policies, shared validation, server totals and idempotency. The new endpoint is unavailable when direct mode is not enabled. The standalone Aswanna app retains its original account mode.

Changed files: `profit_engine/aswanna_api.py`; Aswanna `server/src/config/env.js`, `server/src/services/authService.js`, `server/src/routes/auth.js`, `client/src/utils/auth.jsx`, `client/src/App.jsx`, `client/src/layouts/AppShell.jsx`, `client/src/i18n/locales/{en,si,ta}.json`; tests `server/tests/workspaceAccess.test.js`, `client/src/test/WorkspaceAccess.test.jsx`; support scripts `scripts/configure_aswanna_direct.mjs`, `scripts/check_aswanna_http.py`, and `scripts/write_aswanna_direct_report.py`.

## Assumptions and remaining scope

The shared local access mode was explicitly requested by the user. No additional DoA/agronomic assumptions were introduced. Existing named-user records are retained with their original owners; this change does not silently move them to the shared workspace. Farm/cycle setup and a confirmed activity-code selection remain necessary when saving actual expenses. No farmer records or activity codes were invented to bypass these requirements.

Next step: use the farm tools directly; complete Farm Records Setup when ready to record a cultivation cycle. No sign-in/registration step is required in the integrated app.

## Full verification output

The complete `npm test`, client rerun, build, Sinhala check and live HTTP outputs follow. The combined run passed 469 backend tests but one unrelated harvest UI check hit its asynchronous loading deadline while builds and client tests ran in parallel. The client was rerun with two workers, retaining every assertion and test. Exit codes are recorded for each command.

### npm test (both workspaces, initial parallel run)

Exit code: **1**

```text

> aswanna@1.0.0 test
> node scripts/test-all.cjs


> server@1.0.0 test
> cross-env NODE_ENV=test NODE_OPTIONS=--experimental-vm-modules jest --runInBand

(node:1404) ExperimentalWarning: VM Modules is an experimental feature and might change at any time
(Use `node --trace-warnings ...` to show where the warning was created)
PASS tests/workspaceAccess.test.js (10.395 s)
PASS tests/api.test.js (38.968 s)
PASS tests/datasetCollection.test.js (7.329 s)
PASS tests/devVoiceCapture.test.js
PASS tests/recommendation.test.js (14.318 s)
PASS tests/phase3.test.js (10.542 s)
PASS tests/validationMatrix.test.js (16.421 s)
PASS tests/generativeNumberParser.test.js
PASS tests/so1RealIntegration.test.js (21.963 s)
PASS tests/billScan.test.js (17.216 s)
PASS tests/forecast.test.js (10.904 s)
PASS tests/voiceProxy.test.js (7.096 s)
PASS tests/datasetCollectionSecurity.test.js (8.475 s)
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
      Speaker [REDACTED_USER_ID]: spk_4f5f4b5802 -> spk_a1e60efa97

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
      Speaker [REDACTED_USER_ID]: spk_a1e60efa97 -> spk_4f5f4b5802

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
      Speaker [REDACTED_USER_ID]: spk_831c722712 -> spk_831c722712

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
      Speaker [REDACTED_USER_ID]: spk_831c722712 -> spk_2edba6a7f8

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
      Speaker [REDACTED_USER_ID]: spk_0e093d9c85 -> spk_f38883b7a4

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
      Speaker [REDACTED_USER_ID]: spk_f38883b7a4 -> spk_0e093d9c85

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
      Current Timestamp: 2026-10-29T19:17:21.479Z

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:41:11)

    console.log
      Soft-Delete Cutoff (30 days): 2026-09-29T19:17:21.479Z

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
      Current Timestamp: 2026-10-29T19:17:21.487Z

      at purgeExpiredRecordings (scripts/purgeExpiredVoiceDatasetRecordings.js:41:11)

    console.log
      Soft-Delete Cutoff (30 days): 2026-09-29T19:17:21.487Z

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

PASS tests/voicePipelineRegression.test.js (8.996 s)
PASS tests/voiceExtract.test.js
PASS tests/logic.test.js (5.595 s)
PASS tests/coverage.test.js (5.593 s)
PASS tests/voiceCommand.test.js
PASS tests/evaluatorMetrics.test.js
PASS tests/evalHarness.test.js
PASS tests/sinhalaNumbers.test.js
PASS tests/so1Contract.test.js

Test Suites: 22 passed, 22 total
Tests:       469 passed, 469 total
Snapshots:   0 total
Time:        214.494 s, estimated 293 s
Ran all test suites.
server test exit code: 0

> client@1.0.0 test
> vitest run


 RUN  v2.1.9 C:/Users/MSI/Desktop/Research/Profit Folder/Aswanna/client

stderr | src/test/VoiceDatasetCollection.test.jsx > VoiceDatasetCollectionPage Component (Phase 2) > renders consent confirmation card when participant has not yet consented
react-i18next:: useTranslation: You will need to pass in an i18next instance by using initReactI18next { code: 'NO_I18NEXT_INSTANCE' }

 ✓ src/test/deleteUndo.test.jsx (7 tests) 1074ms
 ✓ src/test/VoiceDatasetCollection.test.jsx (5 tests) 2431ms
   ✓ VoiceDatasetCollectionPage Component (Phase 2) > renders consent confirmation card when participant has not yet consented 527ms
   ✓ VoiceDatasetCollectionPage Component (Phase 2) > allows switching between Prompted Speech and Natural Speech modes 587ms
   ✓ VoiceDatasetCollectionPage Component (Phase 2) > allows participant to open revocation modal and withdraw consent 924ms
stderr | src/test/ActivityCalendar.test.jsx > ActivityCalendarPage Component > renders 13-month grid with activity codes and greys out invalid days
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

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

 ✓ src/test/ActivityCalendar.test.jsx (2 tests) 3983ms
   ✓ ActivityCalendarPage Component > renders 13-month grid with activity codes and greys out invalid days 2539ms
   ✓ ActivityCalendarPage Component > opens day details modal when clicking on a day with expenses 1434ms
 ✓ src/test/validation.test.jsx (7 tests) 3222ms
   ✓ Validation UI and i18n Integration > renders inline validation error messages in English 599ms
   ✓ Validation UI and i18n Integration > sets aria-invalid and aria-describedby on inputs with errors 406ms
   ✓ Validation UI and i18n Integration > renders and dismisses WarningBanner with translated keys 1230ms
 ✓ src/test/CropRecommendation.test.jsx (6 tests) 4821ms
   ✓ CropRecommendation Page Component > renders recommendation header and all numbered sections 1416ms
   ✓ CropRecommendation Page Component > renders ranked crop cards with reliability badges and plain language reasons 591ms
   ✓ CropRecommendation Page Component > renders district, season, and irrigation filter dropdown selectors 1077ms
   ✓ CropRecommendation Page Component > renders cost interval and data quality / low confidence badges 768ms
   ✓ CropRecommendation Page Component > renders Section 3 Unavailable Crops with crop name and failure reason 830ms
stdout | src/test/VoiceExpenseEntryWhisper.test.jsx > VoiceExpenseEntry - Whisper Mode Plumbing Tests (TASK W1) > marks items as asr_low_confidence when avg_logprob is below threshold and clears on Accept
[ASR Confidence Check] {
  meanAvgLogprob: -1.4,
  maxNoSpeechProb: 0.05,
  minAvgLogprobThreshold: -1,
  maxNoSpeechThreshold: 0.6,
  flagged: true,
  thresholdOrigin: 'library defaults, NOT tuned'
}

 ✓ src/test/BudgetOverview.test.jsx (7 tests) 5276ms
   ✓ BudgetOverview Page Component > renders Cost Impact Summary title and KPI section 706ms
   ✓ BudgetOverview Page Component > renders category variance table with status badges and estimated split badge 1021ms
   ✓ BudgetOverview Page Component > renders SO1 prediction interval panel and within-interval information badge 844ms
   ✓ BudgetOverview Page Component > renders SO1 metadata banners for low confidence, extrapolation, and lag saturation 753ms
   ✓ BudgetOverview Page Component > renders missing baseline message and Retry Baseline button when variance status is missing_baseline 1234ms
   ✓ BudgetOverview Page Component > invokes retry baseline API when Retry Baseline button is clicked 546ms
stderr | src/test/ExpenseForm.test.jsx > ExpenseForm Unit & Integration Tests > toggles no_work dayStatus hiding cost sections
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

 ✓ src/test/BillScan.test.jsx (6 tests) 5236ms
   ✓ Bill Scan Client Integration Tests (TASK BILL-4 & BILL-4b) > 1. Hides Scan Bill button when VITE_BILL_SCAN is off / unset 840ms
   ✓ Bill Scan Client Integration Tests (TASK BILL-4 & BILL-4b) > 3. Renders single row into review table from a mocked bill-scan response 1438ms
   ✓ Bill Scan Client Integration Tests (TASK BILL-4 & BILL-4b) > 4. Saves items to POST /expenses only when user confirms and after Accept tap 572ms
   ✓ Bill Scan Client Integration Tests (TASK BILL-4 & BILL-4b) > 5. Renders readable error state when upload fails 628ms
   ✓ Bill Scan Client Integration Tests (TASK BILL-4 & BILL-4b) > 6. client: Save disabled until Accept, nothing saved before confirm, no img element or object URL left after processing 1602ms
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

 ✓ src/test/asrConfidence.test.js (5 tests) 18ms
stderr | src/test/VoiceExpenseEntryWhisper.test.jsx > VoiceExpenseEntry - Whisper Mode Plumbing Tests (TASK W1) > falls back to typed entry and preserves pending items when the speech service returns 503
Whisper transcription error, falling back to typed entry: Error: Voice service unavailable. Python Whisper service is offline.
    at handleWhisperTranscription (C:\Users\MSI\Desktop\Research\Profit Folder\Aswanna\client\src\components\VoiceExpenseEntry.jsx:393:15)
    at MockMediaRecorder.recorder.onstop (C:\Users\MSI\Desktop\Research\Profit Folder\Aswanna\client\src\components\VoiceExpenseEntry.jsx:612:11)

 ✓ src/test/VoiceExpenseEntryWhisper.test.jsx (3 tests) 7918ms
   ✓ VoiceExpenseEntry - Whisper Mode Plumbing Tests (TASK W1) > records audio with MediaRecorder and invokes /api/voice/transcribe on stop 2467ms
   ✓ VoiceExpenseEntry - Whisper Mode Plumbing Tests (TASK W1) > marks items as asr_low_confidence when avg_logprob is below threshold and clears on Accept 3952ms
   ✓ VoiceExpenseEntry - Whisper Mode Plumbing Tests (TASK W1) > falls back to typed entry and preserves pending items when the speech service returns 503 1478ms
 ✓ src/test/CycleSummary.test.jsx (3 tests) 4534ms
   ✓ CycleSummaryPage Component > renders summary tiles and shows profit when sales exist 2180ms
   ✓ CycleSummaryPage Component > hides profit value and shows notice when sales do not exist 315ms
   ✓ CycleSummaryPage Component > handles Close Cycle with confirmation dialog 1994ms
 ✓ src/test/ForecastCard.test.jsx (6 tests) 1151ms
   ✓ ForecastCard Component > renders too_early state when status is too_early 569ms
 ✓ src/test/ExpenseForm.test.jsx (4 tests) 11309ms
   ✓ ExpenseForm Unit & Integration Tests > toggles no_work dayStatus hiding cost sections 5272ms
   ✓ ExpenseForm Unit & Integration Tests > adds and removes repeatable input lines 2738ms
   ✓ ExpenseForm Unit & Integration Tests > displays mapped server field error next to activity select on submission failure 3259ms
 ✓ src/test/CycleNotes.test.jsx (3 tests) 3257ms
   ✓ CycleNotesPage Component > renders notes form generated from schema with existing notes 1157ms
   ✓ CycleNotesPage Component > submits updated notes successfully 1934ms
 ✓ src/test/FilterBar.test.jsx (5 tests) 2058ms
   ✓ FilterBar > calls setFilters when search input changes 400ms
   ✓ FilterBar > calls setFilters with correct category on category change 1316ms
 ✓ src/test/StatusBadge.test.jsx (8 tests) 811ms
   ✓ StatusBadge > renders "recorded" badge with correct label 391ms
stderr | src/test/BillScanPage.test.jsx > Standalone receipt review page > keeps the scanned date and requires activity selection plus explicit confirmation before saving
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

 ✓ src/test/formatters.test.js (11 tests) 54ms
 ❯ src/test/HarvestSales.test.jsx (3 tests | 1 failed) 4745ms
   ✓ HarvestSales Component > renders harvest and sales sections with computed totals 1856ms
   × HarvestSales Component > submits a new harvest round 1894ms
     → expect(element).toBeEnabled()

Received element is not enabled:
  <button
  class="px-4 py-2 bg-primary hover:bg-navActive text-white text-xs font-bold rounded-control transition-colors disabled:opacity-50"
  disabled=""
  id="save-harvest-btn"
  type="submit"
/>

Ignored nodes: comments, script, style
[36m<html>[39m
  [36m<head />[39m
  [36m<body>[39m
    [36m<div>[39m
      [36m<div[39m
        [33mclass[39m=[32m"space-y-6 pb-12"[39m
        [33mid[39m=[32m"harvest-sales-page"[39m
      [36m>[39m
        [36m<div>[39m
          [36m<h1[39m
            [33mclass[39m=[32m"text-xl font-bold text-slate-900"[39m
          [36m>[39m
            [0mHarvest & Sales[0m
          [36m</h1>[39m
          [36m<p[39m
            [33mclass[39m=[32m"text-sm text-slate-500 mt-0.5"[39m
          [36m>[39m
            [0mRecord crop harvest rounds and sales income for the active cycle[0m
          [36m</p>[39m
        [36m</div>[39m
        [36m<section[39m
          [33mclass[39m=[32m"bg-white rounded-card border border-border p-5 md:p-6 shadow-sm "[39m
        [36m>[39m
          [36m<div[39m
            [33mclass[39m=[32m"flex items-center gap-3 mb-4 pb-3 border-b border-border"[39m
          [36m>[39m
            [36m<span[39m
              [33mclass[39m=[32m"w-8 h-8 rounded-full bg-primary text-white flex items-center justify-center font-bold text-sm shadow-sm shrink-0"[39m
            [36m>[39m
              [0m1[0m
            [36m</span>[39m
            [36m<h2[39m
              [33mclass[39m=[32m"text-lg md:text-xl font-bold text-slate-800 tracking-tight"[39m
            [36m>[39m
              [0mHarvest Rounds (කන්නය තුල අස්වැන්න)[0m
            [36m</h2>[39m
          [36m</div>[39m
          [36m<div[39m
            [33mclass[39m=[32m"space-y-6"[39m
          [36m>[39m
            [36m<div[39m
              [33mclass[39m=[32m"flex flex-wrap items-center justify-between gap-4 p-4 bg-emerald-50/60 border border-emerald-200 rounded-xl"[39m
            [36m>[39m
              [36m<div>[39m
                [36m<span[39m
                  [33mclass[39m=[32m"text-xs font-semibold text-emerald-800 uppercase tracking-wider block"[39m
                [36m>[39m
                  [0mTotal Yield[0m
                [36m</span>[39m
                [36m<span[39m
                  [33mclass[39m=[32m"text-2xl font-bold text-emerald-950"[39m
                  [33mid[39m=[32m"total-harvest-display"[39m
                [36m>[39m
                  [0m0[0m
                  [0m kg[0m
                [36m</span>[39m
              [36m</div>[39m
              [36m<div[39m
                [33mclass[39m=[32m"text-xs text-slate-500 font-medium"[39m
              [36m>[39m
                [0m0[0m
                [0m [0m
                [0mRounds Recorded[0m
              [36m</div>[39m
            [36m</div>[39m
            [36m<div[39m
              [33mclass[39m=[32m"space-y-4"[39m
            [36m>[39m
              [36m<form[39m
                [33mclass[39m=[32m"p-4 bg-slate-50 border border-slate-200 rounded-xl space-y-4"[39m
              [36m>[39m
                [36m<h3[39m
                  [33mclass[39m=[32m"text-sm font-bold text-slate-800"[39m
                [36m>[39m
                  [0mAdd Harvest Round[0m
                [36m</h3>[39m
                [36m<div[39m
                  [33mclass[39m=[32m"grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4"[39m
                [36m>[39m
                  [36m<div[39m
                    [33mclass[39m=[32m" flex flex-col justify-start"[39m
                  [36m>[39m
                    [36m<label[39m
                      [33mclass[39m=[32m"block text-xs font-bold text-slate-700 mb-1"[39m
                      [33mfor[39m=[32m"harvest-round"[39m
                    [36m>[39m
                      [36m<span[39m
                        [33mclass[39m=[32m"font-semibold text-slate-800"[39m
                      [36m>[39m
                        [0mමුරය[0m
                      [36m</span>[39m
                      [36m<span[39m
                        [33mclass[39m=[32m"text-slate-500 font-normal ml-1"[39m
                      [36m>[39m
                        [0m([0m
                        [0mRound[0m
                        [0m)[0m
                      [36m</span>[39m
                    [36m</label>[39m
                    [36m<input[39m
                      [33maria-invalid[39m=[32m"false"[39m
                      [33maria-label[39m=[32m"මුරය (Round)"[39m
                      [33maria-required[39m=[32m"false"[39m
                      [33mclass[39m=[32m"w-full px-3 py-2 rounded-control border text-sm outline-none transition-colors focus:border-primary border-border"[39m
                      [33mid[39m=[32m"harvest-round"[39m
                      [33minputmode[39m=[32m"numeric"[39m
                      [33mstep[39m=[32m"1"[39m
                      [33mtype[39m=[32m"number"[39m
                      [33mvalue[39m=[32m"1"[39m
                    [36m/>[39m
                  [36m</div>[39m
                  [36m<div[39m
                    [33mclass[39m=[32m" flex flex-col justify-start"[39m
                  [36m>[39m
                    [36m<label[39m
                      [33mclass[39m=[32m"block text-xs font-bold text-slate-700 mb-1"[39m
                      [33mfor[39m=[32m"harvest-harvestDate"[39m
                    [36m>[39m
                      [36m<span[39m
                        [33mclass[39m=[32m"font-semibold text-slate-800"[39m
                      [36m>[39m
                        [0mඅස්වනු නෙලූ දිනය[0m
                      [36m</span>[39m
                      [36m<span[39m
                        [33mclass[39m=[32m"text-slate-500 font-normal ml-1"[39m
                      [36m>[39m
                        [0m([0m
                        [0mHarvest Date[0m
                        [0m)[0m
                      [36m</span>[39m
                    [36m</label>[39m
                    [36m<input[39m
                      [33maria-invalid[39m=[32m"false"[39m
                      [33maria-label[39m=[32m"අස්වනු නෙලූ දිනය (Harvest Date)"[39m
                      [33maria-required[39m=[32m"false"[39m
                      [33mclass[39m=[32m"w-full px-3 py-2 rounded-control border text-sm outline-none transition-colors focus:border-primary border-border"[39m
                      [33mid[39m=[32m"harvest-harvestDate"[39m
                      [33mtype[39m=[32m"date"[39m
                      [33mvalue[39m=[32m""[39m
                    [36m/>[39m
                  [36m</div>[39m
                  [36m<div[39m
                    [33mclass[39m=[32m" flex flex-col justify-start"[39m
                  [36m>[39m
                    [36m<label[39m
                      [33mclass[39m=[32m"block text-xs font-bold text-slate-700 mb-1"[39m
                      [33mfor[39m=[32m"harvest-yield"[39m
                    [36m>[39m
                ...
   ✓ HarvestSales Component > triggers soft delete and toast undo callback on harvest delete 980ms
 ✓ src/test/CostImpactCard.test.jsx (3 tests) 3939ms
   ✓ CostImpactCard Component in ExpenseForm > renders Cost Impact Summary section 1676ms
   ✓ CostImpactCard Component in ExpenseForm > shows full predicted total, expected-to-date, variance %, and tier badge as separate values 1481ms
   ✓ CostImpactCard Component in ExpenseForm > renders category expected-to-date and dynamic inline warning above +15% 753ms
 ✓ src/test/WorkspaceAccess.test.jsx (2 tests) 590ms
   ✓ Automatic local workspace access > opens directly through the workspace endpoint without credentials 521ms
 ✓ src/test/SetupWizard.test.jsx (10 tests) 16433ms
   ✓ SetupWizard Component Tests per Step > Step 1: Farmer Profile > validates required name field 3147ms
   ✓ SetupWizard Component Tests per Step > Step 1: Farmer Profile > rejects future date of birth 1751ms
   ✓ SetupWizard Component Tests per Step > Step 1: Farmer Profile > validates NIC format (9 digits + V/X or 12 digits) 2703ms
   ✓ SetupWizard Component Tests per Step > Step 1: Farmer Profile > validates phone format (10 digits starting with 0) 1480ms
   ✓ SetupWizard Component Tests per Step > Step 2: Machinery Owned > allows empty machinery list and navigates on Next 683ms
   ✓ SetupWizard Component Tests per Step > Step 2: Machinery Owned > supports adding repeatable machinery rows and validates required purchase year if filled 1995ms
   ✓ SetupWizard Component Tests per Step > Step 3: Land Details > requires at least one land with valid landCode and extent 737ms
   ✓ SetupWizard Component Tests per Step > Step 3: Land Details > computes live acres when extentValue and unit change 968ms
   ✓ SetupWizard Component Tests per Step > Step 3: Land Details > detects duplicate landCode in repeatable land rows 2117ms
   ✓ SetupWizard Component Tests per Step > Step 4: Start Cultivation Cycle > creates and activates cycle, displaying baselineStatus 832ms
 ✓ src/test/AlertsPage.test.jsx (4 tests) 3939ms
   ✓ AlertsPage Component > renders alerts header and overspend alert cards 1981ms
   ✓ AlertsPage Component > displays resolve button for unresolved alerts 492ms
   ✓ AlertsPage Component > renders severity and resolved status filter dropdowns in the UI 1170ms
 ✓ src/test/BillScanPage.test.jsx (1 test) 2899ms
   ✓ Standalone receipt review page > keeps the scanned date and requires activity selection plus explicit confirmation before saving 2872ms
stderr | src/test/DailyCostTrackerHub.test.jsx > DailyCostTrackerHub Page > renders all 5 numbered sections
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

 ✓ src/test/DailyCostTrackerHub.test.jsx (4 tests) 963ms
   ✓ DailyCostTrackerHub Page > renders all 5 numbered sections 425ms
 ✓ src/test/i18n.test.js (3 tests) 52ms
 ✓ src/test/VoiceExpenseEntry.test.jsx (17 tests) 17621ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 2. Typed text path (no mic) -> extraction -> pending table 4125ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 3. Three-expense example from problem statement gives 3 rows and total 4500.00 2637ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 4. Edit a row -> recalculates total and subtotals 1283ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 5. Delete a row -> recalculates 1317ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 6. Row with status needs_review -> Confirm button disabled with warning message 1595ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 7. Repeated tap on Confirm while save is in flight does not POST twice 710ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 8. Partial failure: 2 of 3 succeed, 1 fails -> table keeps only the failed row and does not re-save successes on retry 2732ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 9. SpeechRecognition permission denied -> surfaces error, leaves typed fallback intact 966ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 10. Follow-up command: ambiguity never modifies a row until user taps a choice 766ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 11. Follow-up command: undo restores previous pending rows 333ms
 ✓ src/test/receiptDraft.test.js (9 tests) 9ms

⎯⎯⎯⎯⎯⎯⎯ Failed Tests 1 ⎯⎯⎯⎯⎯⎯⎯

 FAIL  src/test/HarvestSales.test.jsx > HarvestSales Component > submits a new harvest round
Error: expect(element).toBeEnabled()

Received element is not enabled:
  <button
  class="px-4 py-2 bg-primary hover:bg-navActive text-white text-xs font-bold rounded-control transition-colors disabled:opacity-50"
  disabled=""
  id="save-harvest-btn"
  type="submit"
/>

Ignored nodes: comments, script, style
[36m<html>[39m
  [36m<head />[39m
  [36m<body>[39m
    [36m<div>[39m
      [36m<div[39m
        [33mclass[39m=[32m"space-y-6 pb-12"[39m
        [33mid[39m=[32m"harvest-sales-page"[39m
      [36m>[39m
        [36m<div>[39m
          [36m<h1[39m
            [33mclass[39m=[32m"text-xl font-bold text-slate-900"[39m
          [36m>[39m
            [0mHarvest & Sales[0m
          [36m</h1>[39m
          [36m<p[39m
            [33mclass[39m=[32m"text-sm text-slate-500 mt-0.5"[39m
          [36m>[39m
            [0mRecord crop harvest rounds and sales income for the active cycle[0m
          [36m</p>[39m
        [36m</div>[39m
        [36m<section[39m
          [33mclass[39m=[32m"bg-white rounded-card border border-border p-5 md:p-6 shadow-sm "[39m
        [36m>[39m
          [36m<div[39m
            [33mclass[39m=[32m"flex items-center gap-3 mb-4 pb-3 border-b border-border"[39m
          [36m>[39m
            [36m<span[39m
              [33mclass[39m=[32m"w-8 h-8 rounded-full bg-primary text-white flex items-center justify-center font-bold text-sm shadow-sm shrink-0"[39m
            [36m>[39m
              [0m1[0m
            [36m</span>[39m
            [36m<h2[39m
              [33mclass[39m=[32m"text-lg md:text-xl font-bold text-slate-800 tracking-tight"[39m
            [36m>[39m
              [0mHarvest Rounds (කන්නය තුල අස්වැන්න)[0m
            [36m</h2>[39m
          [36m</div>[39m
          [36m<div[39m
            [33mclass[39m=[32m"space-y-6"[39m
          [36m>[39m
            [36m<div[39m
              [33mclass[39m=[32m"flex flex-wrap items-center justify-between gap-4 p-4 bg-emerald-50/60 border border-emerald-200 rounded-xl"[39m
            [36m>[39m
              [36m<div>[39m
                [36m<span[39m
                  [33mclass[39m=[32m"text-xs font-semibold text-emerald-800 uppercase tracking-wider block"[39m
                [36m>[39m
                  [0mTotal Yield[0m
                [36m</span>[39m
                [36m<span[39m
                  [33mclass[39m=[32m"text-2xl font-bold text-emerald-950"[39m
                  [33mid[39m=[32m"total-harvest-display"[39m
                [36m>[39m
                  [0m0[0m
                  [0m kg[0m
                [36m</span>[39m
              [36m</div>[39m
              [36m<div[39m
                [33mclass[39m=[32m"text-xs text-slate-500 font-medium"[39m
              [36m>[39m
                [0m0[0m
                [0m [0m
                [0mRounds Recorded[0m
              [36m</div>[39m
            [36m</div>[39m
            [36m<div[39m
              [33mclass[39m=[32m"space-y-4"[39m
            [36m>[39m
              [36m<form[39m
                [33mclass[39m=[32m"p-4 bg-slate-50 border border-slate-200 rounded-xl space-y-4"[39m
              [36m>[39m
                [36m<h3[39m
                  [33mclass[39m=[32m"text-sm font-bold text-slate-800"[39m
                [36m>[39m
                  [0mAdd Harvest Round[0m
                [36m</h3>[39m
                [36m<div[39m
                  [33mclass[39m=[32m"grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4"[39m
                [36m>[39m
                  [36m<div[39m
                    [33mclass[39m=[32m" flex flex-col justify-start"[39m
                  [36m>[39m
                    [36m<label[39m
                      [33mclass[39m=[32m"block text-xs font-bold text-slate-700 mb-1"[39m
                      [33mfor[39m=[32m"harvest-round"[39m
                    [36m>[39m
                      [36m<span[39m
                        [33mclass[39m=[32m"font-semibold text-slate-800"[39m
                      [36m>[39m
                        [0mමුරය[0m
                      [36m</span>[39m
                      [36m<span[39m
                        [33mclass[39m=[32m"text-slate-500 font-normal ml-1"[39m
                      [36m>[39m
                        [0m([0m
                        [0mRound[0m
                        [0m)[0m
                      [36m</span>[39m
                    [36m</label>[39m
                    [36m<input[39m
                      [33maria-invalid[39m=[32m"false"[39m
                      [33maria-label[39m=[32m"මුරය (Round)"[39m
                      [33maria-required[39m=[32m"false"[39m
                      [33mclass[39m=[32m"w-full px-3 py-2 rounded-control border text-sm outline-none transition-colors focus:border-primary border-border"[39m
                      [33mid[39m=[32m"harvest-round"[39m
                      [33minputmode[39m=[32m"numeric"[39m
                      [33mstep[39m=[32m"1"[39m
                      [33mtype[39m=[32m"number"[39m
                      [33mvalue[39m=[32m"1"[39m
                    [36m/>[39m
                  [36m</div>[39m
                  [36m<div[39m
                    [33mclass[39m=[32m" flex flex-col justify-start"[39m
                  [36m>[39m
                    [36m<label[39m
                      [33mclass[39m=[32m"block text-xs font-bold text-slate-700 mb-1"[39m
                      [33mfor[39m=[32m"harvest-harvestDate"[39m
                    [36m>[39m
                      [36m<span[39m
                        [33mclass[39m=[32m"font-semibold text-slate-800"[39m
                      [36m>[39m
                        [0mඅස්වනු නෙලූ දිනය[0m
                      [36m</span>[39m
                      [36m<span[39m
                        [33mclass[39m=[32m"text-slate-500 font-normal ml-1"[39m
                      [36m>[39m
                        [0m([0m
                        [0mHarvest Date[0m
                        [0m)[0m
                      [36m</span>[39m
                    [36m</label>[39m
                    [36m<input[39m
                      [33maria-invalid[39m=[32m"false"[39m
                      [33maria-label[39m=[32m"අස්වනු නෙලූ දිනය (Harvest Date)"[39m
                      [33maria-required[39m=[32m"false"[39m
                      [33mclass[39m=[32m"w-full px-3 py-2 rounded-control border text-sm outline-none transition-colors focus:border-primary border-border"[39m
                      [33mid[39m=[32m"harvest-harvestDate"[39m
                      [33mtype[39m=[32m"date"[39m
                      [33mvalue[39m=[32m""[39m
                    [36m/>[39m
                  [36m</div>[39m
                  [36m<div[39m
                    [33mclass[39m=[32m" flex flex-col justify-start"[39m
                  [36m>[39m
                    [36m<label[39m
                      [33mclass[39m=[32m"block text-xs font-bold text-slate-700 mb-1"[39m
                      [33mfor[39m=[32m"harvest-yield"[39m
                    [36m>[39m
                ...
 ❯ src/test/HarvestSales.test.jsx:85:66
     83| 
     84|     await waitFor(() => {
     85|       expect(screen.getByRole('button', { name: /Add Round/i })).toBeE…
       |                                                                  ^
     86|     });
     87| 
 ❯ runWithExpensiveErrorDiagnosticsDisabled ../node_modules/@testing-library/dom/dist/config.js:47:12
 ❯ checkCallback ../node_modules/@testing-library/dom/dist/wait-for.js:124:77
 ❯ Timeout.checkRealTimersCallback ../node_modules/@testing-library/dom/dist/wait-for.js:118:16

⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯[1/1]⎯

 Test Files  1 failed | 25 passed (26)
      Tests  1 failed | 143 passed (144)
   Start at  00:48:07
   Duration  31.69s (transform 15.00s, setup 19.26s, collect 89.05s, tests 108.34s, environment 77.99s, prepare 11.19s)

npm error Lifecycle script `test` failed with error:
npm error code 1
npm error path C:\Users\MSI\Desktop\Research\Profit Folder\Aswanna\client
npm error workspace client@1.0.0
npm error location C:\Users\MSI\Desktop\Research\Profit Folder\Aswanna\client
npm error command failed
npm error command C:\WINDOWS\system32\cmd.exe /d /s /c vitest run
client test exit code: 1

```

### Client npm test -- --minWorkers=1 --maxWorkers=2

Exit code: **0**

```text

> client@1.0.0 test
> vitest run --minWorkers=1 --maxWorkers=2


 RUN  v2.1.9 C:/Users/MSI/Desktop/Research/Profit Folder/Aswanna/client

stderr | src/test/SetupWizard.test.jsx > SetupWizard Component Tests per Step > Step 1: Farmer Profile > validates required name field
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

 ✓ src/test/SetupWizard.test.jsx (10 tests) 1718ms
 ✓ src/test/VoiceExpenseEntry.test.jsx (17 tests) 2425ms
   ✓ VoiceExpenseEntry Component Tests (TASK V2) > 8. Partial failure: 2 of 3 succeed, 1 fails -> table keeps only the failed row and does not re-save successes on retry 348ms
 ✓ src/test/BillScan.test.jsx (6 tests) 454ms
stderr | src/test/VoiceDatasetCollection.test.jsx > VoiceDatasetCollectionPage Component (Phase 2) > renders consent confirmation card when participant has not yet consented
react-i18next:: useTranslation: You will need to pass in an i18next instance by using initReactI18next { code: 'NO_I18NEXT_INSTANCE' }

 ✓ src/test/VoiceDatasetCollection.test.jsx (5 tests) 420ms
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

 ✓ src/test/VoiceExpenseEntryWhisper.test.jsx (3 tests) 576ms
 ✓ src/test/BudgetOverview.test.jsx (7 tests) 625ms
 ✓ src/test/deleteUndo.test.jsx (7 tests) 177ms
stderr | src/test/ExpenseForm.test.jsx > ExpenseForm Unit & Integration Tests > toggles no_work dayStatus hiding cost sections
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

 ✓ src/test/ExpenseForm.test.jsx (4 tests) 900ms
   ✓ ExpenseForm Unit & Integration Tests > toggles no_work dayStatus hiding cost sections 372ms
   ✓ ExpenseForm Unit & Integration Tests > displays mapped server field error next to activity select on submission failure 316ms
 ✓ src/test/CropRecommendation.test.jsx (6 tests) 678ms
 ✓ src/test/validation.test.jsx (7 tests) 294ms
stderr | src/test/ActivityCalendar.test.jsx > ActivityCalendarPage Component > renders 13-month grid with activity codes and greys out invalid days
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

 ✓ src/test/ActivityCalendar.test.jsx (2 tests) 419ms
 ✓ src/test/CycleSummary.test.jsx (3 tests) 364ms
 ✓ src/test/CycleNotes.test.jsx (3 tests) 332ms
stderr | src/test/DailyCostTrackerHub.test.jsx > DailyCostTrackerHub Page > renders all 5 numbered sections
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

 ✓ src/test/DailyCostTrackerHub.test.jsx (4 tests) 742ms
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

 ✓ src/test/asrConfidence.test.js (5 tests) 22ms
 ✓ src/test/CostImpactCard.test.jsx (3 tests) 713ms
   ✓ CostImpactCard Component in ExpenseForm > renders Cost Impact Summary section 341ms
 ✓ src/test/ForecastCard.test.jsx (6 tests) 237ms
 ✓ src/test/FilterBar.test.jsx (5 tests) 320ms
 ✓ src/test/HarvestSales.test.jsx (3 tests) 950ms
   ✓ HarvestSales Component > submits a new harvest round 443ms
stderr | src/test/BillScanPage.test.jsx > Standalone receipt review page > keeps the scanned date and requires activity selection plus explicit confirmation before saving
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates in `React.startTransition` in v7. You can use the `v7_startTransition` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_starttransition.
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early. For more information, see https://reactrouter.com/v6/upgrading/future#v7_relativesplatpath.

 ✓ src/test/AlertsPage.test.jsx (4 tests) 659ms
 ✓ src/test/BillScanPage.test.jsx (1 test) 739ms
   ✓ Standalone receipt review page > keeps the scanned date and requires activity selection plus explicit confirmation before saving 736ms
 ✓ src/test/StatusBadge.test.jsx (8 tests) 108ms
 ✓ src/test/WorkspaceAccess.test.jsx (2 tests) 94ms
 ✓ src/test/formatters.test.js (11 tests) 56ms
 ✓ src/test/i18n.test.js (3 tests) 56ms
 ✓ src/test/receiptDraft.test.js (9 tests) 14ms

 Test Files  26 passed (26)
      Tests  144 passed (144)
   Start at  00:50:39
   Duration  64.31s (transform 2.00s, setup 13.98s, collect 21.22s, tests 14.09s, environment 53.57s, prepare 8.29s)


```

### Integrated production build

Exit code: **0**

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
dist/assets/VoiceCapturePage-B64nXqFL.js     21.52 kB │ gzip:   5.89 kB
dist/assets/index-McoQf1Ue.js             1,162.41 kB │ gzip: 333.10 kB

(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rollupOptions.output.manualChunks to improve chunking: https://rollupjs.org/configuration-options/#output-manualchunks
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.
✓ built in 23.43s

```

### Sinhala labels and locale parity

Exit code: **0**

```text

> aswanna@1.0.0 check:sinhala
> node shared/scripts/checkSinhala.js

✅ All Sinhala label & locale key parity checks passed successfully.

```

### Live direct-access checks

Exit code: **0**

```text
{"automatic_workspace": "passed", "records_access_without_login": 200, "stable_owner_on_reload": true}
{"service": "Aswanna", "static_assets": 2, "protected_endpoints": 7, "status": "passed"}
{"imported_cost_baseline": "passed", "predicted_cost": 549627.5}

```
