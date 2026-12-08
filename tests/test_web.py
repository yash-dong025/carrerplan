"""Integration gates for the custom UI and in-process awake scheduler."""
from datetime import datetime, timedelta, timezone
from threading import Event

from fastapi.testclient import TestClient

from careerpilot.api import service
from careerpilot.storage import Store
from careerpilot import web
from careerpilot.session_worker import tick as real_tick


def test_custom_ui_and_browser_boundary(tmp_path, monkeypatch):
    monkeypatch.setenv('CAREERPILOT_API_TOKEN', 'web-fixture-owner')
    service.store = Store(tmp_path / 'web.db')
    service.store.seed_fixtures()
    client = TestClient(web.app)
    page = client.get('/')
    assert page.status_code == 200
    assert 'src="/app.js"' in page.text and 'Streamlit' not in page.text
    assert "script-src 'self'" in page.headers['content-security-policy']
    assert client.get('/app.js').status_code == 200
    assert client.get('/styles.css').status_code == 200
    assert client.get('/private_data/gmail/token.json').status_code == 404
    assert client.get('/v1/workspace').status_code == 401
    assert client.get('/', headers={'Host': 'rebound.example'}).status_code == 400


def test_start_repeats_inside_server_without_extra_worker(tmp_path, monkeypatch):
    monkeypatch.setenv('CAREERPILOT_API_TOKEN', 'web-fixture-owner')
    monkeypatch.setattr(web.platform, 'system', lambda: 'Darwin')
    service.store = Store(tmp_path / 'scheduler.db')
    service.store.seed_fixtures()
    repeated = Event()

    def observed_tick(svc):
        result = real_tick(svc)
        if result is not None:
            repeated.set()
        return result

    monkeypatch.setattr(web, 'tick', observed_tick)
    with TestClient(web.app, headers={'Authorization': 'Bearer web-fixture-owner'}) as client:
        start = client.post('/v1/session/start')
        assert start.status_code == 200 and len(start.json()['runs']) == 3
        due = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
        with service.store.connect() as db:
            db.execute('UPDATE work_session SET next_run_at=? WHERE id=1', (due,))
        assert repeated.wait(timeout=9), 'The integrated scheduler did not run a due session'
        runs = client.get('/v1/runs').json()
        assert len(runs) == 6
        assert client.post('/v1/session/pause').status_code == 200
        assert client.get('/v1/session').json()['next_run_at'] is None
        assert client.get('/v1/dashboard').json()['live_sends'] == 0
