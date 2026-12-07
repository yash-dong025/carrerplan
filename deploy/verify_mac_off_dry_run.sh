#!/usr/bin/env bash
set -Eeuo pipefail

# Run from any machine after VPS deployment. Mac can be powered off.
base_url="${CAREERPILOT_API_BASE_URL:?Set CAREERPILOT_API_BASE_URL}"
token="${CAREERPILOT_API_TOKEN:?Set CAREERPILOT_API_TOKEN}"
key="mac-off-verification-$(date -u +%Y-%m-%d)"
headers=(-H "Authorization: Bearer ${token}" -H 'Content-Type: application/json')

run_json="$(curl --fail --silent --show-error "${headers[@]}" -X POST "${base_url}/v1/runs/jobs" -d "{\"idempotency_key\":\"${key}\",\"trigger\":\"schedule\"}")"
printf '%s\n' "${run_json}" | grep -q '"state":"completed"' || {
  printf 'Scheduled dry-run did not complete: %s\n' "${run_json}" >&2
  exit 1
}
run_id="$(RUN_JSON="${run_json}" python3 -c 'import json, os; print(json.loads(os.environ["RUN_JSON"])["id"])')"
run_check="$(curl --fail --silent --show-error "${headers[@]}" "${base_url}/v1/runs/${run_id}")"
printf '%s\n' "${run_check}" | grep -q "${run_id}" || {
  printf 'Run receipt missing: %s\n' "${run_check}" >&2
  exit 1
}
dashboard="$(curl --fail --silent --show-error "${headers[@]}" "${base_url}/v1/dashboard")"
printf '%s\n' "${dashboard}" | grep -q "${run_id}" || {
  printf 'Dashboard lacks latest run activity: %s\n' "${dashboard}" >&2
  exit 1
}
printf 'PASS: VPS scheduled dry-run visible while Mac is offline\n'
