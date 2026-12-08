from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from careerpilot.api import service
from careerpilot.storage import Store
from careerpilot.web import app
from careerpilot import read_connectors as connectors


@pytest.fixture
def client(tmp_path: Path, monkeypatch):
    monkeypatch.setenv('CAREERPILOT_API_TOKEN', 'read-test-owner')
    service.store = Store(tmp_path / 'read.db')
    service.store.seed_fixtures()
    return TestClient(app, headers={'Authorization': 'Bearer read-test-owner'})


def test_thread_scope_required(client):
    assert client.post('/v1/mailbox/sync').status_code == 409
    assert client.post('/v1/mailbox/track', json={'thread_id': 'all:inbox'}).status_code == 422
    assert client.get('/v1/mailbox').json()['messages'] == []


def test_demo_token_cannot_access_private_mail(client, monkeypatch):
    monkeypatch.setenv('CAREERPILOT_API_TOKEN', 'careerpilot-demo-token')
    client.headers['Authorization'] = 'Bearer careerpilot-demo-token'
    assert client.get('/v1/mailbox').status_code == 403
    assert client.post('/v1/mailbox/sync').status_code == 403


def test_selected_gmail_thread_only_idempotent(client, monkeypatch):
    thread = 'abcdef1234567890'
    requested = []

    class FakeProvider:
        def users(self): return self
        def threads(self): return self
        def getProfile(self, **kwargs): return {'emailAddress': 'owner@example.test'}
        def get(self, **kwargs):
            requested.append(kwargs)
            return {'id': thread, 'messages': [
                {'id': '1234567890abcdef', 'threadId': thread, 'internalDate': '1780000000000', 'payload': {'headers': [
                    {'name': 'From', 'value': 'recruiter@example.test'}, {'name': 'Subject', 'value': 'Interview invitation'}]}},
                {'id': '2234567890abcdef', 'threadId': thread, 'internalDate': '1780000000000', 'labelIds': ['SENT'], 'payload': {'headers': [
                    {'name': 'From', 'value': 'owner@example.test'}]}}
            ]}

    monkeypatch.setattr(connectors.GmailAdapter, '_service', lambda self: FakeProvider())
    monkeypatch.setattr(connectors.GmailAdapter, '_execute', staticmethod(lambda data: data))
    assert client.post('/v1/mailbox/track', json={'thread_id': thread, 'label': 'Work'}).status_code == 200
    assert client.post('/v1/mailbox/sync').json()['imported'] == 1
    assert client.post('/v1/mailbox/sync').json()['imported'] == 0
    messages = client.get('/v1/mailbox').json()['messages']
    assert len(messages) == 1
    assert messages[0]['classification'] == 'invitation_review'
    assert requested[0]['id'] == thread and requested[0]['format'] == 'metadata'
    assert 'body' not in messages[0]


def test_github_public_import_errors_and_auth(client, monkeypatch):
    assert client.post('/v1/connectors/github/import', json={'owner': 'localhost/../../'}).status_code == 422
    monkeypatch.setattr(connectors, 'github_repositories', lambda owner: [{'name': 'demo', 'url': f'https://github.com/{owner}/demo'}])
    result = client.post('/v1/connectors/github/import', json={'owner': 'demo-owner'}).json()
    assert result['read_only'] is True and result['imported'] == 1
    client.headers.clear()
    assert client.get('/v1/mailbox').status_code == 401
    assert client.post('/v1/connectors/github/import', json={'owner': 'demo'}).status_code == 401
