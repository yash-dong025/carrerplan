from __future__ import annotations

import hashlib
import shutil
import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any

from .domain import DraftContract, draft_for_lead, utc_now
from .storage import Store
from .workspace import day_bounds, preferences, safe_url, valid_recipient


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
        run_id = str(uuid.uuid4())
        started = utc_now()
        with self.store.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute("SELECT * FROM runs WHERE run_key=?", (run_key,)).fetchone()
            if existing:
                return dict(existing) | {"idempotent_replay": True,"is_demo":True}
            settings = dict(connection.execute("SELECT * FROM settings WHERE id=1").fetchone())
            session = dict(connection.execute("SELECT * FROM work_session WHERE id=1").fetchone())
            if settings.get("global_pause") or settings.get(f"{pipeline}_pause"):
                raise DomainError("work is paused", 409)
            if session["state"] == "paused":
                raise DomainError("work session is paused", 409)
            if trigger == "session" and session["state"] != "running":
                raise DomainError("work session is not running", 409)
            connection.execute("INSERT INTO runs (id,pipeline,run_key,trigger,state,started_at) VALUES (?,?,?,?,'running',?)", (run_id,pipeline,run_key,trigger,started))
            connection.execute("SAVEPOINT pipeline_work")
            try:
                if pipeline == "inbox":
                    fetched = connection.execute("SELECT COUNT(*) FROM inbound_events").fetchone()[0]
                    eligible = connection.execute("SELECT COUNT(*) FROM inbound_events WHERE classification IN ('human_reply','interested','invitation')").fetchone()[0]
                    deduped = fetched
                else:
                    fetched = connection.execute("SELECT COUNT(*) FROM leads WHERE pipeline=?", (pipeline,)).fetchone()[0]
                    eligible = connection.execute("SELECT COUNT(*) FROM leads WHERE pipeline=? AND status IN ('qualified','needs_review')", (pipeline,)).fetchone()[0]
                    deduped = 0
                    leads = connection.execute("SELECT * FROM leads WHERE pipeline=? AND source_kind='demo' AND status='qualified' AND contact_email IS NOT NULL", (pipeline,)).fetchall()
                    for lead_row in leads:
                        lead = dict(lead_row)
                        if connection.execute("SELECT 1 FROM drafts WHERE lead_id=?", (lead["id"],)).fetchone():
                            deduped += 1
                            continue
                        contract = draft_for_lead(lead)
                        draft_id = str(uuid.uuid4())
                        connection.execute("INSERT INTO drafts (id,lead_id,recipient,subject,body,state) VALUES (?,?,?,?,?,'draft')", (draft_id,lead["id"],contract.recipient,contract.subject,contract.body))
                        self.store.add_audit(connection,"draft",draft_id,None,"draft","fixture lead qualified")
                connection.execute("RELEASE pipeline_work")
                connection.execute("UPDATE runs SET state='completed', fetched_count=?, eligible_count=?, deduped_count=?, finished_at=? WHERE id=?", (fetched,eligible,deduped,utc_now(),run_id))
                self.store.add_audit(connection,"run",run_id,"running","completed",f"{pipeline} offline run")
            except Exception:
                connection.execute("ROLLBACK TO pipeline_work")
                connection.execute("RELEASE pipeline_work")
                connection.execute("UPDATE runs SET state='failed',failure_category='local_processing_failed',finished_at=? WHERE id=?", (utc_now(),run_id))
                self.store.add_audit(connection,"run",run_id,"running","failed","local processing failed; changes rolled back")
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

    def approve(self, draft_id: str, expected_revision: int | None = None) -> dict[str, Any]:
        with self.store.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute("SELECT * FROM drafts WHERE id=?", (draft_id,)).fetchone()
            if not row:
                raise DomainError("draft not found", 404)
            draft = dict(row)
            if expected_revision is not None and draft['revision'] != expected_revision:
                raise DomainError('draft changed since preview; refresh and review the latest revision', 409)
            if draft["state"] != "draft":
                raise DomainError(f"draft state {draft['state']} cannot be approved", 409)
            contract = DraftContract(draft["lead_id"], draft["recipient"], draft["subject"], draft["body"])
            connection.execute("UPDATE drafts SET state='approved',approval_hash=?,approved_at=? WHERE id=?", (contract.approval_hash(),utc_now(),draft_id))
            self.store.add_audit(connection,"draft",draft_id,"draft","approved","owner approved exact draft")
        return self.store.get_draft(draft_id) or {}

    def enqueue(self, draft_id: str, idempotency_key: str | None = None) -> dict[str, Any]:
        draft = self.store.get_draft(draft_id)
        if not draft:
            raise DomainError("draft not found", 404)
        key = idempotency_key or f"demo:{draft_id}:{draft['revision']}"
        # Quarantine uncertain attempts before entering the atomic send decision.
        with self.store.connect() as connection:
            prior = connection.execute("SELECT * FROM outbound WHERE idempotency_key=? OR draft_id=?", (key,draft_id)).fetchone()
        if prior and prior["draft_id"] != draft_id:
            raise DomainError("idempotency key belongs to another draft", 409)
        if prior and prior["state"] in {"queued", "sending", "unknown"}:
            self.store.reconcile_interrupted_outbound(prior["id"])
            raise DomainError("outbound attempt requires reconciliation before retry", 409)
        with self.store.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            prior = connection.execute("SELECT * FROM outbound WHERE idempotency_key=? OR draft_id=?", (key,draft_id)).fetchone()
            if prior:
                if prior["draft_id"] != draft_id:
                    raise DomainError("idempotency key belongs to another draft", 409)
                if prior["state"] in {"queued", "sending", "unknown"}:
                    raise DomainError("outbound attempt requires reconciliation before retry", 409)
                return dict(prior) | {"idempotent_replay": True}
            draft = dict(connection.execute("SELECT d.*,l.pipeline,l.source_kind FROM drafts d JOIN leads l ON l.id=d.lead_id WHERE d.id=?", (draft_id,)).fetchone())
            settings = dict(connection.execute("SELECT * FROM settings WHERE id=1").fetchone())
            session = connection.execute("SELECT state FROM work_session WHERE id=1").fetchone()[0]
            if settings.get("global_pause") or settings.get(f"{draft['pipeline']}_pause") or session == "paused":
                raise DomainError("sending is paused", 409)
            if draft["state"] != "approved" or not draft.get("approval_hash"):
                raise DomainError("draft requires owner approval", 409)
            contract = DraftContract(draft["lead_id"],draft["recipient"],draft["subject"],draft["body"])
            if contract.approval_hash() != draft["approval_hash"]:
                raise DomainError("approval is stale; draft changed", 409)
            if draft["recipient"] == "manual-review-required":
                raise DomainError("verified recipient required", 422)
            if draft["source_kind"] != "demo":
                raise DomainError("manual leads support drafts only; sending is disabled", 409)
            is_demo = settings.get("mode","demo") == "demo"
            if is_demo:
                pref = connection.execute("SELECT * FROM preferences WHERE id=1").fetchone()
                start,end = day_bounds(settings["timezone"])
                used = connection.execute("SELECT COUNT(*) FROM outbound o JOIN drafts d ON d.id=o.draft_id JOIN leads l ON l.id=d.lead_id WHERE l.pipeline=? AND o.state='accepted' AND o.accepted_at>=? AND o.accepted_at<?", (draft["pipeline"],start,end)).fetchone()[0]
                if used >= pref[f"{draft['pipeline']}_daily_cap"]:
                    raise DomainError("daily pipeline cap reached", 409)
            outbound_id = str(uuid.uuid4())
            provider_id = f"demo-{hashlib.sha256(outbound_id.encode()).hexdigest()[:16]}" if is_demo else None
            state = "accepted" if is_demo else "blocked"
            reason = "offline fixture receipt" if is_demo else "live send adapter not configured"
            connection.execute("INSERT INTO outbound (id,draft_id,idempotency_key,state,provider_message_id,attempted_at,accepted_at,reason) VALUES (?,?,?,?,?,?,?,?)", (outbound_id,draft_id,key,state,provider_id,utc_now(),utc_now() if is_demo else None,reason))
            next_state = "sent" if is_demo else "blocked"
            connection.execute("UPDATE drafts SET state=? WHERE id=?", (next_state,draft_id))
            self.store.add_audit(connection,"draft",draft_id,"approved",next_state,reason)
            return dict(connection.execute("SELECT * FROM outbound WHERE id=?", (outbound_id,)).fetchone())

    def create_lead(self, values: dict[str, Any]) -> dict[str, Any]:
        try:
            url = safe_url(values["source_url"])
            contact = valid_recipient(values["contact_email"]) if values.get("contact_email") else None
        except ValueError as error:
            raise DomainError(str(error),422) from error
        if values.get("contact_verified") and not contact:
            raise DomainError("verified contact requires an email address",422)
        identity = "manual:" + hashlib.sha256(f"{values['pipeline']}|{url}".encode()).hexdigest()
        lead_id = str(uuid.uuid4())
        with self.store.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            prior = connection.execute("SELECT * FROM leads WHERE identity=? OR (pipeline=? AND source_url=?)", (identity,values["pipeline"],url)).fetchone()
            if prior:
                return dict(prior) | {"idempotent_replay":True}
            connection.execute("INSERT INTO leads (id,pipeline,identity,employer,title,source_url,observed_at,geography,status,score,evidence,contact_email,source_kind,contact_verified) VALUES (?,?,?,?,?,?,?,?,'needs_review',0,?,?,'manual',?)", (lead_id,values["pipeline"],identity,values["employer"],values["title"],url,utc_now(),values.get("geography",""),values.get("evidence","Owner-added source; verify before contact."),contact,bool(values.get("contact_verified"))))
            self.store.add_audit(connection,"lead",lead_id,None,"needs_review","manual source added; no network request")
        return self.store.get_lead(lead_id) or {}

    def create_draft(self, lead_id: str) -> dict[str, Any]:
        with self.store.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone()
            if not row:
                raise DomainError("lead not found",404)
            lead = dict(row)
            if lead["status"] in {"excluded","expired"}:
                raise DomainError("excluded or expired lead cannot be drafted",409)
            if not lead.get("contact_verified") or not lead.get("contact_email"):
                raise DomainError("verified contact required before drafting",422)
            prior = connection.execute("SELECT * FROM drafts WHERE lead_id=? ORDER BY rowid DESC LIMIT 1", (lead_id,)).fetchone()
            if prior:
                return dict(prior) | {"idempotent_replay":True}
            draft_id = str(uuid.uuid4())
            if lead["source_kind"] == "manual":
                subject = f"Question about {lead['title']}"
                body = f"Hello {lead['employer']} team,\n\nI saw your listing for {lead['title']}. Could you share the requirements and next steps?\n\nRegards"
            else:
                contract = draft_for_lead(lead)
                subject,body = contract.subject,contract.body
            connection.execute("INSERT INTO drafts (id,lead_id,recipient,subject,body) VALUES (?,?,?,?,?)", (draft_id,lead_id,lead["contact_email"],subject,body))
            self.store.add_audit(connection,"draft",draft_id,None,"draft","local template created; owner review required")
        return self.store.get_draft(draft_id) or {}

    def edit_draft(self, draft_id: str, values: dict[str, Any], *, reject: bool = False) -> dict[str, Any]:
        if set(values) - {"recipient","subject","body"}:
            raise DomainError("unsupported draft field",422)
        if "recipient" in values:
            try:
                values["recipient"] = valid_recipient(values["recipient"])
            except ValueError as error:
                raise DomainError(str(error),422) from error
        if any(c in values.get("subject","") for c in "\r\n"):
            raise DomainError("subject must be a single line",422)
        if not reject and not values:
            raise DomainError("at least one draft field is required",422)
        with self.store.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute("SELECT * FROM drafts WHERE id=?", (draft_id,)).fetchone()
            if not row:
                raise DomainError("draft not found",404)
            if row["state"] in {"sent","blocked","rejected"} or connection.execute("SELECT 1 FROM outbound WHERE draft_id=?", (draft_id,)).fetchone():
                raise DomainError("draft cannot be changed after outbound attempt or rejection",409)
            state = "rejected" if reject else "draft"
            assignments = ", ".join(f"{key}=?" for key in values)
            prefix = assignments + ", " if assignments else ""
            connection.execute(f"UPDATE drafts SET {prefix}state=?,approval_hash=NULL,approved_at=NULL,revision=revision+1 WHERE id=?", (*values.values(),state,draft_id))
            self.store.add_audit(connection,"draft",draft_id,row["state"],state,"owner rejected draft" if reject else "draft edited; approval invalidated")
        return self.store.get_draft(draft_id) or {}

    def update_preferences(self, values: dict[str, Any]) -> dict[str, Any]:
        if values.get("live_enabled"):
            raise DomainError("live sending is disabled",422)
        allowed = {"jobs_daily_cap","freelance_daily_cap","auto_jobs_requested","auto_freelance_requested","live_enabled"}
        if set(values) - allowed:
            raise DomainError("unsupported preference",422)
        for key in ("jobs_daily_cap","freelance_daily_cap"):
            if key in values and (type(values[key]) is not int or not 0 <= values[key] <= 15):
                raise DomainError("daily caps must be between 0 and 15",422)
        for key in ("auto_jobs_requested","auto_freelance_requested"):
            if key in values and type(values[key]) is not bool:
                raise DomainError("automatic preferences must be boolean",422)
        values = {key:value for key,value in values.items() if key != "live_enabled"}
        if values:
            with self.store.connect() as connection:
                connection.execute("UPDATE preferences SET " + ", ".join(f"{key}=?" for key in values) + " WHERE id=1", tuple(values.values()))
        return preferences(self.store)

    def add_curated(self, table: str, values: dict[str, Any]) -> dict[str, Any]:
        allowed = {"url","text","author"} if table == "posts" else {"url","name","description","approved_facts","languages"}
        if table not in {"posts","portfolio"} or set(values) != allowed:
            raise DomainError("invalid curated record fields",422)
        try:
            values["url"] = safe_url(values["url"],host="linkedin.com" if table == "posts" else None)
        except ValueError as error:
            raise DomainError(str(error),422) from error
        record = {"id":str(uuid.uuid4()),**values,"source_kind":"manual","is_demo":False,"created_at":utc_now()}
        if table == "portfolio":
            record["approved_facts"] = json.dumps(record["approved_facts"])
            record["languages"] = json.dumps(record["languages"])
        with self.store.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            prior = connection.execute(f"SELECT * FROM {table} WHERE url=?", (values["url"],)).fetchone()
            if prior:
                result = dict(prior) | {"idempotent_replay":True}
            else:
                connection.execute(f"INSERT INTO {table} (" + ",".join(record) + ") VALUES (" + ",".join("?" for _ in record) + ")", tuple(record.values()))
                result = record
                self.store.add_audit(connection,table,record["id"],None,"curated","owner-curated metadata; no network request")
        if table == "portfolio":
            result["approved_facts"] = json.loads(result["approved_facts"])
            result["languages"] = json.loads(result["languages"])
        result["is_demo"] = bool(result["is_demo"])
        return result

    def upload_resume(self, content: bytes) -> dict[str, Any]:
        if len(content) > 10 * 1024 * 1024:
            raise DomainError("resume exceeds 10 MiB limit",413)
        if not content.startswith(b"%PDF-"):
            raise DomainError("resume must be a PDF",422)
        digest = hashlib.sha256(content).hexdigest()
        prior = self.store.get_resume_by_sha256(digest)
        if prior:
            return {k:v for k,v in prior.items() if k != "private_path"} | {"idempotent_replay":True}
        root = self.store.path.parent / "resumes"
        if root.is_symlink():
            raise DomainError("resume storage is unavailable",503)
        target = root / f"{uuid.uuid4()}.pdf"
        try:
            root.mkdir(mode=0o700,parents=True,exist_ok=True)
            root.chmod(0o700)
            with target.open("xb") as stream:
                target.chmod(0o600)
                stream.write(content)
            result = self.store.add_resume({"id":str(uuid.uuid4()),"private_path":str(target.relative_to(self.store.path.parent)),"sha256":digest,"mime":"application/pdf","bytes":len(content),"uploaded_at":utc_now()})
        except (OSError,sqlite3.Error) as error:
            target.unlink(missing_ok=True)
            raise DomainError("resume could not be stored",503) from error
        if result.get("idempotent_replay"):
            target.unlink(missing_ok=True)
        return {k:v for k,v in result.items() if k != "private_path"}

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
        if not isinstance(changes, dict) or any(not isinstance(value, bool) for key,value in changes.items() if key in {"global_pause","jobs_pause","freelance_pause"}):
            raise DomainError("command changes must contain boolean pause settings",422)
        persisted = {key: value for key, value in changes.items() if key in {"global_pause", "jobs_pause", "freelance_pause"}}
        if preview.get("intent") == "review_required" or not persisted:
            raise DomainError("command needs manual review", 409)
        return self.store.update_settings(persisted)
