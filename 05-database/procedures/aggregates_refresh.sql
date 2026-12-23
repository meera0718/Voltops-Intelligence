-- Analytical Aggregate Verification Query / Refresh Template
-- Canonical aggregate tables (hourly_energy_aggregates, daily_energy_aggregates) are populated
-- idempotently from charging_sessions via app.services.ingestion_common.refresh_operational_aggregates.

SELECT
    o.code AS organization_code,
    COUNT(DISTINCT d.id) AS depot_count,
    COUNT(DISTINCT cs.id) AS charging_session_count,
    COALESCE(ROUND(SUM(cs.energy_demand_kwh)::numeric, 2), 0) AS total_session_energy_kwh,
    COALESCE(ROUND(SUM(ec.total_cost_amount)::numeric, 2), 0) AS reconstructed_total_cost
FROM organizations o
LEFT JOIN depots d ON d.organization_id = o.id
LEFT JOIN charging_sessions cs ON cs.organization_id = o.id
LEFT JOIN energy_cost_records ec ON ec.organization_id = o.id
GROUP BY o.code
ORDER BY o.code;
