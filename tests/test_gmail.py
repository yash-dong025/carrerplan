"""Synthetic Gmail contracts only. No real credentials, browser, or HTTP calls."""
import builtins
import importlib
import json
import logging
from pathlib import Path
from types import SimpleNamespace
import sys

import pytest

from careerpilot import gmail
from careerpilot.gmail import GmailAdapter, GmailError, READONLY_SCOPE, SCOPES


@pytest.fixture
def private_dir(tmp_path):
    directory = tmp_path / "gmail"
    directory.mkdir(mode=0o700)
    write_json(directory / "client_secret.json", client_config())
    return directory


def client_config():
    return {"installed": {"client_id": "synthetic.apps.googleusercontent.com", "client_secret": "synthetic-secret",
                          "auth_uri": gmail.AUTH_URI, "token_uri": gmail.TOKEN_URI,
                          "redirect_uris": ["http://localhost"]}}


def token_data():
    return {"token": "synthetic-access-token", "refresh_token": "synthetic-refresh-token", "token_uri": gmail.TOKEN_URI,
            "client_id": "synthetic.apps.googleusercontent.com", "client_secret": "synthetic-secret",
            "scopes": [READONLY_SCOPE], "expiry": "2099-01-01T00:00:00Z"}


def write_json(path, data):
    path.write_text(json.dumps(data))
    path.chmod(0o600)


class Credentials:
    granted_scopes = list(SCOPES)

    def to_json(self):
        return json.dumps(token_data())


class FakeFlow:
    def __init__(self, failure=None):
        self.failure = failure
        self.oauth2session = SimpleNamespace(request=lambda *args, **kwargs: kwargs)
        self.options = None

    def run_local_server(self, **kwargs):
        self.options = kwargs
        logging.getLogger("google_auth_oauthlib.flow").warning("synthetic-auth-code-must-not-log")
        logging.getLogger("requests_oauthlib.oauth2_session").debug("synthetic-token-must-not-log")
        if self.failure:
            raise self.failure
        return Credentials()


def inject_flow(monkeypatch, flow):
    captured = {}

    def factory(config, **kwargs):
        captured.update(config=config, **kwargs)
        return flow

    monkeypatch.setitem(sys.modules, "google_auth_oauthlib.flow", SimpleNamespace(InstalledAppFlow=SimpleNamespace(from_client_config=factory)))
    return captured


@pytest.mark.parametrize("error_name,code", [
    ("MissingCodeError", "consent_missing_code"),
    ("MismatchingStateError", "consent_state_mismatch"),
    ("InvalidGrantError", "consent_exchange_failed"),
])
def test_consent_errors_are_sanitized(private_dir, monkeypatch, error_name, code):
    error_class = type(error_name, (Exception,), {})
    inject_flow(monkeypatch, FakeFlow(error_class("private-provider-error-must-not-leak")))
    with pytest.raises(GmailError) as caught:
        GmailAdapter(private_dir).connect()
    assert caught.value.code == code
    assert "private-provider-error" not in str(caught.value)


def test_optional_imports_are_lazy(monkeypatch):
    original = builtins.__import__

    def guarded(name, *args, **kwargs):
        assert not name.startswith(("google", "httplib2"))
        return original(name, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(builtins, "__import__", guarded)
        spec = importlib.util.spec_from_file_location("careerpilot._gmail_lazy_check", gmail.__file__)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)


def test_directory_configurable_and_default(monkeypatch, tmp_path):
    monkeypatch.delenv("CAREERPILOT_GMAIL_DIR", raising=False)
    assert gmail.gmail_directory() == gmail.ROOT / "private_data" / "gmail"
    monkeypatch.setenv("CAREERPILOT_GMAIL_DIR", str(tmp_path))
    assert GmailAdapter().private_dir == tmp_path


def test_status_local_sanitized(private_dir):
    adapter = GmailAdapter(private_dir)
    assert adapter.status()["state"] == "not_connected"
    write_json(private_dir / "token.json", token_data())
    result = adapter.status()
    assert result["state"] == "connected"
    assert result["send_enabled"] is False
    assert result["read_only"] is True
    serialized = json.dumps(result)
    assert "synthetic" not in serialized
    assert "token_uri" not in serialized
    assert not hasattr(adapter, "send")


@pytest.mark.parametrize("expiry", [5, "", "invalid", "2026-99-01T00:00:00Z", [], {}])
def test_status_rejects_malformed_expiry(private_dir, expiry):
    write_json(private_dir / "token.json", {**token_data(), "expiry": expiry})
    assert GmailAdapter(private_dir).status()["state"] == "invalid"


