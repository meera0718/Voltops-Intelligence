# 05-database

Database architecture, migrations, schema specifications, seeds, indexes, and diagrams for VoltOps Intelligence.

## Foundation

- PostgreSQL with PostGIS geospatial extension
- SQLAlchemy ORM and Alembic schema migrations

## Design Targets

- Multi-organization tenancy and multiple depots per organization
- Mixed EV categories, historical fleet records, charging sessions, and tariff periods
- Optimization run inputs/results and simulation histories

## Status

Directory structure established. Production database tables and migrations are not yet created.
