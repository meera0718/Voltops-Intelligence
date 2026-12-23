"""Ingest real Cainiao-AI/LaDe delivery dataset (delivery_jl.csv) into delivery_orders."""
from __future__ import annotations

import csv
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.dialects.postgresql import insert as pg_insert

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "02-backend"))

from app.core.database import SessionLocal  # noqa: E402
from app.models import DeliveryOrder  # noqa: E402
from app.services.ingestion_common import (  # noqa: E402
    ensure_canonical_org_and_depots,
    finish_ingestion_run,
    get_or_create_dataset_and_version,
    start_ingestion_run,
)

# LaDe dataset covers 6 months of real operations published in 2023 (MM-DD HH:MM:SS timestamps)
LADE_REFERENCE_YEAR = 2023


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def parse_lade_ts(raw: str) -> datetime | None:
    s = (raw or "").strip()
    if not s:
        return None
    try:
        dt = datetime.strptime(f"{LADE_REFERENCE_YEAR}-{s}", "%Y-%m-%d %H:%M:%S")
        return dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def main() -> None:
    raw_file = REPO_ROOT / "05-database" / "data" / "raw" / "delivery_logistics" / "delivery_jl.csv"
    if not raw_file.exists():
        raise FileNotFoundError(f"Missing LaDe CSV: {raw_file}")

    with raw_file.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        raw_rows = list(reader)

    with SessionLocal() as db:
        ids = ensure_canonical_org_and_depots(db)
        org_id = ids["org_id"]
        jilin_depot_id = ids["DEPOT-JILIN-LADE"]

        ds, dv = get_or_create_dataset_and_version(
            db, slug="delivery_logistics", file_path=raw_file, row_count=len(raw_rows), columns=headers
        )
        run = start_ingestion_run(db, ds, dv, len(raw_rows))

        batch: list[dict] = []
        errors: list[dict] = []
        seen_ids: set[str] = set()
        accepted = 0

        for idx, row in enumerate(raw_rows, start=2):
            oid = (row.get("order_id") or "").strip()
            if not oid:
                errors.append(
                    {
                        "row_number": idx,
                        "source_identifier": None,
                        "error_code": "MISSING_ORDER_ID",
                        "error_message": "Blank order_id",
                    }
                )
                continue
            if oid in seen_ids:
                errors.append(
                    {
                        "row_number": idx,
                        "source_identifier": oid,
                        "error_code": "DUPLICATE_ORDER",
                        "error_message": "Duplicate order_id in raw CSV",
                    }
                )
                continue
            seen_ids.add(oid)

            try:
                deliv_lat = float(row.get("delivery_gps_lat") or row.get("lat") or "")
                deliv_lng = float(row.get("delivery_gps_lng") or row.get("lng") or "")
                pickup_lat = float(row.get("accept_gps_lat") or row.get("lat") or "")
                pickup_lng = float(row.get("accept_gps_lng") or row.get("lng") or "")
                if not (
                    -90 <= deliv_lat <= 90
                    and -180 <= deliv_lng <= 180
                    and -90 <= pickup_lat <= 90
                    and -180 <= pickup_lng <= 180
                ):
                    raise ValueError("Coordinate out of bounds")
            except ValueError as exc:
                errors.append(
                    {
                        "row_number": idx,
                        "source_identifier": oid,
                        "error_code": "INVALID_COORDINATE",
                        "error_message": str(exc),
                    }
                )
                continue

            accept_dt = parse_lade_ts(row.get("accept_time") or "")
            deliv_dt = parse_lade_ts(row.get("delivery_time") or "")
            duration_min = None
            if accept_dt and deliv_dt and deliv_dt >= accept_dt:
                duration_min = round((deliv_dt - accept_dt).total_seconds() / 60.0, 2)

            dist_km = round(haversine_km(pickup_lat, pickup_lng, deliv_lat, deliv_lng), 3)

            batch.append(
                {
                    "organization_id": org_id,
                    "depot_id": jilin_depot_id,
                    "external_order_id": oid,
                    "region_code": (row.get("region_id") or "").strip() or None,
                    "city": (row.get("city") or "Jilin").strip(),
                    "pickup_lat": pickup_lat,
                    "pickup_lng": pickup_lng,
                    "pickup_geom": f"SRID=4326;POINT({pickup_lng} {pickup_lat})",
                    "delivery_lat": deliv_lat,
                    "delivery_lng": deliv_lng,
                    "delivery_geom": f"SRID=4326;POINT({deliv_lng} {deliv_lat})",
                    "pickup_time": accept_dt,
                    "delivery_time": deliv_dt,
                    "duration_minutes": duration_min,
                    "distance_km": dist_km,
                    "payload_kg": None,  # Unavailable in LaDe source
                    "status": "completed",
                    "source_dataset_id": ds.id,
                    "source_record_id": f"row-{idx}",
                    "data_origin": "REAL_HISTORICAL_DATA",
                }
            )
            accepted += 1

            if len(batch) >= 1000:
                db.execute(
                    pg_insert(DeliveryOrder)
                    .values(batch)
                    .on_conflict_do_nothing(
                        index_elements=["organization_id", "external_order_id", "source_dataset_id"]
                    )
                )
                batch.clear()

        if batch:
            db.execute(
                pg_insert(DeliveryOrder)
                .values(batch)
                .on_conflict_do_nothing(
                    index_elements=["organization_id", "external_order_id", "source_dataset_id"]
                )
            )

        finish_ingestion_run(db, run, accepted_count=accepted, rejected_count=len(errors), errors=errors)
        db.commit()
        print(
            f"[ingest_logistics] Completed: {accepted:,} accepted, {len(errors):,} rejected out of {len(raw_rows):,} rows."
        )


if __name__ == "__main__":
    main()
