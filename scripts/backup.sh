#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"
BACKUP_ROOT="${BACKUP_ROOT:-/var/backups/blog}"
DB_NAME="${DB_NAME:-blog}"
SOURCE_FILE="${SOURCE_FILE:-}"

ARGS=(
  --backup-root "${BACKUP_ROOT}"
  --db-name "${DB_NAME}"
)

if [[ -n "${SOURCE_FILE}" ]]; then
  ARGS+=(--source-file "${SOURCE_FILE}")
fi

exec "${PYTHON_BIN}" "${SCRIPT_DIR}/backup_runtime.py" "${ARGS[@]}" "$@"
