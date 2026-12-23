# Machine Learning Pipeline (`06-ml-engine`)

Trained exclusively on verified historical datasets using leakage-free chronological 80/20 splits and compared against a `DummyRegressor(strategy="median")` baseline.

## Models & Registry Governance

| Model | Target | Features | Dataset & Split | Approval Gate |
|---|---|---|---|---|
| `ev_energy_predictor` | `energy_consumed_kwh` | distance, pack kWh, temp, vehicle age, start SoC | `ev_charging_patterns.csv` (932 train / 234 eval) | `REJECTED` if $R^2 \le 0$ (triggers physics fallback) |
| `charging_duration_predictor` | `duration_minutes` | energy kWh, start hour, weekday, AC/DC mode, charger type | IEEE `charging_sessions` (57,684 train / 14,421 eval) | `APPROVED` when $R^2 \ge 0.05$ & beats baseline MAE |
| `delivery_time_predictor` | `duration_minutes` | distance km, pickup hour/weekday, lat/lng | LaDe `delivery_orders` (24,332 train / 6,084 eval) | `APPROVED` when beats baseline MAE & $R^2 > 0$ |
| `hourly_demand_forecaster` | `total_energy_kwh` | `lag_1h`, `lag_24h`, `rolling_24h`, hour, weekday, weekend | `hourly_energy_aggregates` (6,992 train / 1,748 eval) | `APPROVED` when $R^2 \ge 0.25$ & beats baseline MAE |

## Safety Rule

When no `APPROVED` model exists in PostgreSQL `ml_models` (for example `ev_energy_predictor`), `voltops_ml.inference.predictor` explicitly sets `is_fallback: true`, documents `fallback_reason`, and returns `distance_km * efficiency_kwh_per_km` (or `energy / (power * 0.94)`).
