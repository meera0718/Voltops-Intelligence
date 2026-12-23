# VoltOps Observability Metrics Catalog

- `http_request_duration_seconds` — FastAPI route latency histogram (`X-Process-Time-Ms` emitted per response)
- `voltops_optimization_solve_seconds` — OR-Tools CP-SAT execution runtime & feasibility status distribution
- `voltops_simulation_events_total` — SimPy digital-twin chaos/recovery event count
- `voltops_ml_fallback_ratio` — Fraction of ML predictions routed to physics fallback (non-zero when `ev_energy_predictor` is quarantined)
- `pg_stat_activity` — PostgreSQL connection pool health via `/api/v1/health`
