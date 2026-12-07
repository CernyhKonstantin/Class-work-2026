#!/usr/bin/env bash
set -euo pipefail

TIMESTAMP=$(date -u +"%Y%m%dT%H%M%SZ")
BACKUP_DIR="${BACKUP_DIR:-./backups}"
mkdir -p "${BACKUP_DIR}"

echo "[INFO] Starting PostgreSQL backup at ${TIMESTAMP}..."
PGPASSWORD="${POSTGRES_PASSWORD:-change_me_in_prod}" pg_dump   -h "${POSTGRES_HOST:-localhost}"   -p "${POSTGRES_PORT:-5432}"   -U "${POSTGRES_USER:-lms_admin}"   -Fc "${POSTGRES_DB:-cloud_lms}"   -f "${BACKUP_DIR}/cloud_lms_${TIMESTAMP}.dump"

echo "[INFO] Backup completed: ${BACKUP_DIR}/cloud_lms_${TIMESTAMP}.dump"
