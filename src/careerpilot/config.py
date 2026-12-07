from __future__ import annotations

import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "data" / "careerpilot.db"
FIXTURE_DIR = ROOT / "fixtures"
DEFAULT_DEMO_API_TOKEN = "careerpilot-demo-token"


def database_path() -> Path:
    return Path(os.getenv("CAREERPILOT_DB", str(DEFAULT_DB))).expanduser()


def demo_mode() -> bool:
    return os.getenv("CAREERPILOT_MODE", "demo").lower() != "live"


def api_token() -> str:
    """Return configured token, or a local-only token in demo mode."""
    configured = os.getenv("CAREERPILOT_API_TOKEN", "").strip()
    if configured:
        return configured
    return DEFAULT_DEMO_API_TOKEN if demo_mode() else ""
