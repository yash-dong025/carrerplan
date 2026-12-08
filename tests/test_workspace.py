from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from careerpilot.api import app, service
from careerpilot.service import CareerPilotService, DomainError
from careerpilot.storage import Store
from careerpilot.workspace import day_bounds


@pytest.fixture
def client(tmp_path: Path):
    service.store = Store(tmp_path / "workspace.db")
    service.store.seed_fixtures()
    result = TestClient(app)
    result.headers["Authorization"] = "Bearer careerpilot-demo-token"
    return result


def manual(client, **changes):
    values = {"pipeline":"jobs", "title":"Python developer", "employer":"Example", "source_url":"https://example.com/jobs/1", "contact_email":"owner@example.com", "contact_verified":True}
    return client.post("/v1/leads",json=values | changes)


def test_bundle_contract_never_reads_gmail_values(client, monkeypatch):
    from careerpilot.gmail import GmailAdapter
    monkeypatch.setattr(GmailAdapter,"status",lambda *_: pytest.fail("bundle inspected credentials"))
    result = client.get("/v1/workspace")
    assert result.status_code == 200
    data = result.json()
    assert set(data) == {"dashboard","leads","drafts","inbox","runs","posts","portfolio","profile","settings","connectors","session"}
    assert data["settings"]["preferences"] == {"jobs_daily_cap":15,"freelance_daily_cap":15,"auto_jobs_requested":True,"auto_freelance_requested":True,"live_enabled":False}
    assert data["dashboard"]["quotas"]["jobs"]["remaining"] == 15
    assert all(row["is_demo"] for row in data["posts"] + data["portfolio"] + data["leads"])
    assert all(isinstance(row["approved_facts"],list) for row in data["portfolio"])
    assert data["connectors"]["gmail"]["state"] == "unverified"
    assert "private_path" not in str(data["profile"])


@pytest.mark.parametrize("path",["/v1/workspace","/v1/preferences","/v1/posts","/v1/portfolio","/v1/inbox","/v1/runs"])
def test_new_reads_require_auth(client,path):
    client.headers.clear()
    assert client.get(path).status_code == 401


@pytest.mark.parametrize("path,body",[("/v1/leads",{}),("/v1/posts",{}),("/v1/portfolio",{}),("/v1/resumes",{}),("/v1/leads/unknown/draft",{}),("/v1/drafts/unknown/reject",{})])
def test_new_mutations_require_auth(client,path,body):
    client.headers.clear()
    assert client.post(path,json=body).status_code == 401


def test_manual_lead_dedup_draft_edit_reject_and_send_block(client):
    created = manual(client)
    assert created.status_code == 200
    lead = created.json()
    assert lead["source_kind"] == "manual"
    assert manual(client,source_url="https://example.com/jobs/1/?utm_source=mail").json()["id"] == lead["id"]
    draft = client.post(f"/v1/leads/{lead['id']}/draft").json()
    assert "approved profile" not in draft["body"]
    assert client.post(f"/v1/leads/{lead['id']}/draft").json()["id"] == draft["id"]
    assert client.post(f"/v1/drafts/{draft['id']}/approve").status_code == 200
    assert client.post(f"/v1/drafts/{draft['id']}/enqueue").status_code == 409
    edited = client.patch(f"/v1/drafts/{draft['id']}",json={"subject":"Updated subject","body":"Owner approved facts only"}).json()
    assert edited["state"] == "draft"
    assert edited["approval_hash"] is None and edited["approved_at"] is None
    assert edited["revision"] == 2
    rejected = client.post(f"/v1/drafts/{draft['id']}/reject").json()
    assert rejected["state"] == "rejected"
    assert client.post(f"/v1/drafts/{draft['id']}/approve").status_code == 409


def test_manual_unverified_contact_cannot_draft(client):
    lead = manual(client,contact_verified=False).json()
    assert client.post(f"/v1/leads/{lead['id']}/draft").status_code == 422
    assert manual(client,contact_email=None,contact_verified=True).status_code == 422
    assert manual(client,contact_email="a@example.com\r\nBcc:x@example.com").status_code == 422


@pytest.mark.parametrize("url",["javascript:alert(1)","file:///etc/passwd","http://localhost/a","http://127.0.0.1/a","http://[::1]/a","http://169.254.169.254/a","http://192.168.1.2/a","https://user:password@example.com/a","https://example.com\\@localhost/a","https://example.com/\nheader","https://example.com:bad/a"])
def test_unsafe_manual_urls_rejected(client,url):
    assert manual(client,source_url=url).status_code == 422


