from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .config import FIXTURE_DIR, database_path
from .domain import utc_now


SCHEMA = """
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA busy_timeout = 5000;
CREATE TABLE IF NOT EXISTS settings (
  id INTEGER PRIMARY KEY CHECK (id = 1), mode TEXT NOT NULL DEFAULT 'demo',
  global_pause INTEGER NOT NULL DEFAULT 0, jobs_pause INTEGER NOT NULL DEFAULT 0,
  freelance_pause INTEGER NOT NULL DEFAULT 0, timezone TEXT NOT NULL DEFAULT 'Asia/Kolkata',
  revision INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS preferences (
  id INTEGER PRIMARY KEY CHECK (id = 1), jobs_daily_cap INTEGER NOT NULL DEFAULT 15,
  freelance_daily_cap INTEGER NOT NULL DEFAULT 15, auto_jobs_requested INTEGER NOT NULL DEFAULT 1,
  auto_freelance_requested INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS posts (
  id TEXT PRIMARY KEY, url TEXT NOT NULL UNIQUE, text TEXT NOT NULL, author TEXT NOT NULL,
  source_kind TEXT NOT NULL DEFAULT 'manual', is_demo INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS portfolio (
  id TEXT PRIMARY KEY, url TEXT NOT NULL UNIQUE, name TEXT NOT NULL, description TEXT NOT NULL,
  approved_facts TEXT NOT NULL DEFAULT '[]', languages TEXT NOT NULL DEFAULT '[]',
  source_kind TEXT NOT NULL DEFAULT 'manual', is_demo INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS runs (
  id TEXT PRIMARY KEY, pipeline TEXT NOT NULL, run_key TEXT NOT NULL UNIQUE,
  trigger TEXT NOT NULL, state TEXT NOT NULL, fetched_count INTEGER NOT NULL DEFAULT 0,
  eligible_count INTEGER NOT NULL DEFAULT 0, deduped_count INTEGER NOT NULL DEFAULT 0,
  failure_category TEXT, started_at TEXT NOT NULL, finished_at TEXT
);
CREATE TABLE IF NOT EXISTS leads (
  id TEXT PRIMARY KEY, pipeline TEXT NOT NULL, identity TEXT NOT NULL UNIQUE,
  employer TEXT, title TEXT, source_url TEXT NOT NULL, observed_at TEXT NOT NULL,
  expiry TEXT, geography TEXT, status TEXT NOT NULL, score INTEGER NOT NULL,
  evidence TEXT NOT NULL, contact_email TEXT, buyer_intent TEXT, exclusion_reason TEXT,
  provider_id TEXT
);
CREATE TABLE IF NOT EXISTS drafts (
  id TEXT PRIMARY KEY, lead_id TEXT NOT NULL REFERENCES leads(id), recipient TEXT NOT NULL,
  subject TEXT NOT NULL, body TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 1,
  approval_hash TEXT, state TEXT NOT NULL DEFAULT 'draft', approved_at TEXT
);
CREATE TABLE IF NOT EXISTS outbound (
  id TEXT PRIMARY KEY, draft_id TEXT NOT NULL REFERENCES drafts(id), idempotency_key TEXT NOT NULL UNIQUE,
  state TEXT NOT NULL, provider_message_id TEXT UNIQUE, attempted_at TEXT, accepted_at TEXT, reason TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS one_outbound_per_draft ON outbound(draft_id);
CREATE TABLE IF NOT EXISTS inbound_events (
  id TEXT PRIMARY KEY, provider_message_id TEXT NOT NULL UNIQUE, thread_id TEXT,
  lead_id TEXT REFERENCES leads(id), classification TEXT NOT NULL, safe_preview TEXT NOT NULL,
  received_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_events (
  id TEXT PRIMARY KEY, object_type TEXT NOT NULL, object_id TEXT NOT NULL,
  prior_state TEXT, new_state TEXT NOT NULL, reason TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS owner_profile (
  id INTEGER PRIMARY KEY CHECK (id = 1), revision INTEGER NOT NULL DEFAULT 1,
  display_name TEXT, location TEXT, roles TEXT NOT NULL DEFAULT '[]',
  graduation_year INTEGER, preferred_geography TEXT NOT NULL DEFAULT '[]',
  freelance_services TEXT NOT NULL DEFAULT '[]', skills TEXT NOT NULL DEFAULT '[]',
  work_samples TEXT NOT NULL DEFAULT '[]', updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS resume_version (
  id TEXT PRIMARY KEY, private_path TEXT NOT NULL, sha256 TEXT NOT NULL UNIQUE,
  mime TEXT NOT NULL, bytes INTEGER NOT NULL, uploaded_at TEXT NOT NULL,
  active INTEGER NOT NULL DEFAULT 0 CHECK (active IN (0, 1))
);
CREATE TABLE IF NOT EXISTS work_session (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  state TEXT NOT NULL DEFAULT 'idle' CHECK (state IN ('idle', 'running', 'paused')),
  interval_minutes INTEGER NOT NULL DEFAULT 60 CHECK (interval_minutes BETWEEN 1 AND 1440),
  started_at TEXT,
  paused_at TEXT,
  last_run_at TEXT,
  last_run_id TEXT,
  next_run_at TEXT,
  revision INTEGER NOT NULL DEFAULT 1
);
"""


