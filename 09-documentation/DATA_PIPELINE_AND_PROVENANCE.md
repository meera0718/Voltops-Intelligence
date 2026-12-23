# VoltOps Intelligence: Data Acquisition, Provenance & Ingestion Guide

## 1. Architecture Overview

`Download → Raw files (05-database/data/raw/) → Schema inspection → Validation (05-database/data/staging/) → Transformation → PostgreSQL + PostGIS → Aggregates → FastAPI (/api/v1/*) → React TanStack Query Dashboards`

All raw dataset files are stored locally under `05-database/data/raw/` and excluded from Git via `.gitignore`. Dataset provenance manifests are stored under `05-database/data/manifests/` and mirrored into PostgreSQL (`datasets`, `dataset_versions`, `ingestion_runs`, `ingestion_errors`).

## 2. Data Source Labels

Every API response and dashboard card explicitly tags its provenance:
- `REAL HISTORICAL DATA`: Verified records from public research/government datasets with original historical timestamps preserved.
- `RECONSTRUCTED DATA`: Interval power (`kW`) and tariff costs (`INR`) derived mathematically from documented session duration, energy demand, and TNERC ToD tariff schedules.
- `SIMULATED DEMO DATA`: Demonstration depot electrical configuration caps (`650 kW` / `2500 kW`) or offline interactive fallback.
- `LIVE CONNECTED DATA`: Live OCPP / telematics streams (not active until hardware/APIs are connected).
- `DATA UNAVAILABLE`: Fields or datasets omitted by the source or requiring credentials (e.g., Kaggle EV battery capacities/SoC, live vehicle GPS, or unexecuted optimization runs).

## 3. Repeatable Commands

```powershell
# 1. Start PostgreSQL + PostGIS (port 5433) and Redis (port 6380)
docker compose up -d

# 2. Run Alembic database migrations
& "02-backend\.venv\Scripts\alembic.exe" -c "02-backend\alembic.ini" upgrade head

# 3. Download, inspect, validate, ingest, refresh aggregates, and verify
& "02-backend\.venv\Scripts\python.exe" "10-scripts\run_all_ingestion.py"

# 4. Run individual stages if needed
& "02-backend\.venv\Scripts\python.exe" "10-scripts\download_datasets.py"
& "02-backend\.venv\Scripts\python.exe" "10-scripts\inspect_datasets.py"
& "02-backend\.venv\Scripts\python.exe" "10-scripts\validate_datasets.py"
& "02-backend\.venv\Scripts\python.exe" "10-scripts\verify_database.py"

# 5. Start FastAPI backend (port 8000)
& "02-backend\.venv\Scripts\uvicorn.exe" app.main:app --app-dir 02-backend --port 8000

# 6. Start React frontend (port 5173)
cd 01-frontend
npm run dev
```

## 4. Kaggle API Configuration (Optional for Supplemental Dataset B)

`valakhorasani/electric-vehicle-charging-patterns` requires Kaggle authentication. Configure either:
- Environment variables `KAGGLE_USERNAME` and `KAGGLE_KEY`, or
- `~/.kaggle/kaggle.json` (`%USERPROFILE%\.kaggle\kaggle.json`)

Never commit Kaggle credentials to Git. Once configured, re-run `download_datasets.py` and `ingest_ev_patterns.py` to populate `vehicles` and `vehicle_battery_readings` (Graph C).

## 5. Known Limitations

1. **IEEE PES Charging Records (`ChargingRecords.csv`)**: Contains `UserID` and `ChargerID`, not fleet vehicle identifiers or 15-minute meter intervals. `avg_power_kw` and hourly intervals are explicitly reconstructed from `Duration` and `Demand`.
2. **Cainiao-AI LaDe (`delivery_jl.csv`)**: Contains real last-mile delivery coordinates and timestamps (published 2023), but lacks `payload_kg` and charging links. No fake links are created between delivery orders and EV charging sessions.
3. **TNERC Tariff Portal (`https://www.tnerc.tn.gov.in/`)**: Live portal returned an expired SSL certificate at inspection time; therefore, official LT-VII / HT-V ToD rates are ingested via a documented importable template flagged for manual verification.
4. **OpenStreetMap Chennai Extract (`chennai_ev_and_roads.json`)**: Public Overpass mirrors returned transient `502`/`504`/HTML errors during acquisition, so `download_datasets.py` automatically fell back to the official OpenStreetMap v0.6 REST API (`bbox=80.250,13.060,80.270,13.078`), yielding `30,501` elements and `1,062` Chennai road segments (`delivery_routes`), with `0` tagged `amenity=charging_station` nodes in that bbox. Regional Geofabrik extracts can also be placed in `05-database/data/raw/osm_geography/` and ingested via `ingest_geography.py`.
