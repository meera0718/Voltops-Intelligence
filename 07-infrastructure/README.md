# 07-infrastructure

Containerization, reverse proxy, monitoring, security, and operational scripts for VoltOps Intelligence.

## Components

- `docker/backend/Dockerfile` — Python 3.13 multi-module image running Alembic migrations + FastAPI Uvicorn (`02-backend`, `03-optimization-engine`, `04-simulation-engine`, `06-ml-engine`)
- `docker/frontend/Dockerfile` — Node 22 Vite build + Nginx runtime
- `nginx/nginx.conf` — SPA fallback + `/api/` reverse proxy & WebSocket upgrade
- `monitoring/prometheus.yml` — Health endpoint scrape targets
- `security/security-checklist.md` — Secrets, JWT, RBAC, and tenant isolation standards
- `scripts/` — Shell health check and `pg_dump` backup helpers

## Docker Compose Commands

```powershell
docker compose config -q
docker compose up -d postgres redis
docker compose up --build
```
