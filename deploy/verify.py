#!/usr/bin/env python3
"""Static deployment gate; no services are started and no secrets are read."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COMPOSE = ROOT / "docker-compose.yml"
WORKFLOWS = sorted((ROOT / "n8n").glob("*.json"))


def fail(message: str) -> None:
    print(f"FAIL: {message}")
    raise SystemExit(1)


def require(text: str, pattern: str, message: str) -> None:
    if not re.search(pattern, text, flags=re.MULTILINE):
        fail(message)


def verify_compose_text() -> None:
    compose = COMPOSE.read_text(encoding="utf-8")
    for pattern, message in (
        (r"CAREERPILOT_MODE:\s*demo", "API must hard-code demo mode"),
        (r'127\.0\.0\.1:8000:8000', "API must bind loopback only"),
        (r'127\.0\.0\.1:8501:8501', "dashboard must bind loopback only"),
        (r'127\.0\.0\.1:5678:5678', "n8n must bind loopback only"),
        (r"restart:\s*unless-stopped", "all long-running services need restart policy"),
        (r"healthcheck:", "services need health checks"),
        (r"internal:\s*true", "service network must be internal"),
        (r"n8nio/n8n:\d+\.\d+\.\d+", "n8n image must use pinned semver"),
        (r"ollama/ollama:\d+\.\d+\.\d+", "Ollama image must use pinned semver"),
        (r"profiles:\s*\[\"ollama\"\]", "Ollama must remain optional"),
        (r"CAREERPILOT_API_TOKEN:\s*\$\{", "API token must be environment supplied"),
        (r"N8N_ENCRYPTION_KEY:\s*\$\{", "n8n encryption key must be environment supplied"),
    ):
        require(compose, pattern, message)
    if "CAREERPILOT_MODE: ${" in compose:
        fail("CAREERPILOT_MODE must not be externally switchable in VPS compose")


def verify_workflow(path: Path) -> None:
    try:
        workflow = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        fail(f"{path.name} invalid JSON: {error}")
    if workflow.get("active") is not False:
        fail(f"{path.name} must import inactive")
    if workflow.get("settings", {}).get("timezone") != "Asia/Kolkata":
        fail(f"{path.name} must set Asia/Kolkata timezone")
    nodes = workflow.get("nodes", [])
    if not any(node.get("type", "").endswith("scheduleTrigger") for node in nodes):
        fail(f"{path.name} missing schedule trigger")
    request_nodes = [node for node in nodes if node.get("type", "").endswith("httpRequest")]
    if len(request_nodes) != 1:
        fail(f"{path.name} must contain one API request node")
    request = request_nodes[0].get("parameters", {})
    if "http://api:8000/" not in request.get("url", ""):
        fail(f"{path.name} must use compose service URL")
    headers = request.get("headerParameters", {}).get("parameters", [])
    if not any(header.get("value") == "={{$env.CAREERPILOT_API_TOKEN}}" for header in headers):
        fail(f"{path.name} must pass token placeholder from n8n environment")
    if request.get("options", {}).get("timeout") != 30000:
        fail(f"{path.name} must bound API timeout")
    if request_nodes[0].get("onError") != "stopWorkflow":
        fail(f"{path.name} must fail workflow on API error")
    if request_nodes[0].get("retryOnFail") is not True or request_nodes[0].get("maxTries") != 2:
        fail(f"{path.name} must use bounded retries")
    if request_nodes[0].get("waitBetweenTries") != 5000:
        fail(f"{path.name} must use bounded retry delay")


def verify_compose_config(skip_compose: bool) -> None:
    if skip_compose:
        print("NOT RUN: docker compose config (explicit --skip-compose)")
        return
    try:
        result = subprocess.run(
            ["docker", "compose", "config", "--quiet"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        fail("docker compose unavailable; rerun with --skip-compose only for static checks")
    if result.returncode != 0:
        fail(f"docker compose config failed: {result.stderr.strip()}")
    print("PASS: docker compose config")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-compose", action="store_true")
    args = parser.parse_args()
    verify_compose_text()
    for workflow in WORKFLOWS:
        verify_workflow(workflow)
    verify_compose_config(args.skip_compose)
    print(f"PASS: deployment static checks ({len(WORKFLOWS)} n8n workflows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