@pytest.mark.parametrize("change", [
    lambda data: {"web": data["installed"]},
    lambda data: {"installed": {**data["installed"], "auth_uri": "https://evil.test/auth"}},
    lambda data: {"installed": {**data["installed"], "token_uri": "https://oauth2.googleapis.com/token?override=1"}},
    lambda data: {"installed": {**data["installed"], "client_id": "wrong"}},
    lambda data: {"installed": {**data["installed"], "client_secret": ""}},
])
def test_reject_untrusted_client_config(private_dir, change):
    write_json(private_dir / "client_secret.json", change(client_config()))
    assert GmailAdapter(private_dir).status()["state"] == "invalid"
    with pytest.raises(GmailError, match="original Google Desktop"):
        GmailAdapter(private_dir).connect()


@pytest.mark.parametrize("changes,code", [
    ({"scopes": [READONLY_SCOPE, "https://www.googleapis.com/auth/gmail.send"]}, "scope_invalid"),
    ({"scopes": None}, "scope_invalid"),
    ({"token_uri": "https://evil.test/token"}, "token_invalid"),
    ({"client_id": "other.apps.googleusercontent.com"}, "token_invalid"),
    ({"refresh_token": ""}, "token_invalid"),
    ({"universe_domain": "evil.test"}, "token_invalid"),
])
def test_reject_untrusted_tokens(private_dir, changes, code):
    write_json(private_dir / "token.json", {**token_data(), **changes})
    adapter = GmailAdapter(private_dir)
    assert adapter.status()["state"] == "invalid"
    with pytest.raises(GmailError) as caught:
        adapter._service()
    assert caught.value.code == code


def test_private_file_permissions_and_symlinks(private_dir):
    adapter = GmailAdapter(private_dir)
    adapter.client_path.chmod(0o644)
    assert adapter.status()["state"] == "invalid"
    adapter.client_path.chmod(0o600)
    write_json(private_dir / "elsewhere.json", token_data())
    adapter.token_path.symlink_to(private_dir / "elsewhere.json")
    assert adapter.status()["state"] == "invalid"


def test_connect_pkce_localhost_private_atomic_write(private_dir, monkeypatch, capsys, caplog):
    flow = FakeFlow()
    logging.getLogger("requests_oauthlib.oauth2_session")
    caplog.set_level(logging.DEBUG)
    captured = inject_flow(monkeypatch, flow)
    private_dir.chmod(0o755)
    status = GmailAdapter(private_dir).connect()
    assert status["state"] == "connected"
    assert captured["scopes"] == [READONLY_SCOPE]
    assert captured["autogenerate_code_verifier"] is True
    assert flow.options["host"] == "localhost"
    assert flow.options["bind_addr"] == "127.0.0.1"
    assert flow.options["port"] == 0
    assert flow.options["timeout_seconds"] == 180
    assert flow.options["open_browser"] is True
    assert flow.options["authorization_prompt_message"] == ""
    assert flow.options["include_granted_scopes"] == "false"
    assert flow.options["prompt"] == "consent"
    assert flow.oauth2session.request("POST", "synthetic", timeout=999)["timeout"] == 15
    assert private_dir.stat().st_mode & 0o777 == 0o700
    assert (private_dir / "token.json").stat().st_mode & 0o777 == 0o600
    assert not list(private_dir.glob(".token-*"))
    assert capsys.readouterr().out == ""
    assert "synthetic-auth-code" not in caplog.text
    assert "synthetic-token" not in caplog.text


def test_consent_timeout_sanitized_preserves_token(private_dir, monkeypatch):
    write_json(private_dir / "token.json", token_data())
    before = (private_dir / "token.json").read_bytes()
    inject_flow(monkeypatch, FakeFlow(TimeoutError("synthetic-secret-url")))
    with pytest.raises(GmailError) as caught:
        GmailAdapter(private_dir).connect()
    assert caught.value.code == "consent_failed"
    assert "synthetic-secret" not in str(caught.value)
    assert (private_dir / "token.json").read_bytes() == before


def test_atomic_write_failure_preserves_previous(private_dir, monkeypatch):
    write_json(private_dir / "token.json", token_data())
    before = (private_dir / "token.json").read_bytes()
    monkeypatch.setattr(gmail.os, "replace", lambda *args: (_ for _ in ()).throw(OSError("private-content")))
    with pytest.raises(GmailError) as caught:
        GmailAdapter(private_dir)._write_token(Credentials(), client_config())
    assert caught.value.code == "storage_failed"
    assert (private_dir / "token.json").read_bytes() == before
    assert not list(private_dir.glob(".token-*"))


class Request:
    def __init__(self, result):
        self.result = result

    def execute(self, *, num_retries):
        assert num_retries == 0
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


