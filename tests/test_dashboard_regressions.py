from fastapi.testclient import TestClient

from careerpilot.api import app, service
from careerpilot.storage import Store


def test_stale_preview_cannot_approve_another_revision(tmp_path, monkeypatch):
    monkeypatch.setenv('CAREERPILOT_API_TOKEN','regression-owner')
    service.store=Store(tmp_path/'approval.db')
    service.store.seed_fixtures()
    c=TestClient(app,headers={'Authorization':'Bearer regression-owner'})
    c.post('/v1/runs/jobs',json={'idempotency_key':'preview'})
    draft=c.get('/v1/drafts').json()[0]
    changed=c.patch(f"/v1/drafts/{draft['id']}",json={'body':'New content from another client'}).json()
    rejected=c.post(f"/v1/drafts/{draft['id']}/approve",json={'expected_revision':draft['revision']})
    assert rejected.status_code==409
    stored=c.get('/v1/drafts').json()[0]
    assert stored['state']=='draft' and stored['approval_hash'] is None
    assert c.post(f"/v1/drafts/{draft['id']}/approve",json={'expected_revision':changed['revision']}).status_code==200


def test_optional_profile_fields_can_be_removed(tmp_path, monkeypatch):
    monkeypatch.setenv('CAREERPILOT_API_TOKEN','regression-owner')
    service.store=Store(tmp_path/'profile.db')
    c=TestClient(app,headers={'Authorization':'Bearer regression-owner'})
    assert c.put('/v1/profile',json={'display_name':'QA Owner','location':'Rajkot','graduation_year':2027}).status_code==200
    response=c.put('/v1/profile',json={'location':None,'graduation_year':None})
    assert response.status_code==200
    assert response.json()['location'] is None and response.json()['graduation_year'] is None
    assert response.json()['display_name']=='QA Owner'
    assert c.put('/v1/profile',json={'skills':None}).status_code==422
