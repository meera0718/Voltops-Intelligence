# 05-database

Database architecture, migrations, schema specifications, seeds, indexes, and diagrams for VoltOps Intelligence.

## Foundation

- PostgreSQL with PostGIS geospatial extension
- SQLAlchemy ORM and Alembic schema migrations

## Design Targets

- Multi-organization tenancy and multiple depots per organization
- Mixed EV categories, historical fleet records, charging sessions, and tariff periods
- Optimization run inputs/results and simulation histories

## Status & Data Pipeline

Normalized 32-table PostgreSQL + PostGIS schema is deployed via Alembic (`05-database/migrations/versions/fd7b394a383d_initial_voltops_schema.py`), populated with real-world public datasets via idempotent scripts in `10-scripts/`.

### Directory Layout

- `data/raw/` — Gitignored untouched raw source downloads (`ieee_ev_charging/`, `delivery_logistics/`, `osm_geography/`, `tnerc_tariffs/`)
- `data/staging/` — Gitignored validation reports (`validation_report.json`)
- `data/manifests/` — Tracked provenance metadata JSON files per dataset
- `migrations/` — Alembic migration environment and version scripts

### Repeatable Pipeline Commands

```powershell
# 1. Start PostGIS + Redis containers
docker compose up -d

# 2. Apply schema migrations
& "02-backend\.venv\Scripts\alembic.exe" -c "02-backend\alembic.ini" upgrade head

# 3. Run full Download -> Inspect -> Validate -> Ingest -> Verify pipeline
& "02-backend\.venv\Scripts\python.exe" "10-scripts\run_all_ingestion.py"
```

See [DATA_PIPELINE_AND_PROVENANCE.md](../09-documentation/DATA_PIPELINE_AND_PROVENANCE.md) for dataset licenses, Kaggle API setup, TNERC tariff notes, and database table documentation.