class Mailbox:
    def __init__(self, pages, details=None):
        self.pages = iter(pages)
        self.details = details or {}
        self.calls = []

    def users(self):
        return self

    def messages(self):
        return self

    def list(self, **kwargs):
        self.calls.append(("list", kwargs))
        return Request(next(self.pages))

    def get(self, **kwargs):
        self.calls.append(("get", kwargs))
        return Request(self.details[kwargs["id"]])


def detail(provider_id="m1", message_id="<outbound@example.com>", labels=None):
    return {"id": provider_id, "threadId": "thread1", "labelIds": ["SENT"] if labels is None else labels,
            "payload": {"headers": [{"name": "Message-ID", "value": message_id}]}}


def test_reconcile_exact_sent_headers_paginates_deduplicates():
    mailbox = Mailbox([
        {"messages": [{"id": "m1"}], "nextPageToken": "page2"},
        {"messages": [{"id": "m1"}, {"id": "m2"}, {"id": "m3"}]},
    ], {"m1": detail(), "m2": detail("m2", "<other@example.com>"), "m3": detail("m3", labels=["INBOX"])})
    found = GmailAdapter(service=mailbox).reconcile_sent("<outbound@example.com>")
    assert found == [{"id": "m1", "thread_id": "thread1", "message_id": "<outbound@example.com>"}]
    assert mailbox.calls[0] == ("list", {"userId": "me", "labelIds": ["SENT"], "q": "rfc822msgid:<outbound@example.com>", "maxResults": 100})
    assert mailbox.calls[1] == ("get", {"userId": "me", "id": "m1", "format": "metadata", "metadataHeaders": ["Message-ID"]})
    assert mailbox.calls[2][1]["pageToken"] == "page2"
    assert len(mailbox.calls) == 5


@pytest.mark.parametrize("value", [None, "", "hello", "<a@example.com> OR in:inbox", "<a@example.com>\r\nBcc: x", "<a b@example.com>", "<a@>"])
def test_query_injection_rejected_before_access(value):
    with pytest.raises(GmailError) as caught:
        GmailAdapter(service=object()).reconcile_sent(value)
    assert caught.value.code == "message_id_invalid"


@pytest.mark.parametrize("status,code", [(401, "unauthorized"), (403, "forbidden"), (429, "rate_limited"), (503, "provider_unavailable")])
def test_provider_errors_sanitized_no_partial_results(status, code):
    error = RuntimeError("sensitive-provider-body")
    error.resp = SimpleNamespace(status=status)
    mailbox = Mailbox([{"messages": [{"id": "m1"}], "nextPageToken": "page2"}, error], {"m1": detail()})
    with pytest.raises(GmailError) as caught:
        GmailAdapter(service=mailbox).reconcile_sent("<outbound@example.com>")
    assert caught.value.code == code
    assert "sensitive-provider-body" not in str(caught.value)


def test_timeout_and_empty_result():
    assert GmailAdapter(service=Mailbox([{}])).reconcile_sent("<outbound@example.com>") == []
    with pytest.raises(GmailError) as caught:
        GmailAdapter(service=Mailbox([TimeoutError("private")])).reconcile_sent("<outbound@example.com>")
    assert caught.value.code == "timeout"


@pytest.mark.parametrize("page", [[], {"messages": None}, {"messages": [{}]}, {"nextPageToken": 5}])
def test_invalid_provider_schema(page):
    with pytest.raises(GmailError) as caught:
        GmailAdapter(service=Mailbox([page])).reconcile_sent("<outbound@example.com>")
    assert caught.value.code == "provider_invalid"


def test_page_limit_and_repeated_cursor(monkeypatch):
    monkeypatch.setattr(gmail, "MAX_PAGES", 1)
    with pytest.raises(GmailError) as caught:
        GmailAdapter(service=Mailbox([{"nextPageToken": "next"}])).reconcile_sent("<outbound@example.com>")
    assert caught.value.code == "result_limit"
    monkeypatch.setattr(gmail, "MAX_PAGES", 10)
    with pytest.raises(GmailError) as caught:
        GmailAdapter(service=Mailbox([{"nextPageToken": "next"}, {"nextPageToken": "next"}])).reconcile_sent("<outbound@example.com>")
    assert caught.value.code == "provider_invalid"


def test_cli_sanitized_status_and_failure(private_dir, monkeypatch, capsys):
    monkeypatch.setenv("CAREERPILOT_GMAIL_DIR", str(private_dir))
    assert gmail.main(["status"]) == 0
    assert json.loads(capsys.readouterr().out)["state"] == "not_connected"
    inject_flow(monkeypatch, FakeFlow(RuntimeError("private-provider-response")))
    assert gmail.main(["connect"]) == 1
    result = capsys.readouterr().out
    assert json.loads(result)["error"] == "consent_failed"
    assert "private-provider-response" not in result


