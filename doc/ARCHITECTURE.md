# Local-first architecture

```text
Owner -> Streamlit -> FastAPI (domain rules, send gates, settings)
n8n schedule/manual -> authenticated FastAPI run endpoints
FastAPI -> SQLite + private attachment store
FastAPI -> source adapters / Gmail OAuth adapter / GitHub read adapter
FastAPI -> local Ollama (schema-bound extraction, ranking rationale, drafts)
                          -> never the send decision
```

## Technical decisions
- Python project with FastAPI, Pydantic, SQLAlchemy/Alembic, Streamlit, pytest. Choose a supported Python version compatible with the owner’s Mac and dependencies; lock what you actually test. Use n8n as orchestrator, not the database or source of truth. Reuse an existing instance via documentation and importable workflows, offer an optional isolated Docker Compose profile without destructive defaults.
- SQLite WAL, foreign keys enabled, migration tracking, busy timeout, short transactions, one logical outbound worker; serialize claims even if dashboard and n8n run together. Use bind parameters and service-level repositories. Use a private app-data directory and an explicit backup/restore command. UTC at rest; zoneinfo for Asia/Kolkata presentation and schedules.
- Interfaces: SourceAdapter.discover(cursor), MailAdapter.fetch_relevant(cursor), MailAdapter.send(envelope), MailAdapter.reconcile(message_id), RepoAdapter.list_approved(), LlmAdapter.extract()/draft(). Each has offline fixture and capability-aware live behavior where allowed. Mail tests use a fake transport. Ollama falls back to deterministic templates/manual review if unreachable.
- Run endpoints: POST /v1/runs/{jobs|freelance|inbox}, GET /v1/runs/{id}, GET /v1/dashboard?day=YYYY-MM-DD, list/detail leads and threads, POST /v1/drafts/{id}/approve and /enqueue, GET/PUT /v1/settings, POST /v1/control/pause, POST /v1/commands/preview and /confirm. Return typed outcomes and stable IDs. Run requests accept an idempotency key; never accept client flags to bypass server policy.
- Source evidence, LLM output and owner preferences are separate. Validate structured model outputs. Local model handles classification and writing only; failure cannot disable verification, allowlists, ownership checks, rate limits or approvals. Queue work with idempotency and do not put connector calls in UI page-render paths.
- Gmail transport: local OAuth through a documented owner-run setup, minimal supported scopes for the enabled features; credential file/keychain or private persistent volume. Build standards-compliant MIME, use Gmail thread IDs and reply headers where relevant, store exact provider message and thread IDs. If a provider returns an uncertain send outcome, do not reuse a generic retry policy; reconcile first using the pre-generated RFC Message-ID/Sent or require review. Provider acceptance is not proof of delivery.
- Bind localhost by default. Internal API token for n8n, persistent data volumes and private Docker network if used. Document loopback vs Docker host networking, timezone, laptop sleep and always-on deployment tradeoffs. Never expose Ollama or a send endpoint publicly.
- Dry-run and demo modes are visibly non-production and blocked from dialing live send endpoints; fixture data is separate from live data.

## Official references to verify during implementation
[Gmail send](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/send) · [Gmail scopes](https://developers.google.com/workspace/gmail/api/auth/scopes) · [GitHub repository contents API](https://docs.github.com/en/rest/repos/contents) · [LinkedIn job alerts](https://www.linkedin.com/help/linkedin/answer/a511279) · [LinkedIn automated activity](https://www.linkedin.com/help/linkedin/answer/a1341543). Choose only currently supported provider methods; mock anything not connected, and mark it as such.
