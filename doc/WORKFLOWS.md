# Workflow design

## Jobs (10:00 IST) and freelance (15:00 IST)
1. Claim a planned run slot and lock its pipeline. Check owner preferences, mode and connectors.
2. Import alerts, feeds and configured official discovery inputs. Normalize source links; dedup against DB and relevant recent Sent. Record per-source failures and partial results. Keep provenance and timestamps.
3. Filter and rank. Default: jobs in Rajkot, no fees/unpaid; explicitly mark unknown eligibility. Freelance: distinguish real buyer briefs from suggestions based on a public website gap. Store qualifying, contactable and deadline-aware lists separately.
4. Verify authorized contact route and active listing before creating a draft. Reuse only approved owner facts. Classify manual routes, submit nothing there.
5. Queue authorized first contacts. If not eligible for automatic mode, require review. After queue claim recheck pause, exact recipient version, suppressions, caps, freshness and prerequisites. Job attachments must be checksum-verified.
6. Record an immutable per-attempt result. Drop duplicates; quarantine ambiguous outcomes; build daily dashboard counts and actionable reasons. Show no-message days honestly, including unfilled lead targets.

## Inbox (18:00 IST)
1. Read tracked project threads and alert queries, using saved cursors/overlap windows. Store IDs idempotently. Keep unrelated mail out.
2. Categorize new items: human reply, interested, invitation, decline, opt-out, acknowledged, auto-reply, delaying delivery status, permanent bounce, unclassified. Match through thread IDs and reply headers first; ambiguous results enter review.
3. Suppress opt-outs immediately. Surface positive replies, deadlines and interview details. Draft possible responses without signing up, accepting, quoting, opening unverified links or sending them.
4. Update dashboard and run receipt. Review queue is the default owner notification surface; optional notification connector is disabled until configured.

## n8n deliverable
Provide importable `jobs.json`, `freelance.json`, `inbox.json` with Schedule Trigger + manual entry, HTTP request to local API, response handling and a short import guide. Settings belong in backend with workflow-specific expected slot/time validated server-side; document where the trigger time must be updated if the user edits the schedule. Schedule workflow timezone explicitly. Do not embed credentials in workflow exports. On sleep/restart, show missed slots and allow a safe catch-up dry-run, never burst-send. Manual runs go through identical gates.

## Owner command examples
- “Only look for remote India internships this week” → preview updated type/location and expiry; confirm or edit.
- “Pause freelance emails today” → disable that pipeline’s outbound immediately and display cutoff/resume state; running worker rechecks gate before each new outbound.
- “How many jobs did we apply to today?” → query accepted live job sends for owner timezone; show failed/unverified separately.
