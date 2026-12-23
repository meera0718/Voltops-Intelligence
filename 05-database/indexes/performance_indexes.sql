-- Canonical PostgreSQL + PostGIS Performance & Provenance Index Catalog
-- Applied incrementally via Alembic migrations under 05-database/migrations/versions/

-- Charging Sessions & Interval Queries
CREATE INDEX IF NOT EXISTS ix_charging_sessions_start_time ON charging_sessions (start_time);
CREATE INDEX IF NOT EXISTS ix_charging_sessions_depot_start ON charging_sessions (depot_id, start_time);
CREATE INDEX IF NOT EXISTS ix_charging_sessions_org_status ON charging_sessions (organization_id, status);

-- Power & Meter Time-Series Readings
CREATE INDEX IF NOT EXISTS ix_power_readings_time ON charging_power_readings (reading_time);
CREATE INDEX IF NOT EXISTS ix_energy_meter_readings_depot_time ON energy_meter_readings (depot_id, reading_time);

-- Fleet & Delivery Geography (PostGIS GIST spatial indexes)
CREATE INDEX IF NOT EXISTS ix_depots_geom_gist ON depots USING GIST (geom);
CREATE INDEX IF NOT EXISTS ix_chargers_geom_gist ON chargers USING GIST (geom);
CREATE INDEX IF NOT EXISTS ix_delivery_routes_geom_gist ON delivery_routes USING GIST (route_geom);

-- Governance, Audits & Tariff Lookup
CREATE INDEX IF NOT EXISTS ix_audit_logs_org_created ON audit_logs (organization_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_energy_tariffs_org_status ON energy_tariffs (organization_id, approval_status);
CREATE INDEX IF NOT EXISTS ix_report_history_org_created ON report_history (organization_id, created_at DESC);
