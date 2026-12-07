from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


TRACKING_PARAMS = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "trk", "ref"}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def canonical_url(value: str) -> str:
    """Remove tracking-only query parameters while preserving job identifiers."""
    parts = urlsplit(value.strip())
    query = [(key, val) for key, val in parse_qsl(parts.query, keep_blank_values=True) if key.lower() not in TRACKING_PARAMS]
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, urlencode(query), ""))


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def lead_identity(record: dict) -> str:
    provider_id = normalize_text(str(record.get("provider_id", "")))
    if provider_id:
        return f"provider:{provider_id}"
    source = canonical_url(str(record.get("source_url", "")))
    title = normalize_text(str(record.get("title", "")))
    employer = normalize_text(str(record.get("employer", record.get("buyer", ""))))
    return "fingerprint:" + hashlib.sha256(f"{source}|{employer}|{title}".encode()).hexdigest()[:24]


def score_lead(record: dict) -> int:
    """Rank signal only; send policy never depends on this score."""
    score = 0
    score += min(35, int(record.get("skill_match", 0)))
    score += min(25, int(record.get("geography_match", 0)))
    score += min(20, int(record.get("eligibility_match", 0)))
    score += min(10, int(record.get("freshness", 0)))
    score += min(10, int(record.get("source_confidence", 0)))
    return min(score, 100)


def exclusion_reason(record: dict) -> str | None:
    if record.get("expired"):
        return "expired"
    if record.get("paid_to_apply"):
        return "paid_to_apply"
    if record.get("unpaid_confirmed"):
        return "unpaid_confirmed"
    return None


@dataclass(frozen=True)
class DraftContract:
    lead_id: str
    recipient: str
    subject: str
    body: str
    attachment_id: str | None = None

    def approval_hash(self) -> str:
        value = "|".join((self.lead_id, self.recipient, self.subject, self.body, self.attachment_id or ""))
        return hashlib.sha256(value.encode()).hexdigest()


def draft_for_lead(lead: dict) -> DraftContract:
    pipeline = lead["pipeline"]
    recipient = lead.get("contact_email") or "manual-review-required"
    name = lead.get("employer") or lead.get("buyer") or "the team"
    title = lead.get("title") or lead.get("deliverable") or "your project"
    if pipeline == "jobs":
        subject = f"Application: {title}"
        body = (
            f"Hello {name} team,\n\n"
            f"I am interested in the {title} opportunity. My approved profile includes Python, SQL, and ML experience.\n"
            "Could you confirm the next step and whether this role accepts final-year candidates?\n\n"
            "Regards,\nCareerPilot owner"
        )
    else:
        subject = f"Question about {title}"
        body = (
            f"Hello,\n\nI saw your request for {title}. I can help with Python, backend, and automation work.\n"
            "What outcome and deadline matter most for this brief?\n\nRegards,\nCareerPilot owner"
        )
    return DraftContract(lead_id=lead["id"], recipient=recipient, subject=subject, body=body)
