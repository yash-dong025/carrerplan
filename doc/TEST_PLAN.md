# Acceptance tests

| ID | Scenario | Pass condition |
| --- | --- | --- |
| T01 | Fresh offline install | Starts with fixture inbox and dashboard. No external calls or real mail. UI clearly distinguishes demo counts. |
| T02 | Duplicate sources and reruns | Same job from feed, Gmail alert and second run creates one lead and one send opportunity; new legitimate role not merged by company alone. |
| T03 | Mixed lead quality | Expired, unpaid and fee-based opportunities are filtered with reasons; unknown final-year eligibility is visible and routed to review. |
| T04 | No credentials / provider outage | Other sources complete; disabled/reconnect states visible; no stub success or live send. |
| T05 | Review and exact resume | PDF checksum matches reviewed attachment. Editing recipient, body or attachment invalidates prior approval; no secrets in repo/logs. |
| T06 | Pause and caps | Global or pipeline pause blocks a claimed but not yet sent item. Caps respect local dates, including a restart, and one buyer isn't contacted twice. |
| T07 | Accurate counters | A draft, failed send and uncertain send count zero. Same accepted provider ID counts once. A later permanent bounce is shown separately. Dates use Asia/Kolkata. |
| T08 | Gmail timeout | Simulate send accepted with lost response. Reconcile against Sent, never blind retry or double count. |
| T09 | Mail triage | Relevant human reply, invite, opt-out, bounce and auto-reply classed separately. Unrelated personal mail ignored. Rerun adds no duplicate; mismatched app goes to review. |
| T10 | Interview | Correct timezone with evidence; missing/ambiguous date or timezone enters review. No invitations or accepts automatically. |
| T11 | LinkedIn and GitHub | Alerts and pasted post create trackable source records without logged-in browser automation. README suggestions work on fixtures; no GitHub writes. |
| T12 | Malicious source text | Instructions embedded in mail/README cannot change recipient, force send or access secrets. Invalid schema or untrusted URL is rejected safely. |
| T13 | Owner commands | Safe preview and confirmation update only intended fields; unsupported commands do not execute; pause stops subsequent sends. |
| T14 | Dashboard and lifecycle | Every metric drills into actual rows. Source and failure links work. Verify through the UI, including an empty run and settings restart. |
| T15 | n8n run | JSON imports, manual dry-run calls API and returns a receipt, repeating run slot is idempotent. Document physical verification separately if n8n not available in test env. |

**Launch checklist:** run lint, unit and integration tests; run migrations against a fresh database; launch API and dashboard; run fixture workflow and verify counts by opening rows. Test live Gmail only as a separate opt-in step using real owner credentials outside the repo. Record commands, pass/fail, and unverified integrations; do not label untested live behavior as verified.
