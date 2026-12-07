from pathlib import Path

from fastapi.testclient import TestClient

from careerpilot.api import app, service
from careerpilot.storage import Store


def client_for(tmp_path: Path) -> TestClient:
    service.store = Store(tmp_path / "test.db")
    service.store.seed_fixtures()
    return TestClient(app)


def test_offline_vertical_slice_and_idempotency(tmp_path: Path):
    client = client_for(tmp_path)
    response = client.post("/v1/runs/jobs", json={"idempotency_key": "jobs-day-1"})
    assert response.status_code == 200
    assert response.json()["state"] == "completed"
    replay = client.post("/v1/runs/jobs", json={"idempotency_key": "jobs-day-1"})
    assert replay.json()["idempotent_replay"] is True

    drafts = client.get("/v1/drafts").json()
    assert len(drafts) == 1
    draft_id = drafts[0]["id"]
    assert client.post(f"/v1/drafts/{draft_id}/approve").status_code == 200
    send = client.post(f"/v1/drafts/{draft_id}/enqueue", json={"idempotency_key": "send-1"})
    assert send.status_code == 200
    assert send.json()["state"] == "accepted"
    duplicate = client.post(f"/v1/drafts/{draft_id}/enqueue", json={"idempotency_key": "send-1"})
    assert duplicate.json()["idempotent_replay"] is True
    assert client.get("/v1/dashboard").json()["accepted_demo"] == 1


def test_pause_blocks_after_approval(tmp_path: Path):
    client = client_for(tmp_path)
    client.post("/v1/runs/freelance", json={"idempotency_key": "freelance-day-1"})
    draft = client.get("/v1/drafts").json()[0]
    assert client.post(f"/v1/drafts/{draft['id']}/approve").status_code == 200
    assert client.post("/v1/control/pause").status_code == 200
    blocked = client.post(f"/v1/drafts/{draft['id']}/enqueue")
    assert blocked.status_code == 409
    assert blocked.json()["detail"]["error"] == "sending is paused"


def test_command_requires_confirmation_and_only_changes_typed_setting(tmp_path: Path):
    client = client_for(tmp_path)
    preview = client.post("/v1/commands/preview", json={"text": "pause freelance emails today"})
    assert preview.json()["intent"] == "pause_pipeline"
    settings = client.post("/v1/commands/confirm", json={"preview": preview.json()})
    assert settings.json()["freelance_pause"] == 1
    unknown = client.post("/v1/commands/preview", json={"text": "run arbitrary shell"}).json()
    assert unknown["intent"] == "review_required"
