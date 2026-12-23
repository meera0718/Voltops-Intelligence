# VoltOps Intelligence

Enterprise EV Fleet and Depot Energy Optimization SaaS Platform.

## Overview

VoltOps Intelligence is an enterprise software platform designed to jointly optimize electric vehicle (EV) fleet dispatch, delivery operations, charging schedules, depot electrical power limits, and electricity tariff costs.

> **Current Status:** Phase 1 Frontend (`01-frontend/`), PostgreSQL + PostGIS schema (`05-database/`), repeatable real-world dataset ingestion pipeline (`10-scripts/`), and database-backed FastAPI analytics API (`02-backend/`) are active and verified. OR-Tools CP-SAT optimization (`03-optimization-engine/`), SimPy simulation (`04-simulation-engine/`), and ML pipelines (`06-ml-engine/`) remain staged next.

## Quickstart (Database, Backend API & Frontend)

```powershell
# 1. Start PostGIS (port 5433) and Redis (port 6380)
docker compose up -d

# 2. Apply migrations & run idempotent dataset ingestion
& "02-backend\.venv\Scripts\alembic.exe" -c "02-backend\alembic.ini" upgrade head
& "02-backend\.venv\Scripts\python.exe" "10-scripts\run_all_ingestion.py"

# 3. Start FastAPI backend (http://localhost:8000)
& "02-backend\.venv\Scripts\uvicorn.exe" app.main:app --app-dir 02-backend --host 0.0.0.0 --port 8000

# 4. Start React frontend (http://localhost:5173)
Push-Location "01-frontend"; npm run dev -- --port 5173 --strictPort
```

## Repository Structure

The repository is organized as a single monorepo with 10 clearly separated top-level modules:

| Directory | Responsibility |
| --- | --- |
| `01-frontend/` | User-facing React + TypeScript web application (dashboards, fleet, dispatch, depot maps, energy analytics). |
| `02-backend/` | FastAPI application backend, REST/WebSocket APIs, multi-tenant domain services, and Celery task orchestration. |
| `03-optimization-engine/` | Core OR-Tools CP-SAT mathematical models, physical/operational constraints, objectives, validators, and explainability. |
| `04-simulation-engine/` | SimPy-based EV fleet and charging depot digital twin for scenario testing and disruption recovery. |
| `05-database/` | PostgreSQL + PostGIS database architecture, Alembic migrations, schema specs, seeds, indexes, and ERDs. |
| `06-ml-engine/` | Predictive ML pipelines (energy consumption, travel time, demand & charging forecasting). ML informs inputs and never overrides physical feasibility constraints. |
| `07-infrastructure/` | Dockerfiles, Compose overrides, Nginx reverse proxy, environment configs, and observability/deployment setup. |
| `08-testing/` | System-wide test strategy, scenario suites (battery infeasibility, charger failure, depot power caps, rush orders), and E2E/performance/security tests. |
| `09-documentation/` | Central source of truth for product specs, architecture, mathematical formulations, API contracts, UX, and ADRs. |
| `10-scripts/` | Reusable setup, database, development, testing, deployment, and maintenance scripts. |

## Technology Stack

- **Frontend:** React, TypeScript, Vite, Tailwind CSS, shadcn/ui, React Router, TanStack Query, Zustand, React Hook Form, Zod, Axios, MapLibre GL JS, Apache ECharts, Lucide React
- **Backend:** Python 3.13, FastAPI, Pydantic, SQLAlchemy, Alembic, psycopg, Redis, Celery, WebSockets, Uvicorn
- **Optimization:** Google OR-Tools (CP-SAT), NumPy, Pandas
- **Simulation:** SimPy, NumPy, Pandas
- **ML Engine:** Scikit-learn, XGBoost, Pandas, NumPy
- **Database:** PostgreSQL + PostGIS
- **Infrastructure:** Docker, Docker Compose, Nginx

## Local Development Prerequisites

- **Python:** 3.12 or 3.13
- **Node.js & npm:** Node.js LTS (v24.x) and npm
- **Git:** 2.x+
- **Docker & Docker Compose:** Docker Desktop (for local PostgreSQL+PostGIS and Redis containers)
- **PostgreSQL + PostGIS:** Local install or Dockerized PostGIS instance

## Planned Architecture

1. **Modular Monolith Backend (`02-backend/`)** coordinating APIs, tenant isolation, persistence, and async workers.
2. **Dedicated Optimization & Simulation Engines (`03-optimization-engine/`, `04-simulation-engine/`)** invoked cleanly via well-defined Python interfaces without premature microservices.
3. **PostgreSQL + PostGIS (`05-database/`)** as the spatial and transactional system of record.
4. **React SPA (`01-frontend/`)** consuming versioned `/api/v1` endpoints and WebSocket telemetry streams.

## Git Branching Strategy

- `main`: Production-ready, protected branch.
- `develop`: Integration branch for verified module work.
- `feature/*`: Short-lived feature branches created from `develop` as each module enters active implementation.

## Development Rules

- Keep the 10 top-level directories separated by responsibility within this single Git repository.
- Never commit `.env` files, credentials, or production data.
- ML predictions must never bypass hard physical, battery, or depot electrical feasibility constraints in `03-optimization-engine/`.
- Avoid premature microservices or Kubernetes complexity until warranted by operational scale.
