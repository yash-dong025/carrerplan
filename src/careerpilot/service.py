from __future__ import annotations

import hashlib
import shutil
import uuid
from pathlib import Path
from typing import Any

from .domain import DraftContract, draft_for_lead, utc_now
from .storage import Store


class DomainError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


class CareerPilotService:
    def __init__(self, store: Store | None = None):
        self.store = store or Store()
        self.store.seed_fixtures()

    def run(self, pipeline: str, run_key: str, trigger: str = "manual") -> dict[str, Any]:
        if pipeline not in {"jobs", "freelance", "inbox"}:
            raise DomainError("pipeline must be jobs, freelance, or inbox", 422)
        existing = self.store.get_run_by_key(run_key)
        if existing:
            return {**existing, "idempotent_replay": True}
        settings = self.store.settings()
        if settings.get("global_pause") or settings.get(f"{pipeline}_pause"):
            raise DomainError("work is paused", 409)
        if self.session().get("state") == "paused":
            raise DomainError("work session is paused", 409)
        run_id = str(uuid.uuid4())
        started = utc_now()
        with self.store.connect() as connection:
            # Claim slot under SQLite write lock. Concurrent schedule/manual calls
            # see committed claim and replay instead of creating two runs.
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute("SELECT * FROM runs WHERE run_key=?", (run_key,)).fetchone()
            if existing:
                return dict(existing) | {"idempotent_replay": True}
            connection.execute(
                "INSERT INTO runs (id, pipeline, run_key, trigger, state, started_at) VALUES (?, ?, ?, ?, 'running', ?)",
                (run_id, pipeline, run_key, trigger, started),
            )
        with self.store.connect() as connection:
            if pipeline == "inbox":
                fetched = connection.execute("SELECT COUNT(*) FROM inbound_events").fetchone()[0]
                eligible = connection.execute("SELECT COUNT(*) FROM inbound_events WHERE classification IN ('human_reply','interested','invitation')").fetchone()[0]
                deduped = fetched
            else:
                fetched = connection.execute("SELECT COUNT(*) FROM leads WHERE pipeline=?", (pipeline,)).fetchone()[0]
                eligible = connection.execute(
                    "SELECT COUNT(*) FROM leads WHERE pipeline=? AND status IN ('qualified','needs_review')", (pipeline,)
                ).fetchone()[0]
                deduped = fetched
                leads = connection.execute(
                    "SELECT * FROM leads WHERE pipeline=? AND status='qualified' AND contact_email IS NOT NULL", (pipeline,)
                ).fetchall()
                for lead_row in leads:
                    lead = dict(lead_row)
                    if connection.execute("SELECT 1 FROM drafts WHERE lead_id=?", (lead["id"],)).fetchone():
                        continue
                    contract = draft_for_lead(lead)
                    draft_id = str(uuid.uuid4())
                    connection.execute(
                        "INSERT INTO drafts (id, lead_id, recipient, subject, body, state) VALUES (?, ?, ?, ?, ?, 'draft')",
                        (draft_id, lead["id"], contract.recipient, contract.subject, contract.body),
                    )
                    self.store.add_audit(connection, "draft", draft_id, None, "draft", "fixture lead qualified")
            finished = utc_now()
            connection.execute(
                "UPDATE runs SET state='completed', fetched_count=?, eligible_count=?, deduped_count=?, finished_at=? WHERE id=?",
                (fetched, eligible, deduped, finished, run_id),
            )
            self.store.add_audit(connection, "run", run_id, "running", "completed", f"{pipeline} run")
        result = self.store.get_run(run_id) or {}
        if trigger == "session":
            self.store.record_session_run(result)
        return result

    def session(self) -> dict[str, Any]:
        return self.store.work_session()

    def update_session(self, interval_minutes: int) -> dict[str, Any]:
        try:
            return self.store.update_work_session(interval_minutes)
        except ValueError as error:
            raise DomainError(str(error), 422) from error

    def start_session(self) -> dict[str, Any]:
        return self.store.start_work_session()

    def pause_session(self) -> dict[str, Any]:
        return self.store.pause_work_session()

    def run_session(self, pipelines: list[str], idempotency_key: str | None = None) -> dict[str, Any]:
        if not pipelines:
            raise DomainError("at least one pipeline is required", 422)
        if len(set(pipelines)) != len(pipelines):
            raise DomainError("pipelines must be unique", 422)
        invalid = [pipeline for pipeline in pipelines if pipeline not in {"jobs", "freelance", "inbox"}]
        if invalid:
            raise DomainError("pipeline must be jobs, freelance, or inbox", 422)
        if self.session().get("state") != "running":
            raise DomainError("work session is not running", 409)
        base_key = idempotency_key or f"session-{uuid.uuid4()}"
        runs = []
        for pipeline in pipelines:
            if self.session().get("state") != "running":
                raise DomainError("work session is not running", 409)
            runs.append(self.run(pipeline, f"{base_key}:{pipeline}", "session"))
        return {"runs": runs, "session": self.session()}

    def reconcile_outbound(self, outbound_id: str) -> dict[str, Any]:
        rows = self.store.reconcile_interrupted_outbound(outbound_id)
        if not rows:
            with self.store.connect() as connection:
                row = connection.execute("SELECT * FROM outbound WHERE id=?", (outbound_id,)).fetchone()
            if not row:
                raise DomainError("outbound not found", 404)
            return dict(row)
        return rows[0]

    def profile(self) -> dict[str, Any]:
        return self.store.get_profile()

    def update_profile(self, values: dict[str, Any]) -> dict[str, Any]:
        return self.store.update_profile(values)

    def add_resume(self, private_path: str) -> dict[str, Any]:
        root = (self.store.path.parent / "resumes").resolve()
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            root.chmod(0o700)
        except OSError:
            pass
        storage_key = private_path
        candidate = Path(storage_key)
        if candidate.is_absolute() or candidate.name != storage_key or candidate.name in {".", ".."}:
            raise DomainError("resume storage key must be a private filename", 422)
        candidate = root / storage_key
        try:
            resolved = candidate.resolve()
            resolved.relative_to(root)
        except (OSError, ValueError) as error:
            raise DomainError("resume path must stay inside private resume storage", 422) from error
        if not resolved.is_file():
            raise DomainError("resume file not found", 422)
        with resolved.open("rb") as stream:
            pdf_header = stream.read(5)
        if resolved.suffix.lower() != ".pdf" or pdf_header != b"%PDF-":
            raise DomainError("resume must be a PDF", 422)
        size = resolved.stat().st_size
        if size > 10 * 1024 * 1024:
            raise DomainError("resume exceeds 10 MiB limit", 422)
        digest = hashlib.sha256()
        with resolved.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        sha256 = digest.hexdigest()
        existing = self.store.get_resume_by_sha256(sha256)
        if existing:
            existing["idempotent_replay"] = True
            return existing
        stored_path = root / f"{uuid.uuid4()}.pdf"
        try:
            shutil.copyfile(resolved, stored_path)
        except OSError as error:
            raise DomainError("resume could not be stored", 503) from error
        try:
            stored_path.chmod(0o600)
        except OSError:
            pass
        relative_path = str(stored_path.relative_to(self.store.path.parent))
        resume_id = str(uuid.uuid4())
        result = self.store.add_resume(
            {
                "id": resume_id,
                "private_path": relative_path,
                "sha256": sha256,
                "mime": "application/pdf",
                "bytes": size,
                "uploaded_at": utc_now(),
            }
        )
        if result.get("id") != resume_id and result.get("idempotent_replay"):
            try:
                stored_path.unlink()
            except OSError:
                pass
        return result

    def resumes(self) -> list[dict[str, Any]]:
        return self.store.list_resumes()

    def activate_resume(self, resume_id: str) -> dict[str, Any]:
        result = self.store.activate_resume(resume_id)
        if not result:
            raise DomainError("resume not found", 404)
        return result

    def capabilities(self) -> dict[str, Any]:
        mode = self.store.settings().get("mode", "demo")
        inbox = {
            "status": "demo" if mode == "demo" else "disconnected",
            "state": "demo" if mode == "demo" else "disconnected",
            "read": mode == "demo",
            "write": False,
            "reason": "offline fixture; mailbox connector not configured" if mode == "demo" else "mailbox connector not configured",
        }
        portfolio = {
            "status": "read_only",
            "state": "read_only",
            "read": True,
            "write": False,
            "reason": "local approved portfolio metadata only; GitHub write connector disabled",
        }
        return {"mode": mode, "inbox": inbox, "portfolio": portfolio}

    def approve(self, draft_id: str) -> dict[str, Any]:
        draft = self.store.get_draft(draft_id)
        if not draft:
            raise DomainError("draft not found", 404)
        if draft["state"] != "draft":
            raise DomainError(f"draft state {draft['state']} cannot be approved", 409)
        contract = DraftContract(draft["lead_id"], draft["recipient"], draft["subject"], draft["body"])
        approval_hash = contract.approval_hash()
        with self.store.connect() as connection:
            connection.execute("UPDATE drafts SET state='approved', approval_hash=?, approved_at=? WHERE id=?", (approval_hash, utc_now(), draft_id))
            self.store.add_audit(connection, "draft", draft_id, "draft", "approved", "owner approved exact draft")
        return self.store.get_draft(draft_id) or {}

    def enqueue(self, draft_id: str, idempotency_key: str | None = None) -> dict[str, Any]:
        draft = self.store.get_draft(draft_id)
        if not draft:
            raise DomainError("draft not found", 404)
        key = idempotency_key or f"demo:{draft_id}:{draft['revision']}"
        # Replay check comes before mutable-state gates. A timeout/retry must return
        # the original receipt and never create a second side effect.
        with self.store.connect() as connection:
            prior = connection.execute("SELECT * FROM outbound WHERE idempotency_key=?", (key,)).fetchone()
        if prior:
            if prior["state"] in {"queued", "sending", "unknown"}:
                self.store.reconcile_interrupted_outbound(prior["id"])
                raise DomainError("outbound attempt requires reconciliation before retry", 409)
            return dict(prior) | {"idempotent_replay": True}
        settings = self.store.settings()
        pipeline_pause = settings.get(f"{draft['pipeline']}_pause")
        if settings.get("global_pause") or pipeline_pause or self.session().get("state") == "paused":
            raise DomainError("sending is paused", 409)
        if draft["state"] != "approved" or not draft.get("approval_hash"):
            raise DomainError("draft requires owner approval", 409)
        contract = DraftContract(draft["lead_id"], draft["recipient"], draft["subject"], draft["body"])
        if contract.approval_hash() != draft["approval_hash"]:
            raise DomainError("approval is stale; draft changed", 409)
        if draft["recipient"] == "manual-review-required":
            raise DomainError("verified recipient required", 422)
        with self.store.connect() as connection:
            prior_draft = connection.execute("SELECT * FROM outbound WHERE draft_id=?", (draft_id,)).fetchone()
        if prior_draft:
            if prior_draft["state"] in {"queued", "sending", "unknown"}:
                self.store.reconcile_interrupted_outbound(prior_draft["id"])
                raise DomainError("outbound attempt requires reconciliation before retry", 409)
            return dict(prior_draft) | {"idempotent_replay": True}
        is_demo = settings.get("mode", "demo") == "demo"
        outbound_id = str(uuid.uuid4())
        provider_id = f"demo-{hashlib.sha256(outbound_id.encode()).hexdigest()[:16]}" if is_demo else None
        state = "accepted" if is_demo else "blocked"
        reason = "offline fixture receipt" if is_demo else "live send adapter not configured"
        accepted_at = utc_now() if is_demo else None
        with self.store.connect() as connection:
            try:
                connection.execute(
                    "INSERT INTO outbound (id, draft_id, idempotency_key, state, provider_message_id, attempted_at, accepted_at, reason) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (outbound_id, draft_id, key, state, provider_id, utc_now(), accepted_at, reason),
                )
            except sqlite3.IntegrityError as error:
                raise DomainError("draft already has an outbound attempt", 409) from error
            next_state = "sent" if is_demo else "blocked"
            connection.execute("UPDATE drafts SET state=? WHERE id=?", (next_state, draft_id))
            self.store.add_audit(connection, "draft", draft_id, "approved", next_state, reason)
            return dict(connection.execute("SELECT * FROM outbound WHERE id=?", (outbound_id,)).fetchone())

    def preview_command(self, text: str) -> dict[str, Any]:
        normalized = text.strip().lower()
        if normalized in {"pause all", "pause all sending", "pause sending"}:
            return {"intent": "pause_all", "changes": {"global_pause": True}, "requires_confirmation": True}
        if normalized.startswith("pause freelance"):
            return {"intent": "pause_pipeline", "changes": {"freelance_pause": True}, "requires_confirmation": True}
        if normalized.startswith("resume freelance"):
            return {"intent": "resume_pipeline", "changes": {"freelance_pause": False}, "requires_confirmation": True}
        if normalized.startswith("only look for remote india internships"):
            return {"intent": "set_filters", "changes": {"geography": "remote India", "role": "internships"}, "requires_confirmation": True}
        return {"intent": "review_required", "changes": {}, "requires_confirmation": True, "message": "Command not recognized"}

    def confirm_command(self, preview: dict[str, Any]) -> dict[str, Any]:
        if not preview.get("requires_confirmation"):
            raise DomainError("command preview requires confirmation", 422)
        changes = preview.get("changes") or {}
        persisted = {key: value for key, value in changes.items() if key in {"global_pause", "jobs_pause", "freelance_pause"}}
        if preview.get("intent") == "review_required" or not persisted:
            raise DomainError("command needs manual review", 409)
        return self.store.update_settings(persisted)
