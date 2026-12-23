# 06-ml-engine (`voltops_ml`)

Machine Learning training, evaluation, model registry, drift monitoring, and inference pipeline for VoltOps Intelligence.

## Supported Models

| Model Name | Dataset | Split Strategy | Fallback Behavior |
|---|---|---|---|
| `ev_energy_predictor` | `ev_charging_patterns.csv` | Chronological 80/20 | Physics (`distance * efficiency_kwh_per_km`) |
| `charging_duration_predictor` | `charging_sessions` (IEEE PES) | Chronological 80/20 | Energy / effective power formula |
| `delivery_time_predictor` | `delivery_orders` (LaDe Jilin) | Chronological 80/20 | 26 km/h urban speed fallback |
| `hourly_demand_forecaster` | `hourly_energy_aggregates` | Chronological 80/20 + lags | Historical profile average |

Models are only marked `APPROVED` in PostgreSQL `ml_models` when they outperform a `DummyRegressor` median baseline and clear evaluation thresholds.

## Run Training & Unit Tests

```powershell
& "02-backend\.venv\Scripts\pytest.exe" "06-ml-engine\tests\test_ml_unit.py" -v
& "02-backend\.venv\Scripts\python.exe" "10-scripts\ml\train_all_models.py"
```
