# VoltOps Intelligence — System & Database Architecture

## High-Level System Architecture

```mermaid
flowchart LR
    UI["01-frontend (React + Vite + ECharts + MapLibre)"] -->|REST JWT + WS| API["02-backend (FastAPI Modular Monolith)"]
    API --> PG["05-database (PostgreSQL 16 + PostGIS 3.4, 40 Tables)"]
    API --> RD["Redis 7 (Broker / Cache)"]
    API --> OPT["03-optimization-engine (OR-Tools CP-SAT)"]
    API --> SIM["04-simulation-engine (SimPy Digital Twin + Chaos)"]
    API --> ML["06-ml-engine (XGBoost / Scikit-Learn + Joblib)"]
    ML -->|Approved Model or Physics Fallback| OPT
    SIM -->|Chaos Triggered Re-Optimization| OPT
    DATA["10-scripts Ingestion Pipeline"] --> PG
```

## Core Architectural Invariants

1. **One Canonical Database (`05-database/`):** 40 PostgreSQL + PostGIS tables store provenance (`datasets`, `ingestion_runs`, `ingestion_errors`), tenancy/identity (`organizations`, `users`, `refresh_tokens`, `audit_logs`, `notifications`), depots (`depots`, `depot_electrical_configs`), fleet (`vehicles`, `vehicle_telemetry`, `vehicle_battery_readings`, `vehicle_status_history`), logistics (`delivery_orders`, `delivery_events`, `vehicle_assignments`, `delivery_routes`), charging (`chargers`, `charging_sessions`, `charging_power_readings`, `charger_status_history`), energy/tariffs (`energy_meter_readings`, `energy_tariffs`, `tariff_periods`, `energy_cost_records`), optimization (`optimization_*`), simulation (`simulation_runs`, `simulation_events`), ML (`ml_models`, `ml_predictions`), and pre-aggregated analytics (`*_aggregates`).
2. **Strict Data Origin Tagging:** Records carry `REAL_HISTORICAL_DATA`, `RECONSTRUCTED_DATA`, `SIMULATED_DEMO_DATA`, `PRODUCTION_API`, `OPTIMIZATION_OUTPUT`, or `DATA_UNAVAILABLE`.
3. **Regional Isolation:** China (`CN-JL`), India (`IN-TN-CHN`), Korea (`KR-CHARGING`), and US (`US-PATTERNS`) datasets occupy distinct depots and cannot be cross-dispatched.
4. **Authoritative Deterministic Constraints:** ML predictions provide trip energy estimates (`OrderInput.predicted_energy_kwh`), while OR-Tools CP-SAT enforces hard battery reserve, charger non-overlap, and depot `kW`/`kVA` limits.
