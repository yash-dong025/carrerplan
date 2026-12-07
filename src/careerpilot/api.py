from __future__ import annotations

import secrets
import platform
from typing import Any, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from .config import DEFAULT_DEMO_API_TOKEN, api_token
from .service import CareerPilotService, DomainError


class RunRequest(BaseModel):
    idempotency_key: str = Field(min_length=1, max_length=160)
    trigger: Literal["manual", "schedule", "session"] = "manual"


class SessionUpdate(BaseModel):
    interval_minutes: int = Field(ge=1, le=1440)


class SessionRunRequest(BaseModel):
    pipelines: list[Literal["jobs", "freelance", "inbox"]] = Field(
        default_factory=lambda: ["jobs", "freelance", "inbox"], min_length=1, max_length=3
    )
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=160)


class SettingsUpdate(BaseModel):
    mode: Literal["demo", "live"] | None = None
    global_pause: bool | None = None
    jobs_pause: bool | None = None
    freelance_pause: bool | None = None
    timezone: str | None = Field(default=None, min_length=1, max_length=64)


class CommandRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)


class CommandConfirm(BaseModel):
    preview: dict[str, Any]


class EnqueueRequest(BaseModel):
    idempotency_key: str | None = Field(default=None, max_length=160)


class ProfileUpdate(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=160)
    location: str | None = Field(default=None, min_length=1, max_length=160)
    roles: list[str] | None = Field(default=None, max_length=20)
    graduation_year: int | None = Field(default=None, ge=1900, le=2100)
    preferred_geography: list[str] | None = Field(default=None, max_length=20)
    freelance_services: list[str] | None = Field(default=None, max_length=30)
    skills: list[str] | None = Field(default=None, max_length=60)
    work_samples: list[str] | None = Field(default=None, max_length=30)


class ResumeMetadataRequest(BaseModel):
    storage_key: str = Field(min_length=1, max_length=128)


class GmailConnectionStatus(BaseModel):
    state: str
    live_send_enabled: bool = False
    reason: str = ""


service = CareerPilotService()
app = FastAPI(title="CareerPilot Local API", version="0.1.0")
bearer = HTTPBearer(auto_error=False)


def require_api_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    x_api_token: str | None = Header(default=None, alias="X-API-Token"),
    x_careerpilot_api_token: str | None = Header(default=None, alias="X-CareerPilot-Api-Token"),
) -> None:
    provided = credentials.credentials if credentials and credentials.scheme.lower() == "bearer" else (x_api_token or x_careerpilot_api_token)
    expected = api_token()
    if expected == DEFAULT_DEMO_API_TOKEN and service.store.settings().get("mode", "demo") != "demo":
        expected = ""
    if not expected or not provided or not secrets.compare_digest(provided, expected):
        raise HTTPException(
            status_code=401,
            detail={"error": "invalid api token"},
            headers={"WWW-Authenticate": "Bearer"},
        )


V1_AUTH = [Depends(require_api_token)]


def require_mac_session() -> None:
    if platform.system() != "Darwin":
        raise HTTPException(status_code=409, detail={"error": "Work Session is Mac-only"})


MAC_SESSION_AUTH = V1_AUTH + [Depends(require_mac_session)]


def handle(error: DomainError) -> HTTPException:
    return HTTPException(status_code=error.status_code, detail={"error": str(error)})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "mode": service.store.settings().get("mode", "demo")}


@app.post("/v1/runs/{pipeline}", dependencies=V1_AUTH)
def create_run(pipeline: str, request: RunRequest) -> dict[str, Any]:
    try:
        return service.run(pipeline, request.idempotency_key, request.trigger)
    except DomainError as error:
        raise handle(error)


@app.get("/v1/runs/{run_id}", dependencies=V1_AUTH)
def get_run(run_id: str) -> dict[str, Any]:
    result = service.store.get_run(run_id)
    if not result:
        raise HTTPException(404, detail={"error": "run not found"})
    return result


