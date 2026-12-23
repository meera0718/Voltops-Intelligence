# ADR-0001: Modular Monolith Backend + Shared OR-Tools / SimPy / ML Architecture

- **Status:** Accepted
- **Date:** 2026-12-23
- **Context:** VoltOps Intelligence coordinates fleet dispatch, EV charging schedules, depot kW/kVA electrical constraints, time-of-day tariffs, discrete-event digital-twin simulation, and predictive ML models within one multi-tenant SaaS control plane.
- **Decision:** Keep `02-backend` as a clean layered modular monolith (`api/v1` -> `services` -> `repositories` -> PostgreSQL+PostGIS) directly invoking `03-optimization-engine`, `04-simulation-engine`, and `06-ml-engine` in-process (or via Celery workers) without splitting into premature microservices.
- **Consequences:** Single ACID transaction boundary for audit logs, optimization explanations, financial comparisons, and multi-tenant authorization; straightforward container packaging via `docker-compose.yml`.
