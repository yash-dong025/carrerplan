from __future__ import annotations

from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from .service import CareerPilotService, DomainError


class RunRequest(BaseModel):
    idempotency_key: str = Field(min_length=1, max_length=160)
    trigger: Literal["manual", "schedule"] = "manual"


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


service = CareerPilotService()
app = FastAPI(title="CareerPilot Local API", version="0.1.0")


def handle(error: DomainError) -> HTTPException:
    return HTTPException(status_code=error.status_code, detail={"error": str(error)})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "mode": service.store.settings().get("mode", "demo")}


@app.post("/v1/runs/{pipeline}")
def create_run(pipeline: str, request: RunRequest) -> dict[str, Any]:
    try:
        return service.run(pipeline, request.idempotency_key, request.trigger)
    except DomainError as error:
        raise handle(error)


@app.get("/v1/runs/{run_id}")
def get_run(run_id: str) -> dict[str, Any]:
    result = service.store.get_run(run_id)
    if not result:
        raise HTTPException(404, detail={"error": "run not found"})
    return result


@app.get("/v1/dashboard")
def get_dashboard(day: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")) -> dict[str, Any]:
    result = service.store.dashboard(day)
    return result


@app.get("/v1/leads")
def get_leads(pipeline: Literal["jobs", "freelance"] | None = None) -> list[dict[str, Any]]:
    return service.store.list_leads(pipeline)


@app.get("/v1/leads/{lead_id}")
def get_lead(lead_id: str) -> dict[str, Any]:
    result = service.store.get_lead(lead_id)
    if not result:
        raise HTTPException(404, detail={"error": "lead not found"})
    return result


@app.get("/v1/drafts")
def get_drafts(state: str | None = None) -> list[dict[str, Any]]:
    return service.store.list_drafts(state)


@app.post("/v1/drafts/{draft_id}/approve")
def approve_draft(draft_id: str) -> dict[str, Any]:
    try:
        return service.approve(draft_id)
    except DomainError as error:
        raise handle(error)


@app.post("/v1/drafts/{draft_id}/enqueue")
def enqueue_draft(draft_id: str, request: EnqueueRequest | None = None) -> dict[str, Any]:
    try:
        return service.enqueue(draft_id, request.idempotency_key if request else None)
    except DomainError as error:
        raise handle(error)


@app.get("/v1/settings")
def get_settings() -> dict[str, Any]:
    return service.store.settings()


@app.put("/v1/settings")
def put_settings(request: SettingsUpdate) -> dict[str, Any]:
    return service.store.update_settings(request.model_dump(exclude_none=True))


@app.post("/v1/control/pause")
def pause_all() -> dict[str, Any]:
    return service.store.update_settings({"global_pause": True})


@app.post("/v1/commands/preview")
def preview_command(request: CommandRequest) -> dict[str, Any]:
    return service.preview_command(request.text)


@app.post("/v1/commands/confirm")
def confirm_command(request: CommandConfirm) -> dict[str, Any]:
    try:
        return service.confirm_command(request.preview)
    except DomainError as error:
        raise handle(error)
