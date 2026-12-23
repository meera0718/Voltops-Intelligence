# VoltOps Intelligence Database Architecture

```mermaid
flowchart TD
    RAW["Public Datasets (IEEE, LaDe, EV Patterns, OSM, TNERC)"] --> PIPE["10-scripts Ingestion Pipeline"]
    PIPE --> PROV["datasets, dataset_versions, ingestion_runs, ingestion_errors"]
    PIPE --> CORE["organizations, depots, vehicles, delivery_orders, chargers, charging_sessions"]
    CORE --> COST["energy_tariffs, tariff_periods, energy_cost_records"]
    CORE --> AGG["hourly_energy_aggregates, daily_energy_aggregates"]
    CORE --> OPT["optimization_runs, optimization_assignments, optimization_charging_schedules, optimization_explanations"]
    CORE --> SIM["simulation_runs, simulation_events"]
    CORE --> ML["ml_models, ml_predictions"]
    CORE --> GOV["users, refresh_tokens, audit_logs, notifications, report_history"]
```
