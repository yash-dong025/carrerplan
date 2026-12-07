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

Import `n8n/jobs.json`, `n8n/freelance.json`, and `n8n/inbox.json` into n8n. Workflows are inactive, use loopback API calls, and contain no credentials. Update schedule nodes if owner changes local slots; API run idempotency keys prevent duplicate slots.
