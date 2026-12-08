# CareerPilot v1 API

Base URL: `http://127.0.0.1:8000`. All `/v1/*` routes require `Authorization: Bearer $CAREERPILOT_API_TOKEN`. `/health` is unauthenticated.

The integrated local dashboard uses `http://127.0.0.1:8787`; same `/v1` routes, no separate frontend server. `python -m careerpilot` starts both UI and background Work Session ticks.

## Custom dashboard workspace

- `GET /v1/workspace?day=YYYY-MM-DD`: dashboard, leads, drafts, inbox, runs, posts, portfolio, profile/resumes, preferences, connector capabilities, and session. This route performs no provider network calls.
- `POST /v1/leads`: manual source evidence and contact metadata. Duplicate source identities return the existing lead.
- `POST /v1/leads/{id}/draft`: prepare a template for a verified route.
- `PATCH /v1/drafts/{id}`: edit recipient/subject/body and invalidate approval.
- `POST /v1/drafts/{id}/reject`: reject a pending draft.
- `GET /v1/inbox`, `/v1/runs`, `/v1/posts`, `/v1/portfolio`: stored collections.
- `POST /v1/posts`: save a LinkedIn URL and pasted text.
- `POST /v1/portfolio`: save public repository metadata and owner-approved facts.
- `GET/PUT /v1/preferences`: caps and requested automation; `live_enabled` remains false.
- `POST /v1/resumes`: raw `application/pdf`, maximum 10 MiB, opaque private storage and checksum deduplication.
- `POST /v1/connectors/github/import` with `{ "owner": "username" }`: explicit read-only public repository metadata fetch. Results need owner curation.
- `GET /v1/mailbox`: tracked real Gmail metadata, separate from fixture inbox.
- `POST /v1/mailbox/track` with `{ "thread_id": "gmail-hex-thread-id", "label": "Work" }`: track a selected thread.
- `POST /v1/mailbox/sync`: explicit read-only metadata fetch for at most 20 tracked threads; no mail modifications.

## Dashboard and session

- `GET /v1/dashboard?day=YYYY-MM-DD` returns counts, last/next run, session state, demo receipts, live sends, drafts, replies, interviews, and activity.
- `GET /v1/session` returns Mac session state and interval.
- `PUT /v1/session` body `{ "interval_minutes": 60 }`.
- `POST /v1/session/start` starts awake Work Session and runs jobs, freelance, and inbox immediately.
- `POST /v1/session/pause` pauses new session runs and outbound sends.
- `POST /v1/session/run` runs selected pipelines with shared idempotency checks.

## Runs and leads

- `POST /v1/runs/{jobs|freelance|inbox}` body `{ "idempotency_key": "...", "trigger": "manual|schedule|session" }`.
- `GET /v1/runs/{run_id}` returns durable run receipt.
- `GET /v1/leads?pipeline=jobs|freelance` and `GET /v1/leads/{lead_id}`.

## Drafts and controls

- `GET /v1/drafts?state=draft|approved|blocked|sent`.
- `POST /v1/drafts/{draft_id}/approve` with `{ "expected_revision": 2 }` binds the previewed draft revision. A concurrent edit returns `409`; refresh and review again. The custom dashboard always sends the preview revision. Legacy ID-only calls remain accepted for older local clients and approve the latest stored text; new clients must send `expected_revision` for stale-preview protection.
- `POST /v1/drafts/{draft_id}/enqueue` is demo-only until live sending is explicitly enabled.
- `GET/PUT /v1/settings`, `POST /v1/control/pause`.

## Profile and capability

- `GET/PUT /v1/profile`.
- `GET /v1/profile/resumes`, `POST /v1/profile/resumes`, `POST /v1/profile/resumes/{id}/activate`.
- `GET /v1/capabilities`.
- `GET /v1/connectors/gmail` returns local OAuth readiness, a sanitized reason, and `live_send_enabled: false`.

Writes are typed, bounded, authenticated, and idempotent where side effects can retry. API errors use JSON `{ "detail": { "error": "..." } }`.
