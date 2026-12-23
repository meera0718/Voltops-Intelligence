"""Shared provenance, validation, and aggregate refresh helpers for ingestion."""
from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.config import REPO_ROOT
from app.models import (
    Dataset,
    DatasetVersion,
    Depot,
    DepotElectricalConfig,
    IngestionError,
    IngestionRun,
    Organization,
)

TRANSFORMATION_VERSION = "1.0.0"
MANIFEST_ROOT = REPO_ROOT / "05-database" / "data" / "manifests"
STAGING_ROOT = REPO_ROOT / "05-database" / "data" / "staging"
PROCESSED_ROOT = REPO_ROOT / "05-database" / "data" / "processed"


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_manifest(slug: str) -> dict[str, Any]:
    path = MANIFEST_ROOT / f"{slug}.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def get_or_create_dataset_and_version(
    db: Session,
    slug: str,
    file_path: Path | None = None,
    row_count: int = 0,
    columns: list[str] | None = None,
) -> tuple[Dataset, DatasetVersion | None]:
    manifest = load_manifest(slug)
    ds = db.scalar(select(Dataset).where(Dataset.slug == slug))
    if ds is None:
        ds = Dataset(
            slug=slug,
            name=manifest.get("name", slug),
            publisher=manifest.get("publisher", "Unknown"),
            source_url=manifest.get("source_url", "Unavailable"),
            license=manifest.get("license", "Unknown"),
            publication_period=manifest.get("publication_period", "Unknown"),
            description=manifest.get("notes") or manifest.get("error"),
        )
        db.add(ds)
        db.flush()
    elif manifest:
        ds.name = manifest.get("name", ds.name)
        ds.publisher = manifest.get("publisher", ds.publisher)
        ds.source_url = manifest.get("source_url", ds.source_url)
        ds.license = manifest.get("license", ds.license)
        ds.publication_period = manifest.get("publication_period", ds.publication_period)
        ds.description = manifest.get("notes") or manifest.get("error") or ds.description
        db.flush()

    dv: DatasetVersion | None = None
    if file_path and file_path.exists():
        checksum = compute_sha256(file_path)
        dv = db.scalar(
            select(DatasetVersion).where(
                DatasetVersion.dataset_id == ds.id,
                DatasetVersion.file_checksum_sha256 == checksum,
            )
        )
        if dv is None:
            dv = DatasetVersion(
                dataset_id=ds.id,
                version_tag=datetime.now(timezone.utc).strftime("%Y%m%d"),
                file_name=file_path.name,
                file_checksum_sha256=checksum,
                file_size_bytes=file_path.stat().st_size,
                source_row_count=row_count,
                columns_json=columns,
            )
            db.add(dv)
            db.flush()
    return ds, dv


def start_ingestion_run(
    db: Session,
    dataset: Dataset,
    dataset_version: DatasetVersion | None,
    original_row_count: int,
) -> IngestionRun:
    run = IngestionRun(
        dataset_id=dataset.id,
        dataset_version_id=dataset_version.id if dataset_version else None,
        transformation_version=TRANSFORMATION_VERSION,
        status="running",
        original_row_count=original_row_count,
        accepted_row_count=0,
        rejected_row_count=0,
    )
    db.add(run)
    db.flush()
    return run


def finish_ingestion_run(
    db: Session,
    run: IngestionRun,
    accepted_count: int,
    rejected_count: int,
    errors: list[dict[str, Any]],
    status: str = "completed",
    error_summary: str | None = None,
) -> None:
    run.accepted_row_count = accepted_count
    run.rejected_row_count = rejected_count
    run.status = status
    run.completed_at = datetime.now(timezone.utc)
    run.error_summary = error_summary

    # Persist up to 2,000 error rows in DB and full report in staging JSON
    for err in errors[:2000]:
        db.add(
            IngestionError(
                ingestion_run_id=run.id,
                source_row_number=err.get("row_number"),
                source_identifier=err.get("source_identifier"),
                error_code=err["error_code"],
                error_message=err["error_message"],
                raw_payload_json=err.get("raw_payload"),
            )
        )
    db.flush()