def test_curated_records_persist_with_explicit_provenance(client):
    post = {"url":"https://www.linkedin.com/posts/example?utm_source=email","text":"Owner-curated brief","author":"Owner"}
    record = client.post("/v1/posts",json=post).json()
    assert record["source_kind"] == "manual" and record["is_demo"] is False
    assert client.post("/v1/posts",json=post).json()["id"] == record["id"]
    assert client.post("/v1/posts",json=post | {"url":"https://linkedin.com.evil.example/post"}).status_code == 422
    repo = {"url":"https://github.com/example/project","name":"Project","description":"Curated","approved_facts":["Uses Python"],"languages":["Python"]}
    project = client.post("/v1/portfolio",json=repo).json()
    assert project["approved_facts"] == ["Uses Python"]
    restored = Store(service.store.path,reset_session=False)
    service.store = restored
    assert any(row["id"] == project["id"] for row in client.get("/v1/portfolio").json())
    assert any(row["id"] == record["id"] for row in client.get("/v1/posts").json())


def test_no_demo_workspace_seed_in_live_mode(client,monkeypatch):
    service.store.update_settings({"mode":"live"})
    monkeypatch.setenv("CAREERPILOT_API_TOKEN","test-live-token")
    client.headers["Authorization"]="Bearer test-live-token"
    data = client.get("/v1/workspace").json()
    assert data["posts"] == data["portfolio"] == []
    assert all(row["is_demo"] for row in data["leads"])
    assert data["session"]["live_sends_enabled"] is False


def test_pdf_upload_opaque_dedup_limit_and_activation(client,tmp_path):
    content = b"%PDF-1.7\nsynthetic resume\n%%EOF"
    response = client.post("/v1/resumes",content=content,headers={"Content-Type":"application/pdf","X-Filename":"../../outside.pdf"})
    assert response.status_code == 200
    record = response.json()
    assert "private_path" not in record
    assert record["bytes"] == len(content) and len(record["sha256"]) == 64
    files = list((tmp_path / "resumes").glob("*.pdf"))
    assert len(files) == 1 and files[0].read_bytes() == content
    assert files[0].stat().st_mode & 0o077 == 0
    assert client.post("/v1/resumes",content=content,headers={"Content-Type":"application/pdf"}).json()["idempotent_replay"] is True
    assert len(list((tmp_path / "resumes").glob("*.pdf"))) == 1
    assert client.post(f"/v1/profile/resumes/{record['id']}/activate").json()["active"] is True
    assert client.post("/v1/resumes",content=b"not PDF",headers={"Content-Type":"application/pdf"}).status_code == 422
    assert client.post("/v1/resumes",content=content,headers={"Content-Type":"text/plain"}).status_code == 415
    assert client.post("/v1/resumes",content=b"%PDF-"+b"x"*(10*1024*1024),headers={"Content-Type":"application/pdf"}).status_code == 413
    assert client.post("/v1/resumes",content=content,headers={"Content-Type":"application/pdf","Content-Length":"invalid"}).status_code == 422


@pytest.mark.parametrize("values",[{"live_enabled":True},{"jobs_daily_cap":16},{"freelance_daily_cap":-1},{"jobs_daily_cap":"2"},{"unknown":True}])
def test_invalid_preferences_never_activate_live(client,values):
    assert client.put("/v1/preferences",json=values).status_code == 422
    assert client.get("/v1/preferences").json()["live_enabled"] is False


def test_caps_preferences_and_receipts_are_atomic(client):
    assert client.put("/v1/preferences",json={"jobs_daily_cap":0,"auto_jobs_requested":False}).status_code == 200
    client.post("/v1/runs/jobs",json={"idempotency_key":"quota-jobs"})
    draft = client.get("/v1/drafts").json()[0]
    client.post(f"/v1/drafts/{draft['id']}/approve")
    assert client.post(f"/v1/drafts/{draft['id']}/enqueue").status_code == 409
    assert service.store.get_draft(draft["id"])["state"] == "approved"
    client.put("/v1/preferences",json={"jobs_daily_cap":1})
    assert client.post(f"/v1/drafts/{draft['id']}/enqueue").status_code == 200
    assert client.get("/v1/workspace").json()["dashboard"]["quotas"]["jobs"] == {"daily_cap":1,"used":1,"remaining":0}


@pytest.mark.parametrize("route",["/v1/dashboard","/v1/workspace"])
def test_invalid_days_and_timezones_never_500(client,route):
    for day in ("2026-02-30","2026-13-01","0000-01-01","9999-12-31","tomorrow"):
        assert client.get(route,params={"day":day}).status_code == 422
    assert client.put("/v1/settings",json={"timezone":"../bad"}).status_code == 422
    assert client.put("/v1/settings",json={"timezone":"Europe/London"}).status_code == 200
    start,end = day_bounds("America/New_York","2026-03-08")
    from datetime import datetime
    assert (datetime.fromisoformat(end)-datetime.fromisoformat(start)).total_seconds() == 23*3600


def test_malformed_command_changes_never_500(client):
    for changes in ([],["bad"],"string",{"global_pause":{}},{"global_pause":"false"}):
        response = client.post("/v1/commands/confirm",json={"preview":{"requires_confirmation":True,"intent":"pause_all","changes":changes}})
        assert response.status_code in {409,422}


