"""Explicit, read-only provider actions. No provider calls during page rendering."""
from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parseaddr
import json
import re
import urllib.error
import urllib.request

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .api import require_api_token, service
from .gmail import GmailAdapter, GmailError
from .config import DEFAULT_DEMO_API_TOKEN, api_token

router = APIRouter(dependencies=[Depends(require_api_token)])


def require_private_mail_access():
    if api_token() in {'', DEFAULT_DEMO_API_TOKEN}:
        raise HTTPException(403, detail={'error': 'Private Gmail requires a configured owner API token. Set CAREERPILOT_API_TOKEN and unlock with that token.'})


def initialize():
    with service.store.connect() as db:
        db.executescript('''
        CREATE TABLE IF NOT EXISTS tracked_mail_thread (
          id TEXT PRIMARY KEY, label TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS tracked_mail_message (
          id TEXT PRIMARY KEY, thread_id TEXT NOT NULL REFERENCES tracked_mail_thread(id),
          subject TEXT NOT NULL, safe_preview TEXT NOT NULL, classification TEXT NOT NULL,
          received_at TEXT NOT NULL, source_kind TEXT NOT NULL DEFAULT 'gmail'
        );
        ''')


class TrackThread(BaseModel):
    thread_id: str = Field(pattern=r'^[a-fA-F0-9]{8,64}$')
    label: str = Field(default='', max_length=120)


class GitHubImport(BaseModel):
    owner: str = Field(min_length=1, max_length=39, pattern=r'^[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$')


@router.get('/v1/mailbox', dependencies=[Depends(require_private_mail_access)])
def mailbox():
    initialize()
    with service.store.connect() as db:
        threads = [dict(row) for row in db.execute('SELECT * FROM tracked_mail_thread ORDER BY created_at DESC LIMIT 100')]
        messages = [dict(row) for row in db.execute('SELECT * FROM tracked_mail_message ORDER BY received_at DESC LIMIT 200')]
    return {'threads': threads, 'messages': messages, 'read_only': True, 'live_send_enabled': False}


@router.post('/v1/mailbox/track', dependencies=[Depends(require_private_mail_access)])
def track_thread(request: TrackThread):
    initialize()
    with service.store.connect() as db:
        db.execute('INSERT OR IGNORE INTO tracked_mail_thread VALUES (?, ?, ?)',
                   (request.thread_id, request.label, datetime.now(timezone.utc).isoformat()))
    return {'id': request.thread_id, 'tracked': True}


@router.delete('/v1/mailbox/track/{thread_id}', dependencies=[Depends(require_private_mail_access)])
def untrack_thread(thread_id: str):
    initialize()
    with service.store.connect() as db:
        db.execute('DELETE FROM tracked_mail_message WHERE thread_id=?', (thread_id,))
        db.execute('DELETE FROM tracked_mail_thread WHERE id=?', (thread_id,))
    return {'id': thread_id, 'tracked': False}


def classify(subject: str, headers: dict[str, str]) -> str:
    """Conservative hints only; no model can execute external actions."""
    value = subject.casefold()
    if headers.get('auto-submitted', 'no').casefold() != 'no':
        return 'auto_reply'
    if re.search(r'\b(undeliverable|delivery failure|failure notice)\b', value):
        return 'bounce'
    if re.search(r'\b(unsubscribe|stop contacting|remove me)\b', value):
        return 'opt_out_review'
    if re.search(r'\b(interview|invitation)\b', value):
        return 'invitation_review'
    return 'human_reply_review'


@router.post('/v1/mailbox/sync', dependencies=[Depends(require_private_mail_access)])
def sync_mailbox():
    initialize()
    with service.store.connect() as db:
        threads = [row['id'] for row in db.execute('SELECT id FROM tracked_mail_thread LIMIT 20')]
    if not threads:
        raise HTTPException(409, detail={'error': 'Track a work thread before syncing Gmail.'})
    adapter = GmailAdapter()
    try:
        provider = adapter._service()
        profile = adapter._execute(provider.users().getProfile(userId='me'))
        account = profile.get('emailAddress', '').casefold()
        if not account or '@' not in account:
            raise GmailError('provider_invalid')
    except GmailError as error:
        raise HTTPException(503, detail={'error': str(error)}) from None
    imported, failures = 0, []
    for thread_id in threads:
        try:
            thread = adapter._execute(provider.users().threads().get(
                userId='me', id=thread_id, format='metadata',
                metadataHeaders=['Subject', 'From', 'Auto-Submitted']))
            if thread.get('id') != thread_id or not isinstance(thread.get('messages'), list):
                raise ValueError('provider schema')
            messages = []
            for record in thread['messages'][:100]:
                if record.get('threadId') != thread_id or not re.fullmatch(r'[a-fA-F0-9]{8,64}', record.get('id', '')):
                    raise ValueError('provider schema')
                headers = {str(item['name']).lower(): str(item['value']) for item in record.get('payload', {}).get('headers', [])}
                sender = parseaddr(headers.get('from', ''))[1].casefold()
                if not sender or sender == account or 'SENT' in record.get('labelIds', []):
                    continue
                subject = headers.get('subject', '(No subject)')[:500]
                received = datetime.fromtimestamp(int(record['internalDate']) / 1000, timezone.utc).isoformat()
                messages.append((record['id'], thread_id, subject,
                                 'Tracked work thread. Review original message in Gmail.', classify(subject, headers), received))
            with service.store.connect() as db:
                for message in messages:
                    cursor = db.execute('INSERT OR IGNORE INTO tracked_mail_message (id,thread_id,subject,safe_preview,classification,received_at) VALUES (?,?,?,?,?,?)', message)
                    imported += cursor.rowcount
        except (GmailError, ValueError, KeyError, TypeError, OverflowError, OSError):
            failures.append({'thread_id': thread_id, 'reason': 'Thread unavailable or invalid. Review Gmail access and thread ID.'})
    return {'imported': imported, 'matched': len(threads), 'failures': failures, 'read_only': True}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def github_repositories(owner: str) -> list[dict]:
    request = urllib.request.Request(
        f'https://api.github.com/users/{owner}/repos?per_page=100&sort=updated&type=owner',
        headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'CareerPilot-local', 'X-GitHub-Api-Version': '2026-03-10'})
    with urllib.request.build_opener(NoRedirect).open(request, timeout=15) as response:
        content = response.read(2 * 1024 * 1024 + 1)
    if len(content) > 2 * 1024 * 1024:
        raise ValueError('response limit')
    data = json.loads(content)
    if not isinstance(data, list):
        raise ValueError('provider schema')
    items = []
    for record in data:
        if not isinstance(record, dict):
            raise ValueError('provider schema')
        if record.get('private') is not False or not re.fullmatch(r'[\w.-]{1,100}', record.get('name', '')):
            continue
        url = f'https://github.com/{owner}/{record["name"]}'
        items.append({'name': record['name'], 'url': url, 'description': str(record.get('description') or '')[:1000],
                      'languages': [record['language']] if record.get('language') else [], 'approved_facts': [],
                      'source_kind': 'github', 'is_demo': False})
    return items


@router.post('/v1/connectors/github/import')
def import_github(request: GitHubImport):
    try:
        items = github_repositories(request.owner)
    except (urllib.error.URLError, ValueError, TypeError, KeyError, OSError):
        raise HTTPException(503, detail={'error': 'GitHub unavailable or rate limited. Retry later; saved portfolio is unchanged.'}) from None
    return {'items': items, 'imported': len(items), 'truncated': len(items) == 100, 'read_only': True}
