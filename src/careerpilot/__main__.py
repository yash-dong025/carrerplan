"""Start CareerPilot locally: python -m careerpilot."""
from __future__ import annotations

import argparse
import os


def main() -> None:
    import uvicorn
    from dotenv import load_dotenv

    load_dotenv()

    parser = argparse.ArgumentParser(description="CareerPilot local dashboard")
    parser.add_argument("--port", type=int, default=int(os.environ.get("CAREERPILOT_PORT", "8787")))
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("port must be between 1024 and 65535")
    uvicorn.run("careerpilot.web:app", host="127.0.0.1", port=args.port, access_log=False)


if __name__ == "__main__":
    main()
