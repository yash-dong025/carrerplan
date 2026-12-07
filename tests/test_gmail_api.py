from fastapi.testclient import TestClient

from careerpilot.api import app


def test_gmail_status_requires_authentication():
    response = TestClient(app).get("/v1/connectors/gmail")
    assert response.status_code == 401


def test_gmail_status_sanitizes_adapter_result(monkeypatch):
    from careerpilot.gmail import GmailAdapter

    monkeypatch.setenv("CAREERPILOT_API_TOKEN", "fixture-owner-key")
    monkeypatch.setattr(GmailAdapter, "status", lambda self: {
        "state": "read_only", "reason": "Connected for read-only use",
        "access_token": "must-never-leave-adapter", "live_send_enabled": True,
    })
    client = TestClient(app)
    response = client.get("/v1/connectors/gmail", headers={"Authorization": "Bearer fixture-owner-key"})
    assert response.status_code == 200
    assert response.json() == {
        "state": "read_only", "reason": "Connected for read-only use", "live_send_enabled": False,
    }
    assert "must-never-leave-adapter" not in response.text
