"""Optional Gmail v1 reader. OAuth runs only through the explicit connect command.

No send or mailbox mutation operations are exposed. Sent reconciliation is evidence
only: an empty result never establishes that an uncertain send is safe to retry.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
import logging
import os
from pathlib import Path
import re
import stat
import tempfile
from datetime import datetime
from typing import Any

from .config import ROOT

READONLY_SCOPE = "https://www.googleapis.com/auth/gmail.readonly"
SCOPES = (READONLY_SCOPE,)
AUTH_URI = "https://accounts.google.com/o/oauth2/auth"
TOKEN_URI = "https://oauth2.googleapis.com/token"
HTTP_TIMEOUT = 15
MAX_PAGES = 10
MAX_MESSAGES = 100

_ERRORS = {
    "config_missing": "Place Desktop OAuth JSON at private_data/gmail/client_secret.json, or set CAREERPILOT_GMAIL_DIR.",
    "config_invalid": "Use an original Google Desktop OAuth JSON with official Google endpoints.",
    "private_file_required": "Gmail files must be regular owner-only files (chmod 600), inside a private directory.",
    "token_missing": "Run python -m careerpilot.gmail connect to authorize read-only access.",
    "token_invalid": "Stored authorization is invalid; run python -m careerpilot.gmail connect again.",
    "scope_invalid": "Only gmail.readonly authorization is accepted; reconnect with read-only consent.",
    "dependencies_missing": "Install Gmail dependencies with uv sync --extra gmail.",
    "consent_failed": "Browser consent failed or timed out after 180 seconds; run connect again.",
    "consent_missing_code": "Callback opened without a Google authorization code. Restart connect and finish the Google consent page; do not open localhost directly.",
    "consent_state_mismatch": "Callback belongs to another consent attempt. Restart connect and use only the newest Google consent window.",
    "consent_exchange_failed": "Google rejected the code exchange. Restart connect using the newest Google consent window.",
    "unauthorized": "Gmail authorization expired or was revoked; run connect again.",
    "forbidden": "Gmail denied access; check Gmail API enablement, account policy, and quota.",
    "rate_limited": "Gmail rate limit reached; wait before reconciling again.",
    "timeout": "Gmail request timed out; reconciliation remains unresolved.",
    "provider_unavailable": "Gmail unavailable; reconciliation remains unresolved.",
    "provider_invalid": "Gmail returned invalid data; reconciliation remains unresolved.",
    "result_limit": "Gmail result limit reached; reconciliation remains unresolved.",
    "message_id_invalid": "Supply a single RFC Message-ID such as <outbound-id@example.com>.",
    "storage_failed": "Cannot store private Gmail authorization; check directory access.",
}


class GmailError(Exception):
    """Stable public error code and sanitized message; never includes provider data."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(_ERRORS[code])


def gmail_directory() -> Path:
    return Path(os.environ.get("CAREERPILOT_GMAIL_DIR", str(ROOT / "private_data" / "gmail"))).expanduser()


def _read_private_json(path: Path, missing_code: str, invalid_code: str) -> dict[str, Any]:
    try:
        # O_NOFOLLOW prevents replacing the final component with a symlink.
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor, "r", encoding="utf-8") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077 or info.st_uid != os.getuid():
                raise GmailError("private_file_required")
            if info.st_size > 65536:
                raise GmailError(invalid_code)
            data = json.load(stream)
        if not isinstance(data, dict):
            raise GmailError(invalid_code)
        return data
    except FileNotFoundError:
        raise GmailError(missing_code) from None
    except (OSError, UnicodeError, ValueError):
        raise GmailError(invalid_code) from None


def _client_config(path: Path) -> dict[str, Any]:
    data = _read_private_json(path, "config_missing", "config_invalid")
    installed = data.get("installed")
    if "web" in data or not isinstance(installed, dict):
        raise GmailError("config_invalid")
    if installed.get("auth_uri") != AUTH_URI or installed.get("token_uri") != TOKEN_URI:
        raise GmailError("config_invalid")
    if not all(isinstance(installed.get(key), str) and installed[key].strip() for key in ("client_id", "client_secret")):
        raise GmailError("config_invalid")
    if not installed["client_id"].endswith(".apps.googleusercontent.com"):
        raise GmailError("config_invalid")
    # Ignore optional fields: never accept endpoint overrides from local JSON.
    return {"installed": {key: installed[key] for key in ("client_id", "client_secret", "auth_uri", "token_uri")}}