def ensure_canonical_org_and_depots(db: Session) -> dict[str, uuid.UUID]:
    """Create canonical organization and dataset-scoped depots idempotently."""
    org = db.scalar(select(Organization).where(Organization.code == "VOLTOPS-IN"))
    if org is None:
        org = Organization(
            code="VOLTOPS-IN",
            name="VoltOps Operations (Demo Tenant + Public Datasets)",
            currency="INR",
            timezone="Asia/Kolkata",
            is_demo_config=True,
        )
        db.add(org)
        db.flush()

    depot_specs = [
        {
            "code": "DEPOT-IEEE-HIST",
            "name": "IEEE Historical Charging Network (Real Public Dataset)",
            "address": "Multi-Site Commercial Charging Network (Anonymized IEEE PES Source)",
            "city": "Multi-Site",
            "region": "IEEE PES Dataset",
            "country": "KR",
            "region_code": "KR-CHARGING",
            "lat": 37.5665,
            "lng": 126.9780,
            "data_origin": "REAL_HISTORICAL_DATA",
            "power_limit_kw": 2500.0,
            "transformer_kva": 3000.0,
        },
        {
            "code": "DEPOT-CHENNAI-01",
            "name": "Chennai Guindy EV Depot (OSM + TNERC Config)",
            "address": "Guindy Industrial Estate, Chennai, Tamil Nadu",
            "city": "Chennai",
            "region": "Tamil Nadu",
            "country": "IN",
            "region_code": "IN-TN-CHN",
            "lat": 13.0067,
            "lng": 80.2206,
            "data_origin": "SIMULATED_DEMO_DATA",
            "power_limit_kw": 650.0,
            "transformer_kva": 800.0,
        },
        {
            "code": "DEPOT-JILIN-LADE",
            "name": "LaDe Jilin Last-Mile Delivery Region (Real Public Dataset)",
            "address": "Jilin Urban Delivery Region (Cainiao-AI/LaDe)",
            "city": "Jilin",
            "region": "Jilin",
            "country": "CN",
            "region_code": "CN-JL",
            "lat": 43.8411,
            "lng": 126.5652,
            "data_origin": "REAL_HISTORICAL_DATA",
            "power_limit_kw": 500.0,
            "transformer_kva": 625.0,
        },
        {
            "code": "DEPOT-US-PATTERNS",
            "name": "US Multi-City EV Charging Patterns (User/Session Profiles)",
            "address": "Houston / Los Angeles / Chicago / New York / San Francisco",
            "city": "Multi-City US",
            "region": "United States",
            "country": "US",
            "region_code": "US-PATTERNS",
            "lat": 37.0902,
            "lng": -95.7129,
            "data_origin": "REAL_HISTORICAL_DATA",
            "power_limit_kw": 1200.0,
            "transformer_kva": 1500.0,
        },
    ]

    ids: dict[str, uuid.UUID] = {"org_id": org.id}
    for spec in depot_specs:
        depot = db.scalar(
            select(Depot).where(Depot.organization_id == org.id, Depot.code == spec["code"])
        )
        if depot is None:
            depot = Depot(
                organization_id=org.id,
                code=spec["code"],
                name=spec["name"],
                address=spec["address"],
                city=spec["city"],
                region=spec["region"],
                country=spec["country"],
                region_code=spec["region_code"],
                latitude=spec["lat"],
                longitude=spec["lng"],
                geom=f"SRID=4326;POINT({spec['lng']} {spec['lat']})",
                data_origin=spec["data_origin"],
            )
            db.add(depot)
            db.flush()

            db.add(
                DepotElectricalConfig(
                    depot_id=depot.id,
                    power_limit_kw=spec["power_limit_kw"],
                    transformer_capacity_kva=spec["transformer_kva"],
                    power_factor=0.94,
                    bess_capacity_kwh=500.0,
                    effective_from=datetime(2021, 1, 1).date(),
                    is_demo_config=True,
                )
            )
            db.flush()
        else:
            if not depot.country:
                depot.country = spec["country"]
            if not depot.region_code:
                depot.region_code = spec["region_code"]
        ids[spec["code"]] = depot.id

    return ids


