"""Validate raw datasets before ingestion and write data quality reports."""
from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_ROOT = REPO_ROOT / "05-database" / "data" / "raw"
STAGING_ROOT = REPO_ROOT / "05-database" / "data" / "staging"


def validate_ieee_charging() -> dict[str, Any]:
    path = RAW_ROOT / "ieee_ev_charging" / "ChargingRecords.csv"
    if not path.exists():
        return {"status": "missing", "file": str(path)}

    total = 0
    valid = 0
    rejected = 0
    reasons: dict[str, int] = {}
    seen_keys: set[tuple[str, str, str, str]] = set()
    sample_errors: list[dict[str, Any]] = []

    def record_err(row_num: int, code: str, msg: str, row: dict[str, Any]) -> None:
        nonlocal rejected
        rejected += 1
        reasons[code] = reasons.get(code, 0) + 1
        if len(sample_errors) < 50:
            sample_errors.append({"row_number": row_num, "error_code": code, "error_message": msg, "row": row})

    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader, start=2):
            total += 1
            uid = (row.get("UserID") or "").strip()
            cid = (row.get("ChargerID") or "").strip()
            sday = (row.get("StartDay") or "").strip()
            stime = (row.get("StartTime") or "").strip()
            eday = (row.get("EndDay") or "").strip()
            etime = (row.get("EndTime") or "").strip()

            if not uid or not cid:
                record_err(idx, "MISSING_IDENTIFIER", "Missing UserID or ChargerID", row)
                continue
            try:
                start_dt = datetime.strptime(f"{sday} {stime}", "%Y-%m-%d %H:%M:%S")
                end_dt = datetime.strptime(f"{eday} {etime}", "%Y-%m-%d %H:%M:%S")
            except ValueError:
                record_err(idx, "INVALID_TIMESTAMP", "Unparseable start or end timestamp", row)
                continue

            if end_dt <= start_dt:
                record_err(idx, "INVALID_TIME_ORDER", f"end_time ({end_dt}) <= start_time ({start_dt})", row)
                continue

            try:
                dur = float(row.get("Duration") or "")
                demand = float(row.get("Demand") or "")
            except ValueError:
                record_err(idx, "INVALID_NUMERIC", "Duration or Demand not numeric", row)
                continue

            if dur <= 0 or dur > 2880:
                record_err(idx, "IMPOSSIBLE_DURATION", f"Duration {dur} min out of (0, 2880]", row)
                continue
            if demand <= 0 or demand > 500:
                record_err(idx, "NEGATIVE_OR_EXCESS_ENERGY", f"Demand {demand} kWh out of (0, 500]", row)
                continue

            dedup_key = (uid, cid, start_dt.isoformat(), end_dt.isoformat())
            if dedup_key in seen_keys:
                record_err(idx, "DUPLICATE_SESSION", "Duplicate (UserID, ChargerID, start, end)", row)
                continue
            seen_keys.add(dedup_key)
            valid += 1

    return {
        "dataset": "ieee_ev_charging",
        "total_rows": total,
        "valid_rows": valid,
        "rejected_rows": rejected,
        "rejection_breakdown": reasons,
        "sample_errors": sample_errors,
    }


def validate_lade_logistics() -> dict[str, Any]:
    path = RAW_ROOT / "delivery_logistics" / "delivery_jl.csv"
    if not path.exists():
        return {"status": "missing", "file": str(path)}

    total = 0
    valid = 0
    rejected = 0
    reasons: dict[str, int] = {}
    seen_orders: set[str] = set()

    def record_err(code: str) -> None:
        nonlocal rejected
        rejected += 1
        reasons[code] = reasons.get(code, 0) + 1

    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            total += 1
            oid = (row.get("order_id") or "").strip()
            if not oid:
                record_err("MISSING_ORDER_ID")
                continue
            if oid in seen_orders:
                record_err("DUPLICATE_ORDER")
                continue
            seen_orders.add(oid)
            try:
                lat = float(row.get("lat") or "")
                lng = float(row.get("lng") or "")
                if not (-90 <= lat <= 90 and -180 <= lng <= 180):
                    record_err("INVALID_COORDINATE")
                    continue
            except ValueError:
                record_err("INVALID_COORDINATE")
                continue
            valid += 1

    return {
        "dataset": "delivery_logistics",
        "total_rows": total,
        "valid_rows": valid,
        "rejected_rows": rejected,
        "rejection_breakdown": reasons,
    }


def main() -> None:
    STAGING_ROOT.mkdir(parents=True, exist_ok=True)
    report = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "datasets": {
            "ieee_ev_charging": validate_ieee_charging(),
            "delivery_logistics": validate_lade_logistics(),
        },
    }
    out = STAGING_ROOT / "validation_report.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
