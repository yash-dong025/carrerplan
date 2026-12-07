from __future__ import annotations

import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "data" / "careerpilot.db"
FIXTURE_DIR = ROOT / "fixtures"


def database_path() -> Path:
    return Path(os.getenv("CAREERPILOT_DB", str(DEFAULT_DB))).expanduser()


def demo_mode() -> bool:
    return os.getenv("CAREERPILOT_MODE", "demo").lower() != "live"
