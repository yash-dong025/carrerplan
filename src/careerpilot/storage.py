from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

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
"""


class Store:
    def __init__(self, path: Path | None = None):
        self.path = path or database_path()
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
            connection.execute(
                "INSERT OR IGNORE INTO owner_profile (id, updated_at) VALUES (1, ?)",
                (utc_now(),),
            )
        try:
            self.path.parent.chmod(0o700)
            self.path.chmod(0o600)
        except OSError:
            pass

    @staticmethod
    def row(row: sqlite3.Row | None) -> dict[str, Any] | None:
        return dict(row) if row else None

    def settings(self) -> dict[str, Any]:
        with self.connect() as connection:
            return self.row(connection.execute("SELECT * FROM settings WHERE id=1").fetchone()) or {}

    def update_settings(self, values: dict[str, Any]) -> dict[str, Any]:
        allowed = {"mode", "global_pause", "jobs_pause", "freelance_pause", "timezone"}
        updates = {k: values[k] for k in values if k in allowed}
        if updates:
            assignments = ", ".join(f"{key}=?" for key in updates)
            with self.connect() as connection:
                connection.execute(f"UPDATE settings SET {assignments}, revision=revision+1 WHERE id=1", tuple(updates.values()))
        return self.settings()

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
            return self.row(connection.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone())

    def list_drafts(self, state: str | None = None) -> list[dict[str, Any]]:
        with self.connect() as connection:
            query = "SELECT d.*, l.pipeline, l.employer, l.title FROM drafts d JOIN leads l ON l.id=d.lead_id"
            args: tuple[Any, ...] = ()
            if state:
                query += " WHERE d.state=?"
                args = (state,)
            return [dict(row) for row in connection.execute(query + " ORDER BY d.rowid DESC", args).fetchall()]

    def get_draft(self, draft_id: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            return self.row(connection.execute("SELECT d.*, l.pipeline, l.employer, l.title FROM drafts d JOIN leads l ON l.id=d.lead_id WHERE d.id=?", (draft_id,)).fetchone())

    def dashboard(self, day: str | None = None) -> dict[str, Any]:
        with self.connect() as connection:
            def count(sql: str, args: tuple[Any, ...] = ()) -> int:
                return int(connection.execute(sql, args).fetchone()[0])
            settings = self.row(connection.execute("SELECT * FROM settings WHERE id=1").fetchone()) or {}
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
            return {
                "mode": settings.get("mode", "demo"),
                "paused": bool(settings.get("global_pause")),
                "timezone": settings.get("timezone", "Asia/Kolkata"),
                "leads": count("SELECT COUNT(*) FROM leads WHERE status NOT IN ('excluded','expired')"),
                "jobs_found": count("SELECT COUNT(*) FROM leads WHERE pipeline='jobs' AND status NOT IN ('excluded','expired')"),
                "freelance_qualified": count("SELECT COUNT(*) FROM leads WHERE pipeline='freelance' AND status='qualified'"),
                "drafts": count("SELECT COUNT(*) FROM drafts WHERE state='draft'"),
                "approved": count("SELECT COUNT(*) FROM drafts WHERE state='approved'"),
                "accepted_demo": count(f"SELECT COUNT(*) FROM outbound WHERE state='accepted'{accepted_filter}", accepted_args),
                "human_replies": count(f"SELECT COUNT(*) FROM inbound_events WHERE classification IN ('human_reply','interested'){received_filter}", received_args),
                "interviews": count(f"SELECT COUNT(*) FROM inbound_events WHERE classification='invitation'{received_filter}", received_args),
                "needs_action": count("SELECT COUNT(*) FROM drafts WHERE state IN ('draft','blocked')") + count(f"SELECT COUNT(*) FROM inbound_events WHERE classification='invitation'{received_filter}", received_args),
                "recent_activity": [dict(row) for row in connection.execute("SELECT * FROM audit_events ORDER BY created_at DESC LIMIT 12").fetchall()],
            }
