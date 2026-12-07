# CareerPilot local-first MVP

Offline demo path: fixture leads and inbox events load into SQLite, dry-runs create drafts, owner approval binds exact draft content, and demo enqueue returns a synthetic receipt. No external provider sends occur in default mode.

## Run

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
uvicorn careerpilot.api:app --reload
streamlit run dashboard/app.py
```

Run tests with `python -m pytest -q`. Set `CAREERPILOT_MODE=live` only after a real adapter and owner review are added; current live enqueue remains blocked.

## v1 Mac Work Session

Run API and dashboard on Mac localhost. In dashboard, set interval, select **Start**, and Work Session immediately checks jobs, freelance leads, and inbox. It repeats only while Mac and worker process stay awake. **Pause** blocks new session runs and outbound sends. Restart returns session to Idle while SQLite preserves prior runs. `python -m careerpilot.session_worker` runs interval ticks; use `--once` for a single due check. Uncertain outbound records become `unknown` and require provider reconciliation before retry.

Native Mac and Android apps, private phone access, offline cache, Gmail live transport, and always-on hosting are future phases. See [FUTURE_ROADMAP.md](FUTURE_ROADMAP.md) and [API.md](API.md). Existing Docker/VPS files are optional future artifacts; v1 does not activate them.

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
