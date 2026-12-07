# CareerPilot v1 API

Base URL: `http://127.0.0.1:8000`. All `/v1/*` routes require `Authorization: Bearer $CAREERPILOT_API_TOKEN`. `/health` is unauthenticated.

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
- `POST /v1/drafts/{draft_id}/approve` binds exact draft content.
- `POST /v1/drafts/{draft_id}/enqueue` is demo-only until live sending is explicitly enabled.
- `GET/PUT /v1/settings`, `POST /v1/control/pause`.

## Profile and capability

- `GET/PUT /v1/profile`.
- `GET /v1/profile/resumes`, `POST /v1/profile/resumes`, `POST /v1/profile/resumes/{id}/activate`.
- `GET /v1/capabilities`.
- `GET /v1/connectors/gmail` returns local OAuth readiness, a sanitized reason, and `live_send_enabled: false`.

Writes are typed, bounded, authenticated, and idempotent where side effects can retry. API errors use JSON `{ "detail": { "error": "..." } }`.
