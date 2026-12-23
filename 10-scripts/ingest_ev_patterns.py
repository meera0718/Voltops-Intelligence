"""Ingest supplemental Kaggle EV Charging Patterns dataset when locally available.

If Kaggle authentication prevented downloading the file, records an explicit
auth_required ingestion_run without fabricating vehicle or battery rows.
"""
from __future__ import annotations

import csv
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.dialects.postgresql import insert as pg_insert

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "02-backend"))

from app.core.database import SessionLocal  # noqa: E402
from app.models import Vehicle, VehicleBatteryReading  # noqa: E402
from app.services.ingestion_common import (  # noqa: E402
    ensure_canonical_org_and_depots,
    finish_ingestion_run,
    get_or_create_dataset_and_version,
    start_ingestion_run,
)


def main() -> None:
    raw_dir = REPO_ROOT / "05-database" / "data" / "raw" / "ev_charging_patterns"
    csv_files = list(raw_dir.glob("*.csv"))
    zip_files = list(raw_dir.glob("*.zip"))

    if not csv_files and zip_files:
        with zipfile.ZipFile(zip_files[0], "r") as zf:
            zf.extractall(raw_dir)
        csv_files = list(raw_dir.glob("*.csv"))

    with SessionLocal() as db:
        ids = ensure_canonical_org_and_depots(db)
        org_id = ids["org_id"]
        depot_id = ids["DEPOT-US-PATTERNS"]

        if not csv_files:
            ds, dv = get_or_create_dataset_and_version(db, slug="ev_charging_patterns")
            run = start_ingestion_run(db, ds, dv, 0)
            finish_ingestion_run(
                db,
                run,
                accepted_count=0,
                rejected_count=0,
                errors=[],
                status="auth_required",
                error_summary=(
                    "Kaggle dataset not downloaded locally because KAGGLE_USERNAME/KAGGLE_KEY "
                    "or ~/.kaggle/kaggle.json is not configured. No fake vehicles fabricated."
                ),
            )
            db.commit()
            print("[ingest_ev_patterns] Skipped: Kaggle auth required (manifest & DB provenance recorded).")
            return

        csv_path = csv_files[0]
        with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            headers = reader.fieldnames or []
            rows = list(reader)

        ds, dv = get_or_create_dataset_and_version(
            db, slug="ev_charging_patterns", file_path=csv_path, row_count=len(rows), columns=headers
        )
        run = start_ingestion_run(db, ds, dv, len(rows))

        accepted = 0
        errors = []
        for idx, row in enumerate(rows, start=2):
            v_model = (row.get("Vehicle Model") or "").strip()
            user_id = (row.get("User ID") or "").strip()
            if not v_model or not user_id:
                errors.append(
                    {
                        "row_number": idx,
                        "source_identifier": user_id or str(idx),
                        "error_code": "MISSING_IDENTIFIER_OR_MODEL",
                        "error_message": "User ID or Vehicle Model column missing or blank",
                    }
                )
                continue
            try:
                cap = float(row.get("Battery Capacity (kWh)") or 0)
                start_soc = float(row.get("State of Charge (Start %)") or -1)
                end_soc = float(row.get("State of Charge (End %)") or -1)
                temp_c = float(row.get("Temperature (°C)") or 0) if (row.get("Temperature (°C)") or "").strip() else None
                recorded_ts = datetime.strptime(
                    (row.get("Charging End Time") or "").strip(), "%Y-%m-%d %H:%M:%S"
                ).replace(tzinfo=timezone.utc)
            except ValueError as exc:
                errors.append(
                    {
                        "row_number": idx,
                        "source_identifier": user_id,
                        "error_code": "INVALID_NUMERIC_OR_TIMESTAMP",
                        "error_message": str(exc),
                    }
                )
                continue

            if cap <= 0 or not (0 <= start_soc <= 100) or not (0 <= end_soc <= 100):
                errors.append(
                    {
                        "row_number": idx,
                        "source_identifier": user_id,
                        "error_code": "INVALID_BATTERY_OR_SOC",
                        "error_message": f"Invalid capacity={cap}, start_soc={start_soc}, end_soc={end_soc}",
                    }
                )
                continue

            code = f"EVP-{user_id.upper()}-{v_model[:12].upper().replace(' ', '-')}"
            stmt = (
                pg_insert(Vehicle)
                .values(
                    organization_id=org_id,
                    depot_id=depot_id,
                    code=code,
                    name=f"{v_model} ({user_id} - {row.get('Charging Station Location', 'US')})",
                    category="car",
                    battery_capacity_kwh=round(cap, 3),
                    efficiency_kwh_per_km=0.18,
                    max_charging_power_kw=50.0 if "DC" in (row.get("Charger Type") or "") else 11.0,
                    connector_type="CCS2" if "DC" in (row.get("Charger Type") or "") else "Type 2",
                    current_status="historical",
                    source_identifier_type="USER_SESSION_PROFILE",
                    source_dataset_id=ds.id,
                    source_record_id=user_id,
                    data_origin="REAL_HISTORICAL_DATA",
                )
                .on_conflict_do_nothing(index_elements=["organization_id", "code"])
                .returning(Vehicle.id)
            )
            res = db.execute(stmt).scalar_one_or_none()
            if res is not None:
                db.add(
                    VehicleBatteryReading(
                        organization_id=org_id,
                        vehicle_id=res,
                        recorded_at=recorded_ts,
                        soc_percent=round(end_soc, 2),
                        battery_capacity_kwh=round(cap, 3),
                        usable_energy_kwh=round(cap * end_soc / 100.0, 3),
                        temperature_c=round(temp_c, 2) if temp_c is not None else None,
                        data_origin="REAL_HISTORICAL_DATA",
                        source_dataset_id=ds.id,
                        source_record_id=user_id,
                    )
                )
                accepted += 1

        finish_ingestion_run(db, run, accepted_count=accepted, rejected_count=len(errors), errors=errors)
        db.commit()
        print(f"[ingest_ev_patterns] Completed: {accepted} historical user/EV battery profiles, {len(errors)} rejected.")


if __name__ == "__main__":
    main()
