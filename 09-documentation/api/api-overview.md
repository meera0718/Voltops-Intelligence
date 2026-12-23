# VoltOps Intelligence REST & WebSocket API Overview

Base URL: `/api/v1` (OpenAPI interactive docs at `/docs`).

## Endpoint Groups

- **System:** `GET /api/v1/health`
- **Authentication:** `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me`
- **Fleet & Orders:** `GET/POST /vehicles`, `GET/PATCH /vehicles/{id}`, `/telemetry`, `/battery`, `GET/POST /orders`, `GET/PATCH /orders/{id}`, `GET/POST /dispatch/assignments`
- **Depots & Charging:** `GET /depots`, `/{id}`, `/{id}/chargers`, `GET /charging/{sessions,sessions/{id},schedule,power}`
- **Energy & Tariff Governance:** `GET /energy/consumption{/hourly,/daily}`, `/energy/vehicle-inventory`, `GET/POST /energy/tariffs`, `POST /energy/tariffs/{id}/document`, `POST /energy/tariffs/{id}/approve`
- **Optimization:** `POST /optimization/run`, `GET /optimization/runs`, `GET /optimization/runs/{id}`, `/explanations`, `POST /optimization/runs/{id}/validate`
- **Simulation & Chaos Mode:** `POST /simulation/run`, `GET /simulation/runs`, `GET /simulation/runs/{id}`, `POST /simulation/runs/{id}/{pause,resume,reset}`
- **Machine Learning:** `POST /ml/predict/{energy,charging-duration,delivery-time}`, `POST /ml/train`, `GET /ml/models`, `/{id}`, `/{id}/metrics`
- **Dashboards & Datasets:** `GET /dashboard/{overview,fleet-operations,depot-energy,optimization-roi}`, `GET /analytics/*`, `GET /datasets*`, `POST /datasets/ingest`
- **WebSocket:** `WS /api/v1/ws/organizations/{organization_id}?token=<JWT>`
