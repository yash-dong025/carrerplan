# CareerPilot roadmap

## v1: build now

- Custom HTML/CSS/JavaScript dashboard on Mac localhost, served by FastAPI. Streamlit is a retained legacy UI.
- FastAPI `/v1` backend with SQLite source of truth.
- Demo fixtures for jobs, internships, freelance leads, inbox, LinkedIn manual records, and GitHub metadata.
- Mac-only Work Session: Start Work, Pause Work, immediate checks, configurable awake-session interval.
- Restart-safe state: session returns Idle; completed runs remain in SQLite; interrupted outbound becomes `unknown` and cannot retry blindly.
- Live sending disabled. Draft approval and demo receipts remain separate from live sends.
- n8n files remain importable for later scheduling, but local v1 uses Mac Work Session.

## Later phases

1. Mac desktop client using same FastAPI API. No direct SQLite access.
2. Android client using same API. Private authenticated access only while Mac backend is awake.
3. Read-only offline cache with last-sync timestamp. Cached data cannot approve or send.
4. Gmail OAuth read/reconcile/send adapters. Enable only after owner review and explicit live policy.
5. GitHub read-only repository adapter and LinkedIn alert/manual-post adapters.
6. Optional always-on Linux hosting using existing Compose artifacts. Activate only after backup, private access, and security review.

Native clients never run bot schedules, open SQLite, or approve/send while backend is offline. No Vercel deployment planned.
