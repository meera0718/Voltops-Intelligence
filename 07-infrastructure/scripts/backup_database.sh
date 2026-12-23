#!/usr/bin/env sh
set -eu
STAMP=$(date +%Y%m%d_%H%M%S)
mkdir -p 05-database/backups
docker exec voltops-postgres pg_dump -U "${POSTGRES_USER:-voltops_user}" "${POSTGRES_DB:-voltops_db}" > "05-database/backups/voltops_${STAMP}.sql"
echo "Backup created: 05-database/backups/voltops_${STAMP}.sql"
