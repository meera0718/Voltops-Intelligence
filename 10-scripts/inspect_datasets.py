"""Inspect raw downloaded datasets and update manifests with actual schemas & row counts."""
from __future__ import annotations

import csv
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_ROOT = REPO_ROOT / "05-database" / "data" / "raw"
MANIFEST_ROOT = REPO_ROOT / "05-database" / "data" / "manifests"


def inspect_csv(path: Path) -> dict:
    with path.open("r", encoding="utf-8-sig", errors="replace", newline="") as f:
        reader = csv.reader(f)
        headers = next(reader, [])
        sample_rows = []
        row_count = 0
        for row in reader:
            row_count += 1
            if len(sample_rows) < 3:
                sample_rows.append(dict(zip(headers, row)))
    return {
        "file": path.name,
        "columns": headers,
        "row_count": row_count,
        "sample_rows": sample_rows,
    }


def inspect_osm_json(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    elements = data.get("elements", [])
    nodes = [e for e in elements if e.get("type") == "node"]
    ways = [e for e in elements if e.get("type") == "way"]
    charging = [e for e in elements if e.get("tags", {}).get("amenity") == "charging_station"]
    roads = [e for e in elements if "highway" in e.get("tags", {})]
    return {
        "file": path.name,
        "total_elements": len(elements),
        "nodes": len(nodes),
        "ways": len(ways),
        "charging_stations": len(charging),
        "road_segments": len(roads),
        "sample_charging_tags": charging[0].get("tags") if charging else None,
        "sample_road_tags": roads[0].get("tags") if roads else None,
    }


def main() -> None:
    report = {}

    ieee_csv = RAW_ROOT / "ieee_ev_charging" / "ChargingRecords.csv"
    if ieee_csv.exists():
        report["ieee_ev_charging"] = inspect_csv(ieee_csv)

    lade_csv = RAW_ROOT / "delivery_logistics" / "delivery_jl.csv"
    if lade_csv.exists():
        report["delivery_logistics"] = inspect_csv(lade_csv)

    ev_patterns_csv = RAW_ROOT / "ev_charging_patterns" / "ev_charging_patterns.csv"
    if ev_patterns_csv.exists():
        report["ev_charging_patterns"] = inspect_csv(ev_patterns_csv)

    osm_json = RAW_ROOT / "osm_geography" / "chennai_ev_and_roads.json"
    if osm_json.exists():
        report["osm_geography"] = inspect_osm_json(osm_json)

    tariff_json = RAW_ROOT / "tnerc_tariffs" / "tnerc_ev_tariff_template.json"
    if tariff_json.exists():
        tdata = json.loads(tariff_json.read_text(encoding="utf-8"))
        report["tnerc_tariffs"] = {
            "file": tariff_json.name,
            "tariffs_count": len(tdata.get("tariffs", [])),
            "codes": [t["code"] for t in tdata.get("tariffs", [])],
        }

    # Persist schema summary into manifests
    for slug, info in report.items():
        manifest_path = MANIFEST_ROOT / f"{slug}.json"
        if manifest_path.exists():
            m = json.loads(manifest_path.read_text(encoding="utf-8"))
            m["inspected_schema"] = info
            manifest_path.write_text(json.dumps(m, indent=2), encoding="utf-8")

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