class Store:
    def __init__(self, path: Path | None = None, reset_session: bool = True):
        self.path = path or database_path()
        self.reset_session = reset_session
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=5)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        return connection

    def initialize(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as connection:
            connection.executescript(SCHEMA)
            connection.execute("INSERT OR IGNORE INTO settings (id) VALUES (1)")
            connection.execute("INSERT OR IGNORE INTO preferences (id) VALUES (1)")
            columns = {row[1] for row in connection.execute("PRAGMA table_info(leads)")}
            for name, definition in (("source_kind", "TEXT NOT NULL DEFAULT 'demo'"), ("contact_verified", "INTEGER NOT NULL DEFAULT 0")):
                if name not in columns:
                    connection.execute(f"ALTER TABLE leads ADD COLUMN {name} {definition}")
            connection.execute("UPDATE leads SET contact_verified=1 WHERE source_kind='demo' AND contact_email IS NOT NULL")
            connection.execute(
                "INSERT OR IGNORE INTO owner_profile (id, updated_at) VALUES (1, ?)",
                (utc_now(),),
            )
            connection.execute("INSERT OR IGNORE INTO work_session (id) VALUES (1)")
            # A process restart never resumes work automatically. Run history
            # remains durable, while active session state returns to Idle.
            if self.reset_session:
                connection.execute(
                    "UPDATE work_session SET state='idle', started_at=NULL, paused_at=NULL, next_run_at=NULL, revision=revision+1 WHERE id=1"
                )
        try:
            self.path.parent.chmod(0o700)
            self.path.chmod(0o600)
        except OSError:
            pass
        self.reconcile_interrupted_outbound()

    @staticmethod
    def row(row: sqlite3.Row | None) -> dict[str, Any] | None:
        return dict(row) if row else None

    def settings(self) -> dict[str, Any]:
        with self.connect() as connection:
            return self.row(connection.execute("SELECT * FROM settings WHERE id=1").fetchone()) or {}

    def update_settings(self, values: dict[str, Any]) -> dict[str, Any]:
        if "timezone" in values:
            try:
                ZoneInfo(values["timezone"])
            except (ZoneInfoNotFoundError, ValueError, TypeError):
                raise ValueError("timezone must be a valid IANA timezone") from None
        allowed = {"mode", "global_pause", "jobs_pause", "freelance_pause", "timezone"}
        updates = {k: values[k] for k in values if k in allowed}
        if updates:
            assignments = ", ".join(f"{key}=?" for key in updates)
            with self.connect() as connection:
                connection.execute(f"UPDATE settings SET {assignments}, revision=revision+1 WHERE id=1", tuple(updates.values()))
        return self.settings()

    @staticmethod
    def _session_from_row(row: sqlite3.Row | None) -> dict[str, Any]:
        if not row:
            return {
                "id": 1,
                "state": "idle",
                "interval_minutes": 60,
                "started_at": None,
                "paused_at": None,
                "last_run_at": None,
                "last_run_id": None,
                "next_run_at": None,
                "revision": 0,
            }
        return dict(row)

    def work_session(self) -> dict[str, Any]:
        with self.connect() as connection:
            return self._session_from_row(connection.execute("SELECT * FROM work_session WHERE id=1").fetchone())

    def update_work_session(self, interval_minutes: int) -> dict[str, Any]:
        if not 1 <= interval_minutes <= 1440:
            raise ValueError("interval_minutes must be between 1 and 1440")
        with self.connect() as connection:
            session = self._session_from_row(connection.execute("SELECT * FROM work_session WHERE id=1").fetchone())
            next_run_at = session["next_run_at"]
            if session["state"] == "running":
                next_run_at = self._next_run_at(utc_now(), interval_minutes)
            connection.execute(
                "UPDATE work_session SET interval_minutes=?, next_run_at=?, revision=revision+1 WHERE id=1",
                (interval_minutes, next_run_at),
            )
        return self.work_session()

    def start_work_session(self) -> dict[str, Any]:
        now = utc_now()
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            session = self._session_from_row(connection.execute("SELECT * FROM work_session WHERE id=1").fetchone())
            if session["state"] == "running":
                return session | {"idempotent_replay": True}
            connection.execute(
                "UPDATE work_session SET state='running', started_at=COALESCE(started_at, ?), paused_at=NULL, next_run_at=?, revision=revision+1 WHERE id=1",
                (now, self._next_run_at(now, session["interval_minutes"])),
            )
            return self._session_from_row(connection.execute("SELECT * FROM work_session WHERE id=1").fetchone())

    def pause_work_session(self) -> dict[str, Any]:
        with self.connect() as connection:
            connection.execute(
                "UPDATE work_session SET state='paused', paused_at=?, next_run_at=NULL, revision=revision+1 WHERE id=1",
                (utc_now(),),
            )
        return self.work_session()

    @staticmethod
    def _next_run_at(last_run_at: str, interval_minutes: int) -> str:
        parsed = datetime.fromisoformat(last_run_at)
        return (parsed + timedelta(minutes=interval_minutes)).replace(microsecond=0).isoformat()

    def record_session_run(self, run: dict[str, Any]) -> dict[str, Any]:
        finished_at = run.get("finished_at") or utc_now()
        with self.connect() as connection:
            session = self._session_from_row(connection.execute("SELECT * FROM work_session WHERE id=1").fetchone())
            next_run_at = (
                self._next_run_at(finished_at, session["interval_minutes"])
                if session["state"] == "running"
                else None
            )
            connection.execute(
                "UPDATE work_session SET last_run_at=?, last_run_id=?, next_run_at=?, revision=revision+1 WHERE id=1",
                (finished_at, run.get("id"), next_run_at),
            )
        return self.work_session()

    @staticmethod
    def _profile_from_row(row: sqlite3.Row | None) -> dict[str, Any]:
        if not row:
            return {
                "id": 1,
                "revision": 0,
                "display_name": None,
                "location": None,
                "roles": [],
                "graduation_year": None,
                "preferred_geography": [],
                "freelance_services": [],
                "skills": [],
                "work_samples": [],
                "updated_at": None,
            }
        result = dict(row)
        for key in ("roles", "preferred_geography", "freelance_services", "skills", "work_samples"):
            try:
                result[key] = json.loads(result[key])
            except (TypeError, json.JSONDecodeError):
                result[key] = []
        return result

    def get_profile(self) -> dict[str, Any]:
        with self.connect() as connection:
            row = connection.execute("SELECT * FROM owner_profile WHERE id=1").fetchone()
        return self._profile_from_row(row)

    def update_profile(self, values: dict[str, Any]) -> dict[str, Any]:
        allowed = {
            "display_name",
            "location",
            "roles",
            "graduation_year",
            "preferred_geography",
            "freelance_services",
            "skills",
            "work_samples",
        }
        updates: dict[str, Any] = {}
        for key, value in values.items():
            if key not in allowed:
                continue
            updates[key] = json.dumps(value) if isinstance(value, list) else value
        if updates:
            updates["updated_at"] = utc_now()
            assignments = ", ".join(f"{key}=?" for key in updates)
            with self.connect() as connection:
                connection.execute(
                    f"UPDATE owner_profile SET {assignments}, revision=revision+1 WHERE id=1",
                    tuple(updates.values()),
                )
        return self.get_profile()

    def list_resumes(self) -> list[dict[str, Any]]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT id, private_path, sha256, mime, bytes, uploaded_at, active "
                "FROM resume_version ORDER BY uploaded_at DESC"
            ).fetchall()
        return [self._resume_from_row(row) for row in rows]

    @staticmethod
    def _resume_from_row(row: sqlite3.Row | None) -> dict[str, Any] | None:
        if not row:
            return None
        result = dict(row)
        result["active"] = bool(result["active"])
        return result

    def get_resume(self, resume_id: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            return self._resume_from_row(
                connection.execute(
                    "SELECT id, private_path, sha256, mime, bytes, uploaded_at, active "
                    "FROM resume_version WHERE id=?",
                    (resume_id,),
                ).fetchone()
            )

    def get_resume_by_sha256(self, sha256: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            return self._resume_from_row(
                connection.execute(
                    "SELECT id, private_path, sha256, mime, bytes, uploaded_at, active "
                    "FROM resume_version WHERE sha256=?",
                    (sha256,),
                ).fetchone()
            )

    def add_resume(self, metadata: dict[str, Any]) -> dict[str, Any]:
        with self.connect() as connection:
            existing = connection.execute(
                "SELECT id, private_path, sha256, mime, bytes, uploaded_at, active "
                "FROM resume_version WHERE sha256=?",
                (metadata["sha256"],),
            ).fetchone()
            if existing:
                return self._resume_from_row(existing) | {"idempotent_replay": True}  # type: ignore[operator]
            try:
                connection.execute(
                    "INSERT INTO resume_version "
                    "(id, private_path, sha256, mime, bytes, uploaded_at, active) "
                    "VALUES (?, ?, ?, ?, ?, ?, 0)",
                    tuple(metadata[key] for key in ("id", "private_path", "sha256", "mime", "bytes", "uploaded_at")),
                )
            except sqlite3.IntegrityError:
                duplicate = connection.execute(
                    "SELECT id, private_path, sha256, mime, bytes, uploaded_at, active "
                    "FROM resume_version WHERE sha256=?",
                    (metadata["sha256"],),
                ).fetchone()
                if duplicate:
                    return self._resume_from_row(duplicate) | {"idempotent_replay": True}  # type: ignore[operator]
                raise
        return self.get_resume(metadata["id"]) or {}

    def activate_resume(self, resume_id: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            target = connection.execute("SELECT id FROM resume_version WHERE id=?", (resume_id,)).fetchone()
            if not target:
                return None
            connection.execute("UPDATE resume_version SET active=0 WHERE active=1")
            connection.execute("UPDATE resume_version SET active=1 WHERE id=?", (resume_id,))
            connection.execute("UPDATE owner_profile SET revision=revision+1, updated_at=? WHERE id=1", (utc_now(),))
        return self.get_resume(resume_id)

    def add_audit(self, connection: sqlite3.Connection, object_type: str, object_id: str, prior: str | None, new: str, reason: str) -> None:
        connection.execute(
            "INSERT INTO audit_events VALUES (?, ?, ?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), object_type, object_id, prior, new, reason, utc_now()),
        )

    def reconcile_interrupted_outbound(self, outbound_id: str | None = None) -> list[dict[str, Any]]:
        """Quarantine unfinished attempts; never retry without provider reconciliation."""
        with self.connect() as connection:
            query = "SELECT * FROM outbound WHERE state IN ('queued', 'sending')"
            args: tuple[Any, ...] = ()
            if outbound_id:
                query += " AND id=?"
                args = (outbound_id,)
            rows = connection.execute(query, args).fetchall()
            reason = "interrupted outbound attempt; provider reconciliation required"
            for row in rows:
                connection.execute(
                    "UPDATE outbound SET state='unknown', reason=? WHERE id=?",
                    (reason, row["id"]),
                )
                self.add_audit(connection, "outbound", row["id"], row["state"], "unknown", reason)
            if rows:
                ids = tuple(row["draft_id"] for row in rows)
                placeholders = ",".join("?" for _ in ids)
                connection.execute(
                    f"UPDATE drafts SET state='blocked' WHERE id IN ({placeholders}) AND state='approved'",
                    ids,
                )
            return [dict(row) | {"state": "unknown", "reason": reason} for row in rows]

    def seed_fixtures(self, fixture_path: Path | None = None) -> None:
        fixture_path = fixture_path or FIXTURE_DIR / "demo.json"
        data = json.loads(fixture_path.read_text())
        with self.connect() as connection:
            existing = connection.execute("SELECT COUNT(*) FROM leads").fetchone()[0]
            if existing:
                return
            for record in data.get("leads", []):
                connection.execute(
                    """INSERT INTO leads
                    (id, pipeline, identity, employer, title, source_url, observed_at, expiry, geography,
                     status, score, evidence, contact_email, buyer_intent, exclusion_reason, provider_id)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    tuple(record.get(key) for key in (
                        "id", "pipeline", "identity", "employer", "title", "source_url", "observed_at",
                        "expiry", "geography", "status", "score", "evidence", "contact_email", "buyer_intent",
                        "exclusion_reason", "provider_id",
                    )),
                )
            connection.execute("UPDATE leads SET contact_verified=1 WHERE source_kind='demo' AND contact_email IS NOT NULL")
            for event in data.get("inbound_events", []):
                connection.execute(
                    "INSERT INTO inbound_events (id, provider_message_id, thread_id, lead_id, classification, safe_preview, received_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    tuple(event.get(key) for key in ("id", "provider_message_id", "thread_id", "lead_id", "classification", "safe_preview", "received_at")),
                )

    def get_lead(self, lead_id: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            return self.row(connection.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone())

    def list_leads(self, pipeline: str | None = None) -> list[dict[str, Any]]:
        with self.connect() as connection:
            if pipeline:
                rows = connection.execute("SELECT * FROM leads WHERE pipeline=? ORDER BY score DESC, observed_at DESC", (pipeline,)).fetchall()
            else:
                rows = connection.execute("SELECT * FROM leads ORDER BY score DESC, observed_at DESC").fetchall()
            return [dict(row) for row in rows]

    def get_run_by_key(self, run_key: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            return self.row(connection.execute("SELECT * FROM runs WHERE run_key=?", (run_key,)).fetchone())

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            row = self.row(connection.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone())
            return row | {"is_demo":True} if row else None

    def list_drafts(self, state: str | None = None) -> list[dict[str, Any]]:
        with self.connect() as connection:
            query = "SELECT d.*, l.pipeline, l.employer, l.title, l.source_kind FROM drafts d JOIN leads l ON l.id=d.lead_id"
            args: tuple[Any, ...] = ()
            if state:
                query += " WHERE d.state=?"
                args = (state,)
            return [dict(row) | {"is_demo":row["source_kind"] == "demo"} for row in connection.execute(query + " ORDER BY d.rowid DESC", args).fetchall()]

    def get_draft(self, draft_id: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            row = self.row(connection.execute("SELECT d.*, l.pipeline, l.employer, l.title, l.source_kind FROM drafts d JOIN leads l ON l.id=d.lead_id WHERE d.id=?", (draft_id,)).fetchone())
            return row | {"is_demo":row["source_kind"] == "demo"} if row else None

    def dashboard(self, day: str | None = None) -> dict[str, Any]:
        with self.connect() as connection:
            def count(sql: str, args: tuple[Any, ...] = ()) -> int:
                return int(connection.execute(sql, args).fetchone()[0])
            settings = self.row(connection.execute("SELECT * FROM settings WHERE id=1").fetchone()) or {}
            session = self._session_from_row(connection.execute("SELECT * FROM work_session WHERE id=1").fetchone())
            accepted_filter = received_filter = ""
            accepted_args: tuple[Any, ...] = ()
            received_args: tuple[Any, ...] = ()
            if day:
                local_day = datetime.strptime(day, "%Y-%m-%d").date()
                zone = ZoneInfo(settings.get("timezone", "Asia/Kolkata"))
                start = datetime.combine(local_day, time.min, tzinfo=zone).astimezone(timezone.utc)
                end = (datetime.combine(local_day, time.min, tzinfo=zone) + timedelta(days=1)).astimezone(timezone.utc)
                start_text, end_text = start.isoformat(), end.isoformat()
                accepted_filter = " AND accepted_at >= ? AND accepted_at < ?"
                received_filter = " AND received_at >= ? AND received_at < ?"
                accepted_args = received_args = (start_text, end_text)
            last_run = connection.execute(
                "SELECT id, pipeline, trigger, state, started_at, finished_at FROM runs "
                "WHERE finished_at IS NOT NULL ORDER BY finished_at DESC LIMIT 1"
            ).fetchone()
            live_sends = count(
                f"SELECT COUNT(*) FROM outbound WHERE state='accepted' AND provider_message_id NOT LIKE 'demo-%'{accepted_filter}",
                accepted_args,
            )
            return {
                "mode": settings.get("mode", "demo"),
                "paused": bool(settings.get("global_pause")),
                "timezone": settings.get("timezone", "Asia/Kolkata"),
                "session": session,
                "last_run_at": (last_run["finished_at"] if last_run else None),
                "next_run_at": session.get("next_run_at"),
                "last_run": dict(last_run) if last_run else None,
                "leads": count("SELECT COUNT(*) FROM leads WHERE status NOT IN ('excluded','expired')"),
                "jobs_found": count("SELECT COUNT(*) FROM leads WHERE pipeline='jobs' AND status NOT IN ('excluded','expired')"),
                "freelance_qualified": count("SELECT COUNT(*) FROM leads WHERE pipeline='freelance' AND status='qualified'"),
                "drafts": count("SELECT COUNT(*) FROM drafts WHERE state='draft'"),
                "approved": count("SELECT COUNT(*) FROM drafts WHERE state='approved'"),
                "accepted_demo": count(f"SELECT COUNT(*) FROM outbound WHERE state='accepted' AND provider_message_id LIKE 'demo-%'{accepted_filter}", accepted_args),
                "live_sends": live_sends,
                "draft_count": count("SELECT COUNT(*) FROM drafts WHERE state IN ('draft', 'approved')"),
                "live_sends_enabled": False,
                "human_replies": count(f"SELECT COUNT(*) FROM inbound_events WHERE classification IN ('human_reply','interested'){received_filter}", received_args),
                "interviews": count(f"SELECT COUNT(*) FROM inbound_events WHERE classification='invitation'{received_filter}", received_args),
                "needs_action": count("SELECT COUNT(*) FROM drafts WHERE state IN ('draft','blocked')") + count(f"SELECT COUNT(*) FROM inbound_events WHERE classification='invitation'{received_filter}", received_args),
                "recent_activity": [dict(row) for row in connection.execute("SELECT * FROM audit_events ORDER BY created_at DESC LIMIT 12").fetchall()],
            }
