# VoltOps Intelligence Deployment Guide

## 1. Local Full-Stack Development Startup
1. Configure `.env` from `.env.example` with strong local credentials and matching ports (`POSTGRES_PORT=5433`, `REDIS_PORT=6380` if ports 5432/6379 are occupied).
2. Start PostgreSQL (PostGIS) and Redis:
   ```powershell
   docker compose up -d postgres redis
   ```
3. Apply database migrations:
   ```powershell
   02-backend\.venv\Scripts\alembic.exe -c 02-backend\alembic.ini upgrade head
   ```
4. Seed an initial development administrator (credentials supplied via CLI/env, never hardcoded):
   ```powershell
   02-backend\.venv\Scripts\python.exe 10-scripts\utilities\seed_dev_admin.py --email dev-admin@voltops.io --role org_admin
   ```
5. Start FastAPI backend & Vite frontend:
   ```powershell
   02-backend\.venv\Scripts\uvicorn.exe app.main:app --app-dir 02-backend --host 0.0.0.0 --port 8000
   cd 01-frontend; npm run dev -- --host 0.0.0.0 --port 5173
   ```

## 2. Full Docker Compose Deployment
```powershell
docker compose config --quiet
docker compose -f docker-compose.yml -f 07-infrastructure/compose/docker-compose.prod.yml up -d --build
```
- **Postgres:** Compose service `postgres` (PostGIS `16-3.4`, persistent volume `voltops_pgdata`)
- **Redis:** Compose service `redis` (`7-alpine`, persistent volume `voltops_redisdata`)
- **Backend:** Compose service `backend` (`07-infrastructure/docker/backend/Dockerfile`, runs `alembic upgrade head` then `uvicorn`)
- **Frontend:** Compose service `frontend` (`07-infrastructure/docker/frontend/Dockerfile`, Nginx reverse-proxying `/api/` -> `backend:8000`)
