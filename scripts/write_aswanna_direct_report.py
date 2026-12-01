from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
report = root / 'Aswanna/docs/direct-access.md'
text = '''# Direct access to the integrated Aswanna workspace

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
'''
for title, filename, exit_code in [
    ('npm test (both workspaces, initial parallel run)', '.runtime/aswanna-direct-tests.txt', 1),
    ('Client npm test -- --minWorkers=1 --maxWorkers=2', '.runtime/aswanna-direct-client-final.txt', 0),
    ('Integrated production build', '.runtime/aswanna-direct-build.txt', 0),
    ('Sinhala labels and locale parity', '.runtime/aswanna-direct-sinhala.txt', 0),
    ('Live direct-access checks', '.runtime/aswanna-direct-http.txt', 0),
]:
    output = (root / filename).read_text(encoding='utf-8', errors='replace')
    text += '\n### ' + title + '\n\nExit code: **' + str(exit_code) + '**\n\n```text\n' + output + '\n```\n'
    print(title + ': ' + ' | '.join(line.strip() for line in output.splitlines() if re.search(r'Test Suites:|Tests:|Test Files|exit code:', line)))
report.write_text(text, encoding='utf-8')
integration = root / 'Aswanna/docs/main-project-integration.md'
old = integration.read_text(encoding='utf-8')
notice = '> **Current access mode:** Login and registration are removed from the integrated app at the user\'s request. It now opens a shared local workspace directly. See [direct-access.md](direct-access.md) for the current behavior and verification; sign-in instructions below document the earlier integration.\n\n'
if notice not in old:
    old = old.replace('# Aswanna integration and receipt scanner verification\n\n', '# Aswanna integration and receipt scanner verification\n\n' + notice, 1)
    integration.write_text(old, encoding='utf-8')
print('Saved ' + str(report))
