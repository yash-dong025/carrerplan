import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_deployment_dry_run_passes_without_starting_services():
    result = subprocess.run(
        ["python3", "deploy/verify.py", "--skip-compose"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "PASS: deployment static checks (3 n8n workflows)" in result.stdout
    assert "NOT RUN: docker compose config" in result.stdout


def test_workflows_are_inactive_and_use_bounded_private_api_requests():
    for path in sorted((ROOT / "n8n").glob("*.json")):
        workflow = json.loads(path.read_text(encoding="utf-8"))
        assert workflow["active"] is False
        assert workflow["settings"]["timezone"] == "Asia/Kolkata"
        request = next(node for node in workflow["nodes"] if node["type"].endswith("httpRequest"))
        assert request["parameters"]["url"].startswith("http://api:8000/")
        assert request["parameters"]["options"]["timeout"] == 30000
        assert request["onError"] == "stopWorkflow"
        assert request["retryOnFail"] is True
        assert request["maxTries"] == 2
        assert request["waitBetweenTries"] == 5000


def test_backup_and_restore_scripts_have_strict_shell_syntax():
    for script in ("deploy/backup.sh", "deploy/restore.sh", "deploy/verify.sh"):
        result = subprocess.run(["bash", "-n", script], cwd=ROOT, check=False, capture_output=True, text=True)
        assert result.returncode == 0, result.stderr


def test_mac_off_verification_script_is_remote_and_tokenized():
    script = (ROOT / "deploy/verify_mac_off_dry_run.sh").read_text(encoding="utf-8")
    assert "Mac can be powered off" in script
    assert "Authorization: Bearer" in script
    assert "/v1/runs/jobs" in script
    assert "/v1/dashboard" in script

