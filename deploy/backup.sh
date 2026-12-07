#!/usr/bin/env bash
set -Eeuo pipefail

repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${repo_dir}"
data_dir="${CAREERPILOT_DATA_DIR:-${repo_dir}/private_data/careerpilot}"
n8n_dir="${N8N_DATA_DIR:-${repo_dir}/private_data/n8n}"
backup_dir="${BACKUP_DIR:-${repo_dir}/private_data/backups}"
timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
archive="${backup_dir}/careerpilot-${timestamp}.tar.gz"
db_path="${data_dir}/careerpilot.db"
snapshot_path="${data_dir}/.careerpilot.backup.db"
staging_dir="$(mktemp -d)"
n8n_was_running=0

cleanup() {
  if [[ "${n8n_was_running}" == "1" ]]; then
    docker compose start n8n >/dev/null
  fi
  rm -rf "${staging_dir}"
}
trap cleanup EXIT

case "${data_dir}" in
  /|""|.) echo "Refusing unsafe CAREERPILOT_DATA_DIR" >&2; exit 2 ;;
esac
case "${n8n_dir}" in
  /|""|.) echo "Refusing unsafe N8N_DATA_DIR" >&2; exit 2 ;;
esac

mkdir -p "${data_dir}" "${n8n_dir}" "${backup_dir}"

# n8n uses SQLite by default. Stop it briefly so archive copy is consistent.
if docker compose ps --status running --services | grep -Fxq n8n; then
  n8n_was_running=1
  docker compose stop n8n >/dev/null
fi

if [[ -f "${db_path}" ]]; then
  # SQLite backup API produces a consistent snapshot while API remains online.
  docker compose exec -T api python -c \
    "import sqlite3; source=sqlite3.connect('/var/lib/careerpilot/careerpilot.db'); target=sqlite3.connect('/var/lib/careerpilot/.careerpilot.backup.db'); source.backup(target); target.close(); source.close()"
  mkdir -p "${staging_dir}/careerpilot"
  mv "${snapshot_path}" "${staging_dir}/careerpilot/careerpilot.db"
else
  echo "Database not initialized; archive will contain available n8n state only." >&2
fi

if [[ -d "${n8n_dir}" ]]; then
  cp -a "${n8n_dir}" "${staging_dir}/n8n"
fi
tar -czf "${archive}" -C "${staging_dir}" .
chmod 600 "${archive}"
echo "Created ${archive}"

