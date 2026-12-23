"""Ingest primary IEEE PES EV charging transactions dataset (ChargingRecords.csv).

- Validates timestamps, durations, energy demand, identifiers, and duplicates.
- Stores rejected rows with explicit reasons in ingestion_errors.
- Loads chargers and charging_sessions preserving original historical dates (2021-2022).
- Reconstructs hourly charging_power_readings and applies TNERC ToD tariff periods
  to create energy_cost_records (explicitly tagged RECONSTRUCTED_DATA).
- Refreshes hourly_energy_aggregates, daily_energy_aggregates, and depot_performance_aggregates.
"""
from __future__ import annotations

import csv
import sys
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "02-backend"))

from app.core.database import SessionLocal  # noqa: E402
from app.models import (  # noqa: E402
    Charger,
    ChargingPowerReading,
    ChargingSession,
    EnergyCostRecord,
    EnergyTariff,
    TariffPeriod,
)
from app.services.ingestion_common import (  # noqa: E402
    ensure_canonical_org_and_depots,
    finish_ingestion_run,
    get_or_create_dataset_and_version,
    refresh_energy_aggregates,
    start_ingestion_run,
)


def resolve_tariff_period(hour: int, periods: list[TariffPeriod]) -> TariffPeriod | None:
    for p in periods:
        if p.start_hour < p.end_hour:
            if p.start_hour <= hour < p.end_hour:
                return p
        else:
            if hour >= p.start_hour or hour < p.end_hour:
                return p
    return periods[0] if periods else None


