#!/usr/bin/env bash
set -Eeuo pipefail

if [[ "${1:-}" != "--yes" || -z "${2:-}" ]]; then
  echo "Usage: $0 --yes BACKUP_DB" >&2
  echo "Stops API and replaces its SQLite database. Keep backup before restore." >&2
  exit 2
fi

repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${repo_dir}"
data_dir="${CAREERPILOT_DATA_DIR:-${repo_dir}/private_data/careerpilot}"
source_db="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
target_db="${data_dir}/careerpilot.db"
timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
pre_restore="${data_dir}/careerpilot.db.pre-restore-${timestamp}"

[[ -f "${source_db}" ]] || { echo "Backup database not found: ${source_db}" >&2; exit 1; }
case "${data_dir}" in
  /|""|.) echo "Refusing unsafe CAREERPILOT_DATA_DIR" >&2; exit 2 ;;
esac
mkdir -p "${data_dir}"

if [[ -f "${target_db}" ]]; then
  cp -p "${target_db}" "${pre_restore}"
fi

docker compose stop api
cp -p "${source_db}" "${target_db}"
rm -f "${target_db}-wal" "${target_db}-shm"
docker compose up -d api

echo "Restored ${source_db} to ${target_db}"
if [[ -f "${pre_restore}" ]]; then
  echo "Previous database retained at ${pre_restore}"
fi

