# Custom dashboard validation — 8 December 2026

Verdict: PASS for the implemented local dashboard slice. This is not a claim that every future PRD feature or live provider is complete.

## Executed gates

- `.venv/bin/python -m pytest -q`: 131 passed, exit 0. One existing Starlette/httpx deprecation warning.
- `.venv/bin/python -m compileall -q src tests`: exit 0.
- `node --check frontend/app.js`: exit 0.
- `git diff --check`: exit 0.
- `uv lock --check --offline`: exit 0.
- `uv build --wheel --out-dir /tmp/careerpilot-dashboard-build`: exit 0; frontend files and fixtures included, credentials excluded.
- Clean installed-wheel smoke from `/tmp`: UI, JavaScript, workspace, and three-pipeline session start returned 200. Bundled fixtures resolved outside the checkout.
- Integrated scheduler test: immediate three runs, then a due interval produced three more runs without a separate worker. Pause cleared next run. Restart preserved history and returned Idle.
- `uvx pip-audit --path .venv/lib/python3.12/site-packages --skip-editable --timeout 15`: exit 0, no known vulnerabilities found; editable application skipped.
- `uvx bandit -r src/careerpilot -f json -o /tmp/careerpilot-dashboard-bandit.json`: exit 1, 17 findings. Independent review triaged 5 constant-string findings and 12 SQL-construction findings. SQL identifiers are allowlisted and values parameterized; no confirmed exploitable finding remained. The raw scanner exit is retained, not represented as a clean scan.

## Independent browser checks

Playwright Chromium at 1440×1000 and 390×844, using an isolated synthetic SQLite database. All eight views exercised. Latest console: zero errors and warnings.

Passed: login/retry, loading, navigation/back, Start/Pause/interval, manual lead validation and deduplication, draft prepare/edit/approve/reject, stale-preview rejection, synthetic send and paused-send rejection, profile persistence and field clearing, caps, PDF upload/activation, LinkedIn save, local portfolio save, search/empty results, duplicate submission, failure recovery, keyboard focus, mobile navigation/overflow, and literal rendering of stored HTML attack strings.

Contrast: 316 visible text nodes across eight views, zero measured violations after fixes. This check is not a full accessibility audit.

Reproduced and fixed: login stuck at Connecting, CSP import warning, resume activation URL, demo-recipient domain mismatch, dialog focus loss, hidden mobile links reachable by keyboard, low text contrast, stale cross-tab approval, missing Gmail review filters, failed runs reported as success, and optional profile values not clearing.

## Scope and unavailable checks

- Automated tests perform no provider network calls or real sends.
- Separate owner-authorized public GitHub metadata smoke succeeded for the supplied public account: 22 repositories returned, no facts automatically approved.
- Gmail authorization was verified separately. The new tracked-thread importer is covered with synthetic provider contracts; no personal inbox was broadly imported during QA.
- Automatic job discovery still uses clearly labeled fixture data; manual source entry works. Live email, job-board form submissions, LinkedIn automation, calendar actions, and repository writes remain disabled/unimplemented as documented.
- Firefox/WebKit, actual screen readers, axe, physical Mac shutdown, production hosting, and full live inbox reconciliation were NOT RUN.
- Dedicated Python lint/type gates are not configured.
- Legacy ID-only approval calls approve current stored text. The new dashboard sends `expected_revision` and rejects stale previews with 409.
