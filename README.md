# CareerPilot — local career workspace

A custom browser dashboard with a FastAPI backend, durable SQLite state, and Mac Work Sessions. Jobs, internships, freelance leads, drafts, inbox, LinkedIn, portfolio, and preferences share one local API. External sending remains disabled during development.

## Run

```bash
uv sync --extra test --extra gmail
uv run python -m careerpilot
```

Open **http://127.0.0.1:8787**. Select the demo workspace to try synthetic records, or enter your configured `CAREERPILOT_API_TOKEN`. The token stays in the browser tab's session storage. Use `--port 8788` or `CAREERPILOT_PORT` if the default port is occupied. The server binds only to loopback. `.env` settings load at startup.

Run tests with `uv run --extra test pytest -q`. No network calls or real mail occur in automated tests. Live sending remains blocked even if a preference requests automation. Demo receipts are synthetic, not delivery confirmations.

## v1 Mac Work Session

In the dashboard, set an interval and select **Start Work**. Jobs, freelance, and inbox pipelines run immediately and repeat while Mac and server remain awake. One background scheduler runs inside the local server; no extra worker command is needed. **Pause Work** blocks new work and outbound attempts. Restart returns session to Idle and retains prior results. Uncertain outbound records stay blocked pending provider evidence.

## Working views and sources

- Overview: actual stored counts, run receipts, recent activity, and next run. Daily caps are editable in Settings.
- Jobs / Freelance: filter, search, inspect provenance, add a manual lead, and prepare a draft from verified contact details.
- Drafts: edit exact recipient/subject/body, invalidate prior approval on edit, approve, reject, and simulate a provider receipt. Paused work and quota limits remain authoritative.
- Inbox: synthetic work-thread examples plus explicitly tracked Gmail metadata. Add a Gmail thread ID and sync only those threads; message bodies and unrelated inbox mail are not imported. Classification is a review hint and never sends a reply.
- LinkedIn: save a URL and pasted post text; manual handoff only.
- GitHub: import public repository metadata read-only, preview it, and save approved portfolio facts. No repository writes.
- Settings: edit factual profile fields, upload a PDF to private storage, select a resume version, set daily caps, and save automation preferences. Live sending remains disabled.

All local/manual records persist in SQLite. Current automated discovery runners use clearly labelled fixtures. Manual lead entry and public GitHub import work without search-provider credentials. Real job-feed discovery and automatic Gmail outreach are not advertised as active.

Read-only Gmail authorization setup: [doc/GMAIL_SETUP.md](doc/GMAIL_SETUP.md). A connected account is separate from demo pipeline data. Network reads run only after an explicit connector action.

Native Mac and Android apps, private phone access, offline cache, Gmail live transport, and always-on hosting are future phases. See [FUTURE_ROADMAP.md](FUTURE_ROADMAP.md) and [API.md](API.md). Existing Docker/VPS and legacy Streamlit files are retained as optional artifacts; the primary local app uses neither. The legacy dashboard requires the `legacy-dashboard` dependency extra.

## Existing automation handover

Keep existing ChatGPT/n8n sending automations unchanged during local testing. Before activating CareerPilot live sends, pause the old sender, preserve its contact history, and import/review suppression and prior-contact records. Reconcile uncertain provider results before any retry. Run one owner-selected test recipient through exact preview and approval, then enable each pipeline separately. Do not run two outbound systems for the same recipients. Current code does not activate live sending.

Import `n8n/jobs.json`, `n8n/freelance.json`, and `n8n/inbox.json` into n8n. Workflows are inactive, use loopback API calls, and contain no credentials. Update schedule nodes if owner changes local slots; API run idempotency keys prevent duplicate slots.

## Always-on Linux VPS (private dry-run)

Compose keeps API, dashboard, and n8n on a private Docker network. Host ports bind to loopback only. `CAREERPILOT_MODE=demo` is fixed in Compose, so this deployment cannot send live mail. API routes require `CAREERPILOT_API_TOKEN`; use an SSH tunnel for dashboard access.

```bash
cp deploy/.env.example .env
# Replace both placeholder values in .env. Keep .env and private_data out of Git.
mkdir -p private_data/careerpilot private_data/n8n private_data/ollama
docker compose config --quiet
docker compose build --pull=false
docker compose up -d api dashboard n8n
./deploy/verify.sh
```

Open dashboard through an SSH tunnel from the owner device:

```bash
ssh -N -L 8501:127.0.0.1:8501 -L 5678:127.0.0.1:5678 user@vps-host
```

Then open `http://127.0.0.1:8501`. Open n8n at `http://127.0.0.1:5678`; create its owner account, then import the three inactive workflows. Compose workflows call `http://api:8000` inside the private network. An n8n instance outside Compose must change each workflow URL to `http://127.0.0.1:8000` and provide its `CAREERPILOT_API_TOKEN` environment placeholder.

Back up before upgrades and retain archives with mode `600`:

```bash
./deploy/backup.sh
./deploy/restore.sh --yes /path/to/extracted/careerpilot/careerpilot.db
```

Restore stops only API, keeps a timestamped pre-restore database, and restarts API. Backups include n8n state and can contain encrypted credentials; store them privately. Test restore on a disposable VPS before relying on recovery.

Verify Mac-off scheduling after workflow import. Run from another device, or through a temporary SSH tunnel, after Mac is powered off:

```bash
export CAREERPILOT_API_BASE_URL=http://127.0.0.1:8000
export CAREERPILOT_API_TOKEN='your-private-token'
./deploy/verify_mac_off_dry_run.sh
```

Script sends one schedule-shaped dry-run to VPS API, checks `completed`, then checks dashboard activity. It never sends mail. Physical Mac shutdown remains owner-operated; automated tests cannot power off owner hardware.

Ollama is optional and never exposed publicly:

```bash
docker compose --profile ollama up -d ollama
```

The current MVP uses deterministic fixture/template behavior and does not require Ollama. If a future adapter enables Ollama, keep template fallback and human review active when Ollama is unavailable.