@app.get("/v1/dashboard", dependencies=V1_AUTH)
def get_dashboard(day: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")) -> dict[str, Any]:
    result = service.store.dashboard(day)
    return result


@app.get("/v1/session", dependencies=MAC_SESSION_AUTH)
def get_session() -> dict[str, Any]:
    return {**service.session(), "platform": "mac", "live_sends_enabled": False}


@app.put("/v1/session", dependencies=MAC_SESSION_AUTH)
def put_session(request: SessionUpdate) -> dict[str, Any]:
    return {**service.update_session(request.interval_minutes), "platform": "mac", "live_sends_enabled": False}


@app.post("/v1/session/start", dependencies=MAC_SESSION_AUTH)
def start_session() -> dict[str, Any]:
    try:
        session = service.start_session()
        immediate = service.run_session(["jobs", "freelance", "inbox"], f"session-start-{session['revision']}")
        return {**session, **immediate, "platform": "mac", "live_sends_enabled": False}
    except DomainError as error:
        raise handle(error)


@app.post("/v1/session/pause", dependencies=MAC_SESSION_AUTH)
def pause_session() -> dict[str, Any]:
    return {**service.pause_session(), "platform": "mac", "live_sends_enabled": False}


@app.post("/v1/session/run", dependencies=MAC_SESSION_AUTH)
def run_session(request: SessionRunRequest) -> dict[str, Any]:
    try:
        result = service.run_session(request.pipelines, request.idempotency_key)
        result["session"] = {**result["session"], "platform": "mac", "live_sends_enabled": False}
        return result
    except DomainError as error:
        raise handle(error)


@app.post("/v1/session/run/{pipeline}", dependencies=MAC_SESSION_AUTH)
def run_session_pipeline(pipeline: Literal["jobs", "freelance", "inbox"], request: SessionRunRequest | None = None) -> dict[str, Any]:
    try:
        result = service.run_session([pipeline], request.idempotency_key if request else None)
        result["session"] = {**result["session"], "platform": "mac", "live_sends_enabled": False}
        return result
    except DomainError as error:
        raise handle(error)


@app.get("/v1/leads", dependencies=V1_AUTH)
def get_leads(pipeline: Literal["jobs", "freelance"] | None = None) -> list[dict[str, Any]]:
    return service.store.list_leads(pipeline)


@app.get("/v1/leads/{lead_id}", dependencies=V1_AUTH)
def get_lead(lead_id: str) -> dict[str, Any]:
    result = service.store.get_lead(lead_id)
    if not result:
        raise HTTPException(404, detail={"error": "lead not found"})
    return result


@app.get("/v1/drafts", dependencies=V1_AUTH)
def get_drafts(state: str | None = None) -> list[dict[str, Any]]:
    return service.store.list_drafts(state)


@app.post("/v1/drafts/{draft_id}/approve", dependencies=V1_AUTH)
def approve_draft(draft_id: str) -> dict[str, Any]:
    try:
        return service.approve(draft_id)
    except DomainError as error:
        raise handle(error)


@app.post("/v1/drafts/{draft_id}/enqueue", dependencies=V1_AUTH)
def enqueue_draft(draft_id: str, request: EnqueueRequest | None = None) -> dict[str, Any]:
    try:
        return service.enqueue(draft_id, request.idempotency_key if request else None)
    except DomainError as error:
        raise handle(error)


@app.post("/v1/outbound/{outbound_id}/reconcile", dependencies=V1_AUTH)
def reconcile_outbound(outbound_id: str) -> dict[str, Any]:
    try:
        return service.reconcile_outbound(outbound_id)
    except DomainError as error:
        raise handle(error)


@app.get("/v1/settings", dependencies=V1_AUTH)
def get_settings() -> dict[str, Any]:
    return service.store.settings()


@app.put("/v1/settings", dependencies=V1_AUTH)
def put_settings(request: SettingsUpdate) -> dict[str, Any]:
    return service.store.update_settings(request.model_dump(exclude_none=True))


@app.post("/v1/control/pause", dependencies=V1_AUTH)
def pause_all() -> dict[str, Any]:
    return service.store.update_settings({"global_pause": True})


@app.post("/v1/commands/preview", dependencies=V1_AUTH)
def preview_command(request: CommandRequest) -> dict[str, Any]:
    return service.preview_command(request.text)


@app.post("/v1/commands/confirm", dependencies=V1_AUTH)
def confirm_command(request: CommandConfirm) -> dict[str, Any]:
    try:
        return service.confirm_command(request.preview)
    except DomainError as error:
        raise handle(error)


@app.get("/v1/profile", dependencies=V1_AUTH)
def get_profile() -> dict[str, Any]:
    return service.profile()


@app.put("/v1/profile", dependencies=V1_AUTH)
def put_profile(request: ProfileUpdate) -> dict[str, Any]:
    return service.update_profile(request.model_dump(exclude_none=True))


@app.get("/v1/profile/resumes", dependencies=V1_AUTH)
def get_resumes() -> list[dict[str, Any]]:
    return service.resumes()


@app.post("/v1/profile/resumes", dependencies=V1_AUTH)
def add_resume(request: ResumeMetadataRequest) -> dict[str, Any]:
    try:
        return service.add_resume(request.storage_key)
    except DomainError as error:
        raise handle(error)


@app.post("/v1/profile/resumes/{resume_id}/activate", dependencies=V1_AUTH)
def activate_resume(resume_id: str) -> dict[str, Any]:
    try:
        return service.activate_resume(resume_id)
    except DomainError as error:
        raise handle(error)


@app.get("/v1/capabilities", dependencies=V1_AUTH)
def get_capabilities() -> dict[str, Any]:
    return service.capabilities()


@app.get("/v1/connectors/gmail", dependencies=V1_AUTH, response_model=GmailConnectionStatus)
def gmail_connection_status() -> dict[str, Any]:
    # Status reads local metadata only. Page rendering never contacts Gmail.
    from .gmail import GmailAdapter

    status = GmailAdapter().status()
    return {"state": status["state"], "reason": status.get("reason", ""), "live_send_enabled": False}