def main() -> None:
    raw_file = REPO_ROOT / "05-database" / "data" / "raw" / "ieee_ev_charging" / "ChargingRecords.csv"
    if not raw_file.exists():
        raise FileNotFoundError(f"Missing IEEE CSV: {raw_file}")

    with raw_file.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        raw_rows = list(reader)

    with SessionLocal() as db:
        ids = ensure_canonical_org_and_depots(db)
        org_id = ids["org_id"]
        ieee_depot_id = ids["DEPOT-IEEE-HIST"]

        ds, dv = get_or_create_dataset_and_version(
            db, slug="ieee_ev_charging", file_path=raw_file, row_count=len(raw_rows), columns=headers
        )
        run = start_ingestion_run(db, ds, dv, len(raw_rows))

        # Fetch active TNERC ToD tariff for reconstructed cost attribution
        tariff = db.scalar(
            select(EnergyTariff).where(
                EnergyTariff.organization_id == org_id, EnergyTariff.code == "TNERC-LT-VII-EV"
            )
        )
        periods = (
            list(db.scalars(select(TariffPeriod).where(TariffPeriod.tariff_id == tariff.id)))
            if tariff
            else []
        )

        # First pass: validate rows and collect unique chargers
        seen_keys: set[tuple[str, str, str, str]] = set()
        charger_meta: dict[str, dict] = {}
        valid_sessions: list[dict] = []
        errors: list[dict] = []

        for idx, row in enumerate(raw_rows, start=2):
            uid = (row.get("UserID") or "").strip()
            cid = (row.get("ChargerID") or "").strip()
            sday = (row.get("StartDay") or "").strip()
            stime = (row.get("StartTime") or "").strip()
            eday = (row.get("EndDay") or "").strip()
            etime = (row.get("EndTime") or "").strip()

            if not uid or not cid:
                errors.append(
                    {
                        "row_number": idx,
                        "source_identifier": f"{uid}:{cid}",
                        "error_code": "MISSING_IDENTIFIER",
                        "error_message": "Missing UserID or ChargerID",
                        "raw_payload": row,
                    }
                )
                continue

            try:
                start_dt = datetime.strptime(f"{sday} {stime}", "%Y-%m-%d %H:%M:%S").replace(
                    tzinfo=timezone.utc
                )
                end_dt = datetime.strptime(f"{eday} {etime}", "%Y-%m-%d %H:%M:%S").replace(
                    tzinfo=timezone.utc
                )
            except ValueError:
                errors.append(
                    {
                        "row_number": idx,
                        "source_identifier": f"{uid}:{cid}",
                        "error_code": "INVALID_TIMESTAMP",
                        "error_message": "Invalid StartDay/StartTime or EndDay/EndTime",
                        "raw_payload": row,
                    }
                )
                continue

            if end_dt <= start_dt:
                errors.append(
                    {
                        "row_number": idx,
                        "source_identifier": f"{uid}:{cid}",
                        "error_code": "INVALID_TIME_ORDER",
                        "error_message": f"end_time {end_dt.isoformat()} <= start_time {start_dt.isoformat()}",
                        "raw_payload": row,
                    }
                )
                continue

            try:
                dur = float(row.get("Duration") or "")
                demand = float(row.get("Demand") or "")
            except ValueError:
                errors.append(
                    {
                        "row_number": idx,
                        "source_identifier": f"{uid}:{cid}",
                        "error_code": "INVALID_NUMERIC",
                        "error_message": "Non-numeric Duration or Demand",
                        "raw_payload": row,
                    }
                )
                continue

            if dur <= 0 or dur > 2880:
                errors.append(
                    {
                        "row_number": idx,
                        "source_identifier": f"{uid}:{cid}",
                        "error_code": "IMPOSSIBLE_DURATION",
                        "error_message": f"Duration {dur} min outside (0, 2880]",
                        "raw_payload": row,
                    }
                )
                continue

            if demand <= 0 or demand > 500:
                errors.append(
                    {
                        "row_number": idx,
                        "source_identifier": f"{uid}:{cid}",
                        "error_code": "NEGATIVE_OR_EXCESS_ENERGY",
                        "error_message": f"Energy demand {demand} kWh outside (0, 500]",
                        "raw_payload": row,
                    }
                )
                continue

            dedup_key = (uid, cid, start_dt.isoformat(), end_dt.isoformat())
            if dedup_key in seen_keys:
                errors.append(
                    {
                        "row_number": idx,
                        "source_identifier": f"{uid}:{cid}:{start_dt.isoformat()}",
                        "error_code": "DUPLICATE_SESSION",
                        "error_message": "Duplicate session in source CSV",
                        "raw_payload": row,
                    }
                )
                continue
            seen_keys.add(dedup_key)

            ctype_raw = (row.get("ChargerType") or "0").strip()
            ac_dc = "DC" if ctype_raw == "1" else "AC"
            charging_type = "DC Fast (Type 1)" if ctype_raw == "1" else "AC Standard (Type 0)"
            ext_charger_id = f"IEEE-CHG-{cid}"

            if ext_charger_id not in charger_meta:
                charger_meta[ext_charger_id] = {
                    "organization_id": org_id,
                    "depot_id": ieee_depot_id,
                    "external_charger_id": ext_charger_id,
                    "charger_company": f"Company {(row.get('ChargerCompany') or '').strip()}",
                    "location_category": (row.get("Location") or "unknown").strip(),
                    "charger_type": charging_type,
                    "ac_dc_mode": ac_dc,
                    "max_power_kw": 50.0 if ac_dc == "DC" else 7.4,
                    "connector_type": "CCS/CHAdeMO" if ac_dc == "DC" else "AC Type-2",
                    "status": "historical",
                    "source_dataset_id": ds.id,
                    "source_record_id": cid,
                    "data_origin": "REAL_HISTORICAL_DATA",
                }

            avg_power_kw = round(demand / (dur / 60.0), 3)
            ext_session_id = f"IEEE-SES-{uid}-{cid}-{start_dt.strftime('%Y%m%d%H%M%S')}-{end_dt.strftime('%Y%m%d%H%M%S')}"
            valid_sessions.append(
                {
                    "row_number": idx,
                    "ext_charger_id": ext_charger_id,
                    "external_session_id": ext_session_id,
                    "external_user_id": f"IEEE-USR-{uid}",
                    "start_time": start_dt,
                    "end_time": end_dt,
                    "duration_minutes": dur,
                    "energy_demand_kwh": demand,
                    "avg_power_kw": avg_power_kw,
                    "charging_type": charging_type,
                }
            )

        # Upsert chargers
        charger_list = list(charger_meta.values())
        for i in range(0, len(charger_list), 1000):
            db.execute(
                pg_insert(Charger)
                .values(charger_list[i : i + 1000])
                .on_conflict_do_nothing(
                    index_elements=["organization_id", "external_charger_id", "source_dataset_id"]
                )
            )
        db.flush()

        charger_id_map = {
            c.external_charger_id: c.id
            for c in db.scalars(
                select(Charger).where(
                    Charger.organization_id == org_id, Charger.source_dataset_id == ds.id
                )
            )
        }

        # Check already-ingested external_session_ids for fast idempotency
        existing_ext_ids = set(
            db.scalars(
                select(ChargingSession.external_session_id).where(
                    ChargingSession.source_dataset_id == ds.id
                )
            )
        )

        new_session_rows: list[dict] = []
        power_reading_rows: list[dict] = []
        cost_rows: list[dict] = []

        for s in valid_sessions:
            if s["external_session_id"] in existing_ext_ids:
                continue
            existing_ext_ids.add(s["external_session_id"])
            sid = uuid.uuid4()
            cid = charger_id_map[s["ext_charger_id"]]
            new_session_rows.append(
                {
                    "id": sid,
                    "organization_id": org_id,
                    "depot_id": ieee_depot_id,
                    "charger_id": cid,
                    "vehicle_id": None,  # No vehicle IDs in IEEE dataset; never fabricated
                    "external_session_id": s["external_session_id"],
                    "external_user_id": s["external_user_id"],
                    "start_time": s["start_time"],
                    "end_time": s["end_time"],
                    "duration_minutes": s["duration_minutes"],
                    "energy_demand_kwh": s["energy_demand_kwh"],
                    "avg_power_kw": s["avg_power_kw"],
                    "charging_type": s["charging_type"],
                    "status": "completed",
                    "source_dataset_id": ds.id,
                    "source_row_number": s["row_number"],
                    "source_record_id": s["external_session_id"],
                    "data_origin": "REAL_HISTORICAL_DATA",
                }
            )

            # Reconstruct hourly interval power & cost from session duration & demand
            total_sec = (s["end_time"] - s["start_time"]).total_seconds()
            cur = s["start_time"].replace(minute=0, second=0, microsecond=0)
            while cur < s["end_time"]:
                nxt = cur + timedelta(hours=1)
                overlap_start = max(cur, s["start_time"])
                overlap_end = min(nxt, s["end_time"])
                overlap_sec = max(0.0, (overlap_end - overlap_start).total_seconds())
                if overlap_sec > 0 and total_sec > 0:
                    frac = overlap_sec / total_sec
                    interval_kwh = round(s["energy_demand_kwh"] * frac, 4)
                    interval_kw = round(interval_kwh / (overlap_sec / 3600.0), 3)
                    power_reading_rows.append(
                        {
                            "organization_id": org_id,
                            "session_id": sid,
                            "charger_id": cid,
                            "reading_time": cur,
                            "power_kw": interval_kw,
                            "energy_interval_kwh": interval_kwh,
                            "is_reconstructed": True,
                            "data_origin": "RECONSTRUCTED_DATA",
                            "source_dataset_id": ds.id,
                        }
                    )
                    if tariff and periods:
                        tp = resolve_tariff_period(cur.hour, periods)
                        rate = tp.energy_rate_per_kwh if tp else Decimal("8.10")
                        cost_amt = (Decimal(str(interval_kwh)) * rate).quantize(Decimal("0.0001"))
                        cost_rows.append(
                            {
                                "organization_id": org_id,
                                "depot_id": ieee_depot_id,
                                "session_id": sid,
                                "tariff_id": tariff.id,
                                "tariff_period_id": tp.id if tp else None,
                                "billing_hour": cur,
                                "energy_kwh": interval_kwh,
                                "energy_cost_amount": cost_amt,
                                "demand_cost_amount": Decimal("0.0000"),
                                "total_cost_amount": cost_amt,
                                "currency": tariff.currency,
                                "is_reconstructed": True,
                                "data_origin": "RECONSTRUCTED_DATA",
                            }
                        )
                cur = nxt

        # Batch insert sessions, power readings, and cost records
        for i in range(0, len(new_session_rows), 1000):
            db.execute(
                pg_insert(ChargingSession)
                .values(new_session_rows[i : i + 1000])
                .on_conflict_do_nothing(index_elements=["source_dataset_id", "external_session_id"])
            )
        db.flush()

        for i in range(0, len(power_reading_rows), 1000):
            db.execute(
                pg_insert(ChargingPowerReading)
                .values(power_reading_rows[i : i + 1000])
                .on_conflict_do_nothing(index_elements=["session_id", "reading_time"])
            )

        for i in range(0, len(cost_rows), 1000):
            db.execute(
                pg_insert(EnergyCostRecord)
                .values(cost_rows[i : i + 1000])
                .on_conflict_do_nothing(index_elements=["session_id", "billing_hour", "tariff_id"])
            )

        finish_ingestion_run(
            db,
            run,
            accepted_count=len(valid_sessions),
            rejected_count=len(errors),
            errors=errors,
        )
        db.commit()

        # Refresh canonical hourly, daily, and depot aggregate tables
        refresh_energy_aggregates(db, org_id)

        print(
            f"[ingest_charging_sessions] Valid={len(valid_sessions):,}, NewlyInserted={len(new_session_rows):,}, "
            f"Rejected={len(errors):,}, Chargers={len(charger_list):,}, ReconstructedIntervals={len(power_reading_rows):,}"
        )


if __name__ == "__main__":
    main()