def refresh_energy_aggregates(db: Session, organization_id: uuid.UUID) -> None:
    """Recompute hourly_energy_aggregates, daily_energy_aggregates, and depot_performance_aggregates from canonical tables."""
    db.execute(
        text("DELETE FROM hourly_energy_aggregates WHERE organization_id = :org_id"),
        {"org_id": str(organization_id)},
    )
    db.execute(
        text("DELETE FROM daily_energy_aggregates WHERE organization_id = :org_id"),
        {"org_id": str(organization_id)},
    )
    db.execute(
        text("DELETE FROM depot_performance_aggregates WHERE organization_id = :org_id"),
        {"org_id": str(organization_id)},
    )

    # Hourly aggregates built from charging_power_readings + energy_cost_records
    db.execute(
        text(
            """
            INSERT INTO hourly_energy_aggregates (
                id, organization_id, depot_id, hour_timestamp, hour_of_day,
                session_count, total_energy_kwh, avg_power_kw, peak_power_kw,
                total_cost_amount, currency, data_origin, refreshed_at
            )
            SELECT
                gen_random_uuid(),
                cpr.organization_id,
                cs.depot_id,
                date_trunc('hour', cpr.reading_time) AS hour_ts,
                EXTRACT(HOUR FROM date_trunc('hour', cpr.reading_time))::int AS hour_of_day,
                COUNT(DISTINCT cpr.session_id) AS session_count,
                SUM(cpr.energy_interval_kwh) AS total_energy_kwh,
                AVG(cpr.power_kw) AS avg_power_kw,
                SUM(cpr.power_kw) AS peak_power_kw,
                COALESCE(SUM(ecr.total_cost_amount), 0) AS total_cost_amount,
                'INR',
                'RECONSTRUCTED_DATA',
                NOW()
            FROM charging_power_readings cpr
            JOIN charging_sessions cs ON cs.id = cpr.session_id
            LEFT JOIN energy_cost_records ecr
                ON ecr.session_id = cpr.session_id
               AND ecr.billing_hour = date_trunc('hour', cpr.reading_time)
            WHERE cpr.organization_id = :org_id
            GROUP BY cpr.organization_id, cs.depot_id, date_trunc('hour', cpr.reading_time)
            """
        ),
        {"org_id": str(organization_id)},
    )

    # Daily aggregates built directly from charging_sessions + pre-grouped energy_cost_records
    db.execute(
        text(
            """
            WITH daily_sessions AS (
                SELECT
                    cs.organization_id,
                    cs.depot_id,
                    DATE(cs.start_time) AS agg_date,
                    COUNT(*) AS session_count,
                    SUM(cs.energy_demand_kwh) AS total_energy_kwh,
                    COALESCE(MAX(cs.avg_power_kw), 0) AS peak_power_kw
                FROM charging_sessions cs
                WHERE cs.organization_id = :org_id
                GROUP BY cs.organization_id, cs.depot_id, DATE(cs.start_time)
            ),
            daily_costs AS (
                SELECT
                    ecr.organization_id,
                    ecr.depot_id,
                    DATE(ecr.billing_hour) AS cost_date,
                    SUM(ecr.total_cost_amount) AS total_cost_amount
                FROM energy_cost_records ecr
                WHERE ecr.organization_id = :org_id
                GROUP BY ecr.organization_id, ecr.depot_id, DATE(ecr.billing_hour)
            )
            INSERT INTO daily_energy_aggregates (
                id, organization_id, depot_id, aggregate_date,
                session_count, total_energy_kwh, peak_power_kw,
                total_cost_amount, currency, data_origin, refreshed_at
            )
            SELECT
                gen_random_uuid(),
                ds.organization_id,
                ds.depot_id,
                ds.agg_date,
                ds.session_count,
                ds.total_energy_kwh,
                ds.peak_power_kw,
                COALESCE(dc.total_cost_amount, 0),
                'INR',
                'REAL_HISTORICAL_DATA',
                NOW()
            FROM daily_sessions ds
            LEFT JOIN daily_costs dc
                ON dc.organization_id = ds.organization_id
               AND dc.depot_id IS NOT DISTINCT FROM ds.depot_id
               AND dc.cost_date = ds.agg_date
            """
        ),
        {"org_id": str(organization_id)},
    )

    # Depot performance aggregates
    db.execute(
        text(
            """
            INSERT INTO depot_performance_aggregates (
                id, organization_id, depot_id, aggregate_date,
                active_chargers, faulted_chargers, total_sessions,
                avg_duration_minutes, total_energy_kwh, peak_demand_kw,
                power_limit_kw, data_origin, refreshed_at
            )
            SELECT
                gen_random_uuid(),
                cs.organization_id,
                cs.depot_id,
                DATE(cs.start_time),
                COUNT(DISTINCT cs.charger_id),
                0,
                COUNT(*),
                AVG(cs.duration_minutes),
                SUM(cs.energy_demand_kwh),
                COALESCE(MAX(cs.avg_power_kw), 0),
                COALESCE((
                    SELECT dec.power_limit_kw
                    FROM depot_electrical_configs dec
                    WHERE dec.depot_id = cs.depot_id
                    ORDER BY dec.effective_from DESC
                    LIMIT 1
                ), 650.0),
                'REAL_HISTORICAL_DATA',
                NOW()
            FROM charging_sessions cs
            WHERE cs.organization_id = :org_id
              AND cs.depot_id IS NOT NULL
            GROUP BY cs.organization_id, cs.depot_id, DATE(cs.start_time)
            """
        ),
        {"org_id": str(organization_id)},
    )
    db.commit()