def _validate_token(data: dict[str, Any], config: dict[str, Any]) -> None:
    expiry = data.get("expiry")
    if expiry is not None:
        try:
            if not isinstance(expiry, str) or not expiry:
                raise ValueError("invalid expiry")
            # Match google-auth's authorized-user parser before reporting readiness.
            datetime.strptime(expiry.rstrip("Z").split(".")[0], "%Y-%m-%dT%H:%M:%S")
        except ValueError:
            raise GmailError("token_invalid") from None
    scopes = data.get("scopes")
    if not isinstance(scopes, list) or scopes != list(SCOPES):
        raise GmailError("scope_invalid")
    if data.get("token_uri") != TOKEN_URI or data.get("client_id") != config["installed"]["client_id"]:
        raise GmailError("token_invalid")
    if not all(isinstance(data.get(key), str) and data[key] for key in ("refresh_token", "client_secret")):
        raise GmailError("token_invalid")
    if data["client_secret"] != config["installed"]["client_secret"]:
        raise GmailError("token_invalid")
    # Do not allow google-auth universe/refresh endpoint substitutions.
    if data.get("universe_domain", "googleapis.com") != "googleapis.com":
        raise GmailError("token_invalid")


@contextmanager
def _silent_provider_logs():
    # SDK debug logs can include authorization codes, token bodies, and headers.
    # Imports run before this context, so their module loggers already exist.
    prefixes = ("google_auth_oauthlib", "requests_oauthlib", "oauthlib", "google.auth", "googleapiclient")
    logging.getLogger("google_auth_oauthlib.flow")
    loggers = [logger for name, logger in logging.Logger.manager.loggerDict.copy().items()
               if isinstance(logger, logging.Logger) and name.startswith(prefixes)]
    reject = lambda record: False
    for logger in loggers:
        logger.addFilter(reject)
    try:
        yield
    finally:
        for logger in loggers:
            logger.removeFilter(reject)


