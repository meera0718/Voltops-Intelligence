#!/usr/bin/env sh
set -eu
curl -fsS http://localhost:8000/api/v1/health >/dev/null
echo "VoltOps backend health check OK"
