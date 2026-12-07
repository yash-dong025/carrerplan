from pathlib import Path

from fastapi.testclient import TestClient

from careerpilot.api import app, service
from careerpilot.storage import Store


def client_for(tmp_path: Path) -> TestClient:
    service.store = Store(tmp_path / "test.db")
    service.store.seed_fixtures()
    client = TestClient(app)
    client.headers.update({"Authorization": "Bearer careerpilot-demo-token"})
    return client


def test_v1_requires_api_token(tmp_path: Path):
    client = client_for(tmp_path)
    client.headers.clear()
    response = client.get("/v1/profile")
    assert response.status_code == 401
    assert response.json()["detail"]["error"] == "invalid api token"


def test_demo_token_fails_closed_in_live_mode(tmp_path: Path, monkeypatch):
    client = client_for(tmp_path)
    assert client.put("/v1/settings", json={"mode": "live"}).status_code == 200
    assert client.get("/v1/profile").status_code == 401
    monkeypatch.setenv("CAREERPILOT_API_TOKEN", "live-test-token")
    client.headers.update({"Authorization": "Bearer live-test-token"})
    assert client.get("/v1/profile").status_code == 200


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


def test_profile_resume_metadata_and_capabilities(tmp_path: Path):
    client = client_for(tmp_path)
    profile = client.put(
        "/v1/profile",
        json={
            "display_name": "Demo Owner",
            "location": "Rajkot",
            "roles": ["Python Developer"],
            "graduation_year": 2027,
            "preferred_geography": ["Rajkot", "Remote India"],
            "freelance_services": ["Backend automation"],
            "skills": ["Python", "FastAPI"],
            "work_samples": ["https://example.test/project"],
        },
    )
    assert profile.status_code == 200
    assert profile.json()["location"] == "Rajkot"
    assert profile.json()["revision"] == 2

    resume_dir = tmp_path / "resumes"
    resume_dir.mkdir()
    resume_path = resume_dir / "opaque-resume.pdf"
    resume_path.write_bytes(b"%PDF-1.7\nfixture resume")
    created = client.post("/v1/profile/resumes", json={"storage_key": resume_path.name})
    assert created.status_code == 200
    metadata = created.json()
    assert metadata["mime"] == "application/pdf"
    assert metadata["bytes"] == resume_path.stat().st_size
    assert metadata["active"] == 0
    assert metadata["private_path"].startswith("resumes/")
    assert metadata["private_path"].endswith(".pdf")

    replay = client.post("/v1/profile/resumes", json={"storage_key": resume_path.name})
    assert replay.json()["id"] == metadata["id"]
    assert replay.json()["idempotent_replay"] is True
    assert len(list(resume_dir.glob("*.pdf"))) == 2
    activated = client.post(f"/v1/profile/resumes/{metadata['id']}/activate")
    assert activated.json()["active"] == 1
    assert client.get("/v1/profile/resumes").json()[0]["active"] == 1

    capabilities = client.get("/v1/capabilities").json()
    assert capabilities["inbox"]["status"] == "demo"
    assert capabilities["inbox"]["write"] is False
    assert capabilities["portfolio"]["status"] == "read_only"
    assert capabilities["portfolio"]["write"] is False


def test_resume_metadata_rejects_external_or_non_pdf_file(tmp_path: Path):
    client = client_for(tmp_path)
    outside = tmp_path / "outside.pdf"
    outside.write_bytes(b"%PDF-1.7\nnot private storage")
    external = client.post("/v1/profile/resumes", json={"storage_key": "../outside.pdf"})
    assert external.status_code == 422
    assert external.json()["detail"]["error"] == "resume storage key must be a private filename"

    resume_path = tmp_path / "resumes" / "not-a-pdf.txt"
    resume_path.parent.mkdir(exist_ok=True)
    resume_path.write_text("not pdf")
    invalid = client.post("/v1/profile/resumes", json={"storage_key": resume_path.name})
    assert invalid.status_code == 422
    assert invalid.json()["detail"]["error"] == "resume must be a PDF"