def inject_reader_sdk(monkeypatch, *, refresh_failure=None):
    calls = {}

    class ReaderCredentials(Credentials):
        valid = False

        @classmethod
        def from_authorized_user_info(cls, data, scopes):
            calls["scopes"] = scopes
            return cls()

        def refresh(self, request):
            calls["refresh"] = True
            request(url="https://oauth2.googleapis.com/token", timeout=999)
            if refresh_failure:
                raise refresh_failure

    class RefreshRequest:
        def __call__(self, **kwargs):
            calls["refresh_timeout"] = kwargs["timeout"]

    def http(**kwargs):
        calls["http"] = kwargs
        return "bounded-http"

    def authorized(credentials, **kwargs):
        calls["authorized"] = kwargs
        return "authorized-http"

    def build(*args, **kwargs):
        calls["build"] = (args, kwargs)
        return "fake-service"

    for name, module in {
        "httplib2": SimpleNamespace(Http=http),
        "google.auth.transport.requests": SimpleNamespace(Request=RefreshRequest),
        "google.oauth2.credentials": SimpleNamespace(Credentials=ReaderCredentials),
        "google_auth_httplib2": SimpleNamespace(AuthorizedHttp=authorized),
        "googleapiclient.discovery": SimpleNamespace(build=build),
    }.items():
        monkeypatch.setitem(sys.modules, name, module)
    return calls


def test_reader_refresh_and_v1_build_contract(private_dir, monkeypatch):
    write_json(private_dir / "token.json", token_data())
    calls = inject_reader_sdk(monkeypatch)
    assert GmailAdapter(private_dir)._service() == "fake-service"
    assert calls["scopes"] == [READONLY_SCOPE]
    assert calls["refresh"] is True
    assert calls["refresh_timeout"] == 15
    assert calls["http"] == {"timeout": 15}
    assert calls["authorized"] == {"http": "bounded-http", "max_refresh_attempts": 0}
    assert calls["build"] == (("gmail", "v1"), {"http": "authorized-http", "cache_discovery": False, "static_discovery": True})
    assert (private_dir / "token.json").stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize("failure,code", [(RuntimeError("private-invalid-grant"), "unauthorized"), (TimeoutError("private-timeout"), "timeout")])
def test_refresh_failure_no_token_mutation(private_dir, monkeypatch, failure, code):
    write_json(private_dir / "token.json", token_data())
    before = (private_dir / "token.json").read_bytes()
    inject_reader_sdk(monkeypatch, refresh_failure=failure)
    with pytest.raises(GmailError) as caught:
        GmailAdapter(private_dir)._service()
    assert caught.value.code == code
    assert "private-" not in str(caught.value)
    assert (private_dir / "token.json").read_bytes() == before


def test_missing_optional_dependencies_sanitized(private_dir, monkeypatch):
    original = builtins.__import__

    def missing(name, *args, **kwargs):
        if name == "google_auth_oauthlib.flow":
            raise ImportError("synthetic missing dependency")
        return original(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", missing)
    with pytest.raises(GmailError) as caught:
        GmailAdapter(private_dir).connect()
    assert caught.value.code == "dependencies_missing"


def test_extra_granted_scope_rejected(private_dir, monkeypatch):
    inject_flow(monkeypatch, FakeFlow())
    monkeypatch.setattr(Credentials, "granted_scopes", [READONLY_SCOPE, "https://www.googleapis.com/auth/gmail.send"])
    with pytest.raises(GmailError) as caught:
        GmailAdapter(private_dir).connect()
    assert caught.value.code == "scope_invalid"
    assert not (private_dir / "token.json").exists()


def test_message_limit_no_partial_result(monkeypatch):
    monkeypatch.setattr(gmail, "MAX_MESSAGES", 1)
    mailbox = Mailbox([{"messages": [{"id": "m1"}, {"id": "m2"}]}], {"m1": detail()})
    with pytest.raises(GmailError) as caught:
        GmailAdapter(service=mailbox).reconcile_sent("<outbound@example.com>")
    assert caught.value.code == "result_limit"


@pytest.mark.parametrize("changes", [{"payload": None}, {"threadId": None}, {"id": "wrong"},
                                     {"payload": {"headers": [None]}}, {"labelIds": "SENT"}])
def test_message_metadata_schema_validation(changes):
    mailbox = Mailbox([{"messages": [{"id": "m1"}]}], {"m1": {**detail(), **changes}})
    with pytest.raises(GmailError) as caught:
        GmailAdapter(service=mailbox).reconcile_sent("<outbound@example.com>")
    assert caught.value.code == "provider_invalid"