class GmailAdapter:
    def __init__(self, private_dir: Path | None = None, *, service: Any = None):
        self.private_dir = Path(private_dir) if private_dir is not None else gmail_directory()
        self.client_path = self.private_dir / "client_secret.json"
        self.token_path = self.private_dir / "token.json"
        self._injected_service = service

    def status(self) -> dict[str, Any]:
        """Inspect local authorization only. Never refresh or call Gmail."""
        result = {"state": "not_configured", "connected": False, "read_only": True, "send_enabled": False,
                  "reason": _ERRORS["config_missing"]}
        try:
            config = _client_config(self.client_path)
            result.update(state="not_connected", reason=_ERRORS["token_missing"])
            data = _read_private_json(self.token_path, "token_missing", "token_invalid")
            _validate_token(data, config)
            result.update(state="connected", connected=True,
                          reason="Read-only authorization stored locally; provider access is checked during reconciliation.")
        except GmailError as error:
            if error.code not in {"config_missing", "token_missing"}:
                result["state"] = "invalid"
            result["reason"] = str(error)
        return result

    def _write_token(self, credentials: Any, config: dict[str, Any]) -> None:
        temporary = None
        try:
            data = json.loads(credentials.to_json())
            if not isinstance(data, dict):
                raise GmailError("token_invalid")
            _validate_token(data, config)
            if self.private_dir.is_symlink():
                raise GmailError("private_file_required")
            self.private_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
            os.chmod(self.private_dir, 0o700)
            descriptor, temporary = tempfile.mkstemp(prefix=".token-", dir=self.private_dir)
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                os.fchmod(stream.fileno(), 0o600)
                json.dump(data, stream)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.token_path)
        except GmailError:
            raise
        except (OSError, ValueError, TypeError):
            raise GmailError("storage_failed") from None
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)

    def connect(self) -> dict[str, Any]:
        """Explicit owner consent in the system browser; never print OAuth URLs."""
        config = _client_config(self.client_path)
        try:
            from google_auth_oauthlib.flow import InstalledAppFlow
        except ImportError:
            raise GmailError("dependencies_missing") from None
        try:
            flow = InstalledAppFlow.from_client_config(config, scopes=list(SCOPES), autogenerate_code_verifier=True)
            request = flow.oauth2session.request

            def bounded_request(*args, **kwargs):
                kwargs["timeout"] = HTTP_TIMEOUT
                return request(*args, **kwargs)

            flow.oauth2session.request = bounded_request
            with _silent_provider_logs():
                credentials = flow.run_local_server(
                    host="localhost", bind_addr="127.0.0.1", port=0,
                    authorization_prompt_message="", open_browser=True, timeout_seconds=180,
                    success_message="CareerPilot read-only consent received. You may close this window.",
                    access_type="offline", prompt="consent", include_granted_scopes="false",
                )
            granted = getattr(credentials, "granted_scopes", None)
            if granted is not None and set(granted) != set(SCOPES):
                raise GmailError("scope_invalid")
        except GmailError:
            raise
        except Exception as error:
            error_type = type(error).__name__
            code = {
                "MissingCodeError": "consent_missing_code",
                "MismatchingStateError": "consent_state_mismatch",
                "InvalidGrantError": "consent_exchange_failed",
            }.get(error_type, "consent_failed")
            raise GmailError(code) from None
        self._write_token(credentials, config)
        return self.status()

    def _service(self):
        if self._injected_service is not None:
            return self._injected_service
        config = _client_config(self.client_path)
        data = _read_private_json(self.token_path, "token_missing", "token_invalid")
        _validate_token(data, config)
        try:
            import httplib2
            from google.auth.transport.requests import Request
            from google.oauth2.credentials import Credentials
            from google_auth_httplib2 import AuthorizedHttp
            from googleapiclient.discovery import build
        except ImportError:
            raise GmailError("dependencies_missing") from None
        try:
            credentials = Credentials.from_authorized_user_info(data, scopes=list(SCOPES))
            if not credentials.valid:
                request = Request()
                with _silent_provider_logs():
                    credentials.refresh(lambda *args, **kwargs: request(*args, **{**kwargs, "timeout": HTTP_TIMEOUT}))
                granted = getattr(credentials, "granted_scopes", None)
                if granted is not None and set(granted) != set(SCOPES):
                    raise GmailError("scope_invalid")
                self._write_token(credentials, config)
            http = AuthorizedHttp(credentials, http=httplib2.Http(timeout=HTTP_TIMEOUT), max_refresh_attempts=0)
            return build("gmail", "v1", http=http, cache_discovery=False, static_discovery=True)
        except GmailError:
            raise
        except TimeoutError:
            raise GmailError("timeout") from None
        except Exception:
            raise GmailError("unauthorized") from None

    @staticmethod
    def _execute(request: Any) -> dict[str, Any]:
        try:
            # No automatic retries: callers retain unresolved state on any failure.
            with _silent_provider_logs():
                data = request.execute(num_retries=0)
        except TimeoutError:
            raise GmailError("timeout") from None
        except Exception as error:
            status = getattr(getattr(error, "resp", None), "status", None)
            code = {401: "unauthorized", 403: "forbidden", 429: "rate_limited"}.get(status, "provider_unavailable")
            raise GmailError(code) from None
        if not isinstance(data, dict):
            raise GmailError("provider_invalid")
        return data

    def reconcile_sent(self, message_id: str) -> list[dict[str, str]]:
        """Find exact RFC Message-ID evidence in Sent; return no partial results."""
        if not isinstance(message_id, str) or len(message_id) > 998:
            raise GmailError("message_id_invalid")
        # Strict dot-atom subset excludes search operators, whitespace, and CRLF.
        atom = r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+"
        if not re.fullmatch(rf"<{atom}(?:\.{atom})*@{atom}(?:\.{atom})*>", message_id):
            raise GmailError("message_id_invalid")
        service = self._service()
        messages = service.users().messages()
        found: list[dict[str, str]] = []
        seen_ids: set[str] = set()
        seen_pages: set[str] = set()
        page_token = None
        for _ in range(MAX_PAGES):
            arguments = dict(userId="me", labelIds=["SENT"], q=f"rfc822msgid:{message_id}", maxResults=100)
            if page_token:
                arguments["pageToken"] = page_token
            page = self._execute(messages.list(**arguments))
            rows = page.get("messages", [])
            if not isinstance(rows, list):
                raise GmailError("provider_invalid")
            for row in rows:
                if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"]:
                    raise GmailError("provider_invalid")
                provider_id = row["id"]
                if provider_id in seen_ids:
                    continue
                seen_ids.add(provider_id)
                if len(seen_ids) > MAX_MESSAGES:
                    raise GmailError("result_limit")
                item = self._execute(messages.get(userId="me", id=provider_id, format="metadata", metadataHeaders=["Message-ID"]))
                if item.get("id") != provider_id or not isinstance(item.get("threadId"), str):
                    raise GmailError("provider_invalid")
                payload = item.get("payload")
                if not isinstance(payload, dict) or not isinstance(payload.get("headers"), list) or not isinstance(item.get("labelIds"), list):
                    raise GmailError("provider_invalid")
                headers = payload["headers"]
                if any(not isinstance(header, dict) or not isinstance(header.get("name"), str) or not isinstance(header.get("value"), str) for header in headers):
                    raise GmailError("provider_invalid")
                ids = [header["value"].strip() for header in headers if header["name"].lower() == "message-id"]
                if ids == [message_id] and "SENT" in item["labelIds"]:
                    found.append({"id": provider_id, "thread_id": item["threadId"], "message_id": message_id})
            page_token = page.get("nextPageToken")
            if page_token is None or page_token == "":
                return found
            if not isinstance(page_token, str) or page_token in seen_pages:
                raise GmailError("provider_invalid")
            seen_pages.add(page_token)
        raise GmailError("result_limit")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Local Gmail read-only authorization")
    parser.add_argument("command", choices=["connect", "status"])
    args = parser.parse_args(argv)
    try:
        adapter = GmailAdapter()
        result = adapter.connect() if args.command == "connect" else adapter.status()
        print(json.dumps(result, sort_keys=True))
        return 0
    except GmailError as error:
        print(json.dumps({"state": "error", "error": error.code, "reason": str(error)}, sort_keys=True))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
