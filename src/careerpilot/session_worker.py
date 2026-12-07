"""Mac-only awake-session scheduler.

Run beside the local API when Work Session is active. SQLite remains source of truth;
restarting this process leaves session Idle and preserves completed run history.
"""

from __future__ import annotations

import argparse
import platform
import time
from datetime import datetime, timezone

from .service import CareerPilotService
from .storage import Store


def tick(service: CareerPilotService) -> dict | None:
    session = service.session()
    if session.get("state") != "running" or not session.get("next_run_at"):
        return None
    due = datetime.fromisoformat(session["next_run_at"])
    if due > datetime.now(timezone.utc):
        return None
    key = f"session-scheduled-{due.isoformat()}"
    return service.run_session(["jobs", "freelance", "inbox"], key)


def main() -> int:
    if platform.system() != "Darwin":
        raise SystemExit("Work Session worker is Mac-only")
    parser = argparse.ArgumentParser()
    parser.add_argument("--poll-seconds", type=int, default=15)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    # Worker attaches to active API state. It must not reset session to Idle.
    service = CareerPilotService(Store(reset_session=False))
    while True:
        tick(service)
        if args.once:
            return 0
        time.sleep(max(1, min(args.poll_seconds, 300)))


if __name__ == "__main__":
    raise SystemExit(main())
