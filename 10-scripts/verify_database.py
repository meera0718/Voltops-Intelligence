"""Verify database population, data quality constraints, and aggregate consistency."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from sqlalchemy import text

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "02-backend"))

from app.core.database import SessionLocal  # noqa: E402


def main() -> None:
    tables = [
        "datasets",
        "dataset_versions",
        "ingestion_runs",
        "ingestion_errors",
        "organizations",
        "depots",
        "depot_electrical_configs",
        "energy_tariffs",
        "tariff_periods",
        "chargers",
        "charging_sessions",
        "charging_power_readings",
        "energy_cost_records",
        "delivery_orders",
        "delivery_routes",
        "vehicles",
        "vehicle_battery_readings",
        "hourly_energy_aggregates",
        "daily_energy_aggregates",
        "depot_performance_aggregates",
    ]
    counts: dict[str, int] = {}
    with SessionLocal() as db:
        for t in tables:
            counts[t] = int(db.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar_one())

        neg_energy = int(
            db.execute(text("SELECT COUNT(*) FROM charging_sessions WHERE energy_demand_kwh <= 0")).scalar_one()
        )
        bad_dur = int(
            db.execute(text("SELECT COUNT(*) FROM charging_sessions WHERE duration_minutes <= 0")).scalar_one()
        )
        raw_sum = float(
            db.execute(text("SELECT COALESCE(SUM(energy_demand_kwh), 0) FROM charging_sessions")).scalar_one()
        )
        daily_sum = float(
            db.execute(text("SELECT COALESCE(SUM(total_energy_kwh), 0) FROM daily_energy_aggregates")).scalar_one()
        )
        hourly_sum = float(
            db.execute(text("SELECT COALESCE(SUM(total_energy_kwh), 0) FROM hourly_energy_aggregates")).scalar_one()
        )

    summary = {
        "table_counts": counts,
        "quality_checks": {
            "non_positive_energy_rows": neg_energy,
            "non_positive_duration_rows": bad_dur,
            "sessions_total_energy_kwh": round(raw_sum, 3),
            "daily_aggregates_total_energy_kwh": round(daily_sum, 3),
            "hourly_aggregates_total_energy_kwh": round(hourly_sum, 3),
            "daily_vs_sessions_diff_kwh": round(abs(raw_sum - daily_sum), 4),
            "hourly_vs_sessions_diff_kwh": round(abs(raw_sum - hourly_sum), 4),
        },
    }
    print(json.dumps(summary, indent=2))
    assert neg_energy == 0, "Found non-positive energy rows in charging_sessions"
    assert bad_dur == 0, "Found non-positive duration rows in charging_sessions"
    assert abs(raw_sum - daily_sum) < 1.0, "Daily energy aggregate mismatch!"
    assert abs(raw_sum - hourly_sum) < 5.0, "Hourly energy aggregate mismatch!"


if __name__ == "__main__":
    main()