def test_failed_run_records_failure_and_rolls_back_drafts(client,monkeypatch):
    def broken(_):
        raise RuntimeError("sensitive provider data")
    monkeypatch.setattr("careerpilot.service.draft_for_lead",broken)
    result = client.post("/v1/runs/jobs",json={"idempotency_key":"failed-run"})
    assert result.status_code == 200
    assert result.json()["state"] == "failed"
    assert result.json()["failure_category"] == "local_processing_failed"
    assert "sensitive" not in result.text
    assert service.store.list_drafts() == []
    assert client.post("/v1/runs/jobs",json={"idempotency_key":"failed-run"}).json()["idempotent_replay"] is True


def test_concurrent_run_and_send_are_deduplicated(client):
    with ThreadPoolExecutor(max_workers=4) as pool:
        runs = list(pool.map(lambda _: service.run("jobs","same-run"),range(4)))
    assert len({row["id"] for row in runs}) == 1
    draft = service.store.list_drafts()[0]
    service.approve(draft["id"])
    with ThreadPoolExecutor(max_workers=4) as pool:
        receipts = list(pool.map(lambda _: service.enqueue(draft["id"],"same-send"),range(4)))
    assert len({row["id"] for row in receipts}) == 1
    with service.store.connect() as connection:
        assert connection.execute("SELECT COUNT(*) FROM outbound").fetchone()[0] == 1


def test_repeated_session_start_is_idempotent(client):
    first = client.post("/v1/session/start").json()
    second = client.post("/v1/session/start").json()
    assert second["idempotent_replay"] is True
    assert second["revision"] == first["revision"]
    assert len(client.get("/v1/runs").json()) == 3


def test_idempotency_key_cannot_replay_another_draft_receipt(client):
    service.run("jobs","jobs")
    service.run("freelance","freelance")
    drafts = service.store.list_drafts()
    for draft in drafts:
        service.approve(draft["id"])
    service.enqueue(drafts[0]["id"],"shared-key")
    with pytest.raises(DomainError,match="belongs to another draft"):
        service.enqueue(drafts[1]["id"],"shared-key")


def test_edit_reject_missing_and_malformed_fields(client):
    assert client.patch("/v1/drafts/unknown",json={"subject":"x"}).status_code == 404
    assert client.post("/v1/drafts/unknown/reject").status_code == 404
    service.run("jobs","draft-validation")
    draft = service.store.list_drafts()[0]
    for values in ({},{"subject":"\n"},{"subject":"ok\r\nbcc:x"},{"recipient":"two@example.com,other@example.com"},{"body":" "},{"state":"approved"}):
        assert client.patch(f"/v1/drafts/{draft['id']}",json=values).status_code == 422


@pytest.mark.parametrize("operation",["run","enqueue"])
def test_pause_is_rechecked_inside_write_transaction(client,monkeypatch,operation):
    service.run("jobs","pause-setup")
    draft = service.store.list_drafts()[0]
    service.approve(draft["id"])
    original_connect = service.store.connect
    triggered = []

    def connect_with_pause():
        connection = original_connect()
        def before_write(statement):
            if statement == "BEGIN IMMEDIATE" and not triggered:
                triggered.append(True)
                with original_connect() as other:
                    other.execute("UPDATE settings SET global_pause=1 WHERE id=1")
        connection.set_trace_callback(before_write)
        return connection

    monkeypatch.setattr(service.store,"connect",connect_with_pause)
    with pytest.raises(DomainError,match="paused"):
        if operation == "run":
            service.run("jobs","pause-raced")
        else:
            service.enqueue(draft["id"],"pause-raced")
    assert triggered
    with original_connect() as connection:
        assert connection.execute("SELECT COUNT(*) FROM outbound").fetchone()[0] == 0
        assert connection.execute("SELECT COUNT(*) FROM runs WHERE run_key='pause-raced'").fetchone()[0] == 0


def test_concurrent_sends_cannot_exceed_daily_cap(client):
    service.run("jobs","quota-concurrency")
    first = service.store.list_drafts()[0]
    service.approve(first["id"])
    # A second synthetic approved draft exercises cap enforcement across records.
    with service.store.connect() as connection:
        connection.execute("INSERT INTO drafts (id,lead_id,recipient,subject,body) SELECT 'second-fixture-draft',lead_id,recipient,subject,body FROM drafts WHERE id=?", (first["id"],))
    service.approve("second-fixture-draft")
    service.update_preferences({"jobs_daily_cap":1})
    def enqueue_one(draft_id):
        try:
            return service.enqueue(draft_id,draft_id)["state"]
        except DomainError as error:
            return str(error)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(enqueue_one,[first["id"],"second-fixture-draft"]))
    assert sorted(results) == ["accepted","daily pipeline cap reached"]
