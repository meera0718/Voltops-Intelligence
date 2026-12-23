# VoltOps Intelligence Core Entity-Relationship Diagram

```mermaid
erDiagram
    ORGANIZATIONS ||--o{ USERS : "employs"
    ORGANIZATIONS ||--o{ DEPOTS : "operates"
    ORGANIZATIONS ||--o{ VEHICLES : "owns"
    ORGANIZATIONS ||--o{ ENERGY_TARIFFS : "configures"
    ORGANIZATIONS ||--o{ AUDIT_LOGS : "records"
    ORGANIZATIONS ||--o{ REPORT_HISTORY : "exports"

    DEPOTS ||--o{ DEPOT_ELECTRICAL_CONFIGS : "constrained_by"
    DEPOTS ||--o{ CHARGERS : "houses"
    DEPOTS ||--o{ DELIVERY_ORDERS : "dispatches"

    CHARGERS ||--o{ CHARGING_SESSIONS : "serves"
    VEHICLES ||--o{ VEHICLE_BATTERY_READINGS : "reports"
    VEHICLES ||--o{ OPTIMIZATION_ASSIGNMENTS : "assigned_to"
    OPTIMIZATION_RUNS ||--o{ OPTIMIZATION_METRICS : "measures"
    OPTIMIZATION_RUNS ||--o{ OPTIMIZATION_EXPLANATIONS : "explains"
    SIMULATION_RUNS ||--o{ SIMULATION_EVENTS : "emits"
    ENERGY_TARIFFS ||--o{ TARIFF_PERIODS : "defines"
    ML_MODELS ||--o{ ML_PREDICTIONS : "logs"
```
