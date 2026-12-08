"""Local workspace read model and bounded, network-free input validation."""
from __future__ import annotations

import ipaddress
import json
import platform
import re
from datetime import datetime, time, timedelta, timezone
from typing import Any
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from .domain import canonical_url, utc_now


def safe_url(value: str, *, host: str | None = None) -> str:
    """Accept public HTTP(S) links as data; never resolve or fetch them."""
    if not isinstance(value, str) or len(value) > 2048 or any(ord(c) < 33 for c in value):
        raise ValueError("URL must be a public HTTP(S) URL")
    try:
        parts = urlsplit(value)
        hostname = (parts.hostname or "").lower().rstrip(".")
        port = parts.port
        if parts.scheme.lower() not in {"https", "http"} or not hostname or parts.username is not None or parts.password is not None:
            raise ValueError
        if "\\" in value or "%" in parts.netloc or port not in {None, 80, 443}:
            raise ValueError
        if hostname in {"localhost", "localhost.localdomain"} or hostname.endswith((".localhost", ".local", ".internal")):
            raise ValueError
        try:
            address = ipaddress.ip_address(hostname)
        except ValueError:
            if not re.fullmatch(r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62}", hostname):
                raise ValueError
        else:
            if not address.is_global:
                raise ValueError
        if host and hostname not in {host, f"www.{host}"}:
            raise ValueError
    except (ValueError, UnicodeError):
        raise ValueError("URL must be a public HTTP(S) URL" + (f" on {host}" if host else "")) from None
    return canonical_url(value)


def valid_recipient(value: str) -> str:
    value = value.strip()
    if len(value) > 254 or not re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?\.[A-Za-z]{2,63}", value):
        raise ValueError("recipient must be a single email address")
    return value


def day_bounds(zone_name: str, day: str | None = None) -> tuple[str, str]:
    zone = ZoneInfo(zone_name)
    local_day = datetime.strptime(day, "%Y-%m-%d").date() if day else datetime.now(zone).date()
    start = datetime.combine(local_day, time.min, tzinfo=zone)
    return start.astimezone(timezone.utc).isoformat(), (start + timedelta(days=1)).astimezone(timezone.utc).isoformat()


def preferences(store: Any) -> dict[str, Any]:
    with store.connect() as connection:
        row = dict(connection.execute("SELECT * FROM preferences WHERE id=1").fetchone())
    return {"jobs_daily_cap": row["jobs_daily_cap"], "freelance_daily_cap": row["freelance_daily_cap"],
            "auto_jobs_requested": bool(row["auto_jobs_requested"]), "auto_freelance_requested": bool(row["auto_freelance_requested"]),
            "live_enabled": False}


def list_records(store: Any, table: str) -> list[dict[str, Any]]:
    if table not in {"posts", "portfolio", "inbound_events", "runs"}:
        raise ValueError("unknown workspace collection")
    order = {"posts": "created_at", "portfolio": "created_at", "inbound_events": "received_at", "runs": "started_at"}[table]
    with store.connect() as connection:
        rows = [dict(row) for row in connection.execute(f"SELECT * FROM {table} ORDER BY {order} DESC, id")]
    for row in rows:
        if "is_demo" in row:
            row["is_demo"] = bool(row["is_demo"])
        if table == "portfolio":
            row["approved_facts"] = json.loads(row["approved_facts"])
            row["languages"] = json.loads(row["languages"])
        if table == "inbound_events":
            row["is_demo"] = row["provider_message_id"].startswith("fixture-")
        if table == "runs":
            row["is_demo"] = True  # Current runner only processes local fixtures.
    return rows


def seed_workspace(store: Any) -> None:
    """Seed clearly synthetic examples only while demo mode is selected."""
    if store.settings().get("mode") != "demo":
        return
    with store.connect() as connection:
        connection.execute("INSERT OR IGNORE INTO posts VALUES (?, ?, ?, ?, 'demo', 1, ?)",
                           ("demo-post-python", "https://www.linkedin.com/posts/careerpilot-demo-python", "Synthetic example: seeking a Python developer for a paid inventory automation project in Gujarat. Review scope before contact.", "Demo buyer · synthetic", utc_now()))
        connection.execute("INSERT OR IGNORE INTO posts VALUES (?, ?, ?, ?, 'demo', 1, ?)",
                           ("demo-post-intern", "https://www.linkedin.com/posts/careerpilot-demo-intern", "Synthetic example: Python / ML internship, Rajkot. Confirm eligibility, stipend, and application route.", "Demo recruiter · synthetic", utc_now()))
        connection.execute("INSERT OR IGNORE INTO portfolio VALUES (?, ?, ?, ?, ?, ?, 'demo', 1, ?)",
                           ("demo-project-dashboard", "https://github.com/careerpilot-demo/inventory-dashboard", "Inventory dashboard · demo", "Synthetic portfolio example. Replace with your own approved work.", json.dumps(["Demo project uses Python and SQL", "Synthetic example; no verified production claims"]), json.dumps(["Python", "SQL"]), utc_now()))


def bundle(service: Any, day: str | None = None) -> dict[str, Any]:
    store = service.store
    seed_workspace(store)
    dashboard = store.dashboard(day)
    prefs = preferences(store)
    start, end = day_bounds(store.settings().get("timezone", "Asia/Kolkata"), day)
    with store.connect() as connection:
        quotas = {}
        for pipeline in ("jobs", "freelance"):
            used = connection.execute("SELECT COUNT(*) FROM outbound o JOIN drafts d ON d.id=o.draft_id JOIN leads l ON l.id=d.lead_id WHERE l.pipeline=? AND o.state='accepted' AND o.accepted_at>=? AND o.accepted_at<?", (pipeline, start, end)).fetchone()[0]
            quotas[pipeline] = {"daily_cap": prefs[f"{pipeline}_daily_cap"], "used": used, "remaining": max(0, prefs[f"{pipeline}_daily_cap"] - used)}
    dashboard["quotas"] = quotas
    dashboard["is_demo"] = True
    leads = [row | {"is_demo": row.get("source_kind") == "demo", "contact_verified": bool(row.get("contact_verified"))} for row in store.list_leads()]
    return {"dashboard": dashboard, "leads": leads, "drafts": store.list_drafts(), "inbox": list_records(store, "inbound_events"),
            "runs": list_records(store, "runs"), "posts": list_records(store, "posts"), "portfolio": list_records(store, "portfolio"),
            "profile": service.profile() | {"resumes": [{k: v for k, v in row.items() if k != "private_path"} for row in service.resumes()]},
            "settings": store.settings() | {"preferences": prefs},
            "connectors": {"gmail": {"state": "unverified", "read_only": True, "live_send_enabled": False, "reason": "Connection not checked by workspace. Use Gmail status for explicit authorization check."},
                           "linkedin": {"state": "manual", "read_only": True, "live_send_enabled": False, "reason": "Manually curated posts; no LinkedIn network access."},
                           "github": {"state": "manual", "read_only": True, "live_send_enabled": False, "reason": "Locally approved portfolio facts; no repository network access."}},
            "session": service.session() | {"platform": "mac" if platform.system() == "Darwin" else platform.system().lower(), "live_sends_enabled": False}}
