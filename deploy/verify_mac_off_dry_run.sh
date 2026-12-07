#!/usr/bin/env bash
set -Eeuo pipefail

# Run this from any machine after VPS deployment. VPS must be reachable.
# Mac can be powered off; this script talks only to VPS API.
base_url="${CAREERPILOT_API_BASE_URL:?Set CAREERPILOT_API_BASE_URL, e.g. http://127.0.0.1:8000}"
token="${CAREERPILOT_API_TOKEN:?Set CAREERPILOT_API_TOKEN}"
key="mac-off-verification-$(date -u +%Y-%m-%d)"
headers=(-H "Authorization: Bearer ${token}" -H 'Content-Type: application/json')

run_json="$(curl --fail --silent --show-error "${headers[@]}" -X POST "${base_url}/v1/runs/jobs" -d "{\"idempotency_key\":\"${key}\",\"trigger\":\"schedule\"}")"
printf '%s\n' "${run_json}" | grep -q '"state":"completed"' || {
  printf 'Scheduled dry-run did not complete: %s\n' "${run_json}" >&2
  exit 1
}

dashboard="$(curl --fail --silent --show-error "${headers[@]}" "${base_url}/v1/dashboard")"
printf '%s\n' "${dashboard}" | grep -q 'mac-off-verification' || {
  printf 'Dashboard lacks mac-off verification activity: %s\n' "${dashboard}" >&2
  exit 1
}
printf 'PASS: VPS scheduled dry-run visible while Mac is offline\n'
