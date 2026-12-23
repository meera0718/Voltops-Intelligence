"""Ingest OpenStreetMap Chennai EV charging stations & road geometry into PostGIS."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from sqlalchemy.dialects.postgresql import insert as pg_insert

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "02-backend"))

from app.core.database import SessionLocal  # noqa: E402
from app.models import Charger, DeliveryRoute  # noqa: E402
from app.services.ingestion_common import (  # noqa: E402
    ensure_canonical_org_and_depots,
    finish_ingestion_run,
    get_or_create_dataset_and_version,
    start_ingestion_run,
)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def main() -> None:
    raw_file = REPO_ROOT / "05-database" / "data" / "raw" / "osm_geography" / "chennai_ev_and_roads.json"
    if not raw_file.exists():
        print(f"[ingest_geography] Missing {raw_file}; skipping.")
        return

    data = json.loads(raw_file.read_text(encoding="utf-8"))
    elements = data.get("elements", [])

    with SessionLocal() as db:
        ids = ensure_canonical_org_and_depots(db)
        org_id = ids["org_id"]
        chennai_depot_id = ids["DEPOT-CHENNAI-01"]

        ds, dv = get_or_create_dataset_and_version(
            db,
            slug="osm_geography",
            file_path=raw_file,
            row_count=len(elements),
            columns=["type", "id", "lat", "lon", "tags", "geometry"],
        )
        run = start_ingestion_run(db, ds, dv, len(elements))

        charger_rows = []
        route_rows = []
        errors = []
        node_coords: dict[int, tuple[float, float]] = {
            int(el["id"]): (float(el["lat"]), float(el["lon"]))
            for el in elements
            if el.get("type") == "node"
            and el.get("id") is not None
            and el.get("lat") is not None
            and el.get("lon") is not None
        }

        for idx, el in enumerate(elements, start=1):
            tags = el.get("tags", {})
            el_type = el.get("type")
            osm_id = f"osm-{el_type}-{el.get('id')}"

            if tags.get("amenity") == "charging_station":
                lat = el.get("lat")
                lon = el.get("lon")
                if (lat is None or lon is None) and el.get("geometry"):
                    lat = el["geometry"][0]["lat"]
                    lon = el["geometry"][0]["lon"]
                if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
                    errors.append(
                        {
                            "row_number": idx,
                            "source_identifier": osm_id,
                            "error_code": "INVALID_COORDINATE",
                            "error_message": "Missing or invalid OSM charging station coordinates",
                        }
                    )
                    continue
                charger_rows.append(
                    {
                        "organization_id": org_id,
                        "depot_id": chennai_depot_id,
                        "external_charger_id": osm_id,
                        "charger_company": tags.get("operator") or tags.get("brand") or "OSM Public EVSE",
                        "location_category": tags.get("name") or "Chennai Public Charging",
                        "charger_type": tags.get("socket:type2") or tags.get("socket:ccs") or "OSM Recorded",
                        "ac_dc_mode": "DC" if any("ccs" in k or "chademo" in k for k in tags) else "AC/Unknown",
                        "max_power_kw": None,
                        "connector_type": tags.get("socket:type2:output") or "See OSM tags",
                        "status": "historical",
                        "latitude": float(lat),
                        "longitude": float(lon),
                        "geom": f"SRID=4326;POINT({float(lon)} {float(lat)})",
                        "source_dataset_id": ds.id,
                        "source_record_id": osm_id,
                        "data_origin": "REAL_HISTORICAL_DATA",
                    }
                )
            elif "highway" in tags:
                pts = el.get("geometry")
                if not pts and el.get("nodes"):
                    pts = [
                        {"lat": node_coords[nid][0], "lon": node_coords[nid][1]}
                        for nid in el["nodes"]
                        if nid in node_coords
                    ]
                if not pts or len(pts) < 2:
                    continue
                coords = ", ".join(f"{pt['lon']} {pt['lat']}" for pt in pts)
                dist_km = sum(
                    haversine_km(pts[i]["lat"], pts[i]["lon"], pts[i + 1]["lat"], pts[i + 1]["lon"])
                    for i in range(len(pts) - 1)
                )
                route_rows.append(
                    {
                        "organization_id": org_id,
                        "order_id": None,
                        "route_name": tags.get("name") or f"Chennai {tags['highway']} ({osm_id})",
                        "road_type": tags["highway"],
                        "distance_km": round(dist_km, 3),
                        "route_geom": f"SRID=4326;LINESTRING({coords})",
                        "source_dataset_id": ds.id,
                        "source_record_id": osm_id,
                        "data_origin": "REAL_HISTORICAL_DATA",
                    }
                )

        if charger_rows:
            for i in range(0, len(charger_rows), 500):
                stmt = pg_insert(Charger).values(charger_rows[i : i + 500]).on_conflict_do_nothing(
                    index_elements=["organization_id", "external_charger_id", "source_dataset_id"]
                )
                db.execute(stmt)

        if route_rows:
            for i in range(0, len(route_rows), 500):
                stmt_r = pg_insert(DeliveryRoute).values(route_rows[i : i + 500]).on_conflict_do_nothing(
                    index_elements=["source_dataset_id", "source_record_id"]
                )
                db.execute(stmt_r)

        accepted = len(charger_rows) + len(route_rows)
        finish_ingestion_run(db, run, accepted_count=accepted, rejected_count=len(errors), errors=errors)
        db.commit()
        print(
            f"[ingest_geography] Completed: {len(charger_rows)} OSM chargers, {len(route_rows)} road segments loaded."
        )


if __name__ == "__main__":
    main()
