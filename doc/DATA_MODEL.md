# Data model and counting rules

Use UUIDs (or stable database IDs), UTC timestamps, foreign keys and migrations. Exact columns may be expanded; preserve these invariants.

| Entity | Essential fields and keys |
|---|---|
| owner_profile, preferences | singleton, revision, roles, year, confirmed facts, geo filters, budgets, provider capabilities, per-pipeline automation flags, global pause, timezone |
| resume_version | id, opaque private path, sha256 unique, mime, bytes, uploaded_at, active |
| source_run | source, pipeline, run_key unique, trigger, planned slot, start/end, fetched/eligible/deduped counts, state, failure category, cursor-before/after |
| lead, lead_evidence | pipeline, employer/buyer, title, source key, verified URL, canonical identity, observed/expiry time, geo, intent, rank, eligibility, status, evidence excerpt, channel |
| contact, suppression | lead/company, normalized routing address, public source URL, verified_at, route type, consent/opt-out status; unique normalized suppression key |
| draft | lead/contact, account, subject/body, revision, approval mode, evidence snapshots, résumé ID, profile revision, approval timestamp, decision hash |
| outbound | idempotency key, draft revision, account, channel, RFC Message-ID, provider message/thread IDs, state, attempted_at, accepted_at, reason; unique provider ID per account |
| inbound_event | account, provider message ID unique per account, thread ID, matching outbound_id, received_at, classification, safe preview, evidence link, created action |
| action_item | linked lead/thread, kind, due date optional, timezone/uncertainty, evidence, decision and status |
| portfolio_item | repository slug/URL, approved public demo, README check time, vetted facts, project tags, visibility/share flag |
| audit_event | object type/ID, non-secret reason, prior/new state, actor type, correlation ID, time |

**Lead states:** discovered → qualified / needs_review / excluded / expired → drafted → contacted when provider-accepted → replied / closed. Keep exclusion reason and authoritative evidence.
**Outbound states:** draft → approved → queued → sending → accepted / failed / unknown / blocked. A later bounce adds a separate delivery event, without rewriting provider acceptance. Owner pause keeps the item pending or blocked, never marks it accepted. Approvals bind to exact recipient, subject/body, sender, résumé hash and relevant rule revision. Editing invalidates approval.
**Inbox states:** unmatched → matched → categorized → action queued or archived. Reprocessing the same mailbox item must not create duplicate actions.

## Metrics (local selected period)
- **Job emails sent** and **freelance emails sent:** unique *live* accepted outbound messages for that category, by accepted_at and configured local dates. Keep demo counts separate. Show bounces and unknown outcomes separately; do not claim delivery.
- **Replies:** distinct new matched inbound human responses in the period, with automated receipts and delivery notices excluded. Flag interested replies separately.
- **Interviews:** distinct verified invite actions; distinguish pending, confirmed, completed, canceled. A suggested slot is not confirmed.
- **Needs action:** open review tasks at query time (not sent count); include manual apply, invalid OAuth, unknown send and unmatched invite.
- **Freelance target:** show qualified found, contactable, attempted and accepted separately, plus shortfall reason when fewer than requested. Clicking any count yields the exact underlying records.
