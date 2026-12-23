from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import REPO_ROOT
from app.core.database import get_db
from app.dependencies.auth import record_audit_log, require_roles
from app.models import Dataset, DatasetVersion, IngestionError, IngestionRun, Organization, User
from app.services.ingestion_common import refresh_energy_aggregates

router = APIRouter(prefix="/datasets", tags=["Datasets & Provenance"])


@router.get("")
def list_datasets(db: Session = Depends(get_db)) -> dict[str, Any]:
    datasets = list(db.scalars(select(Dataset).order_by(Dataset.slug)))
    items = []
    for ds in datasets:
        latest_ver = db.scalar(
            select(DatasetVersion)
            .where(DatasetVersion.dataset_id == ds.id)
            .order_by(DatasetVersion.downloaded_at.desc())
            .limit(1)
        )
        latest_run = db.scalar(
            select(IngestionRun)
            .where(IngestionRun.dataset_id == ds.id)
            .order_by(IngestionRun.started_at.desc())
            .limit(1)
        )
        items.append(
            {
                "id": str(ds.id),
                "slug": ds.slug,
                "name": ds.name,
                "publisher": ds.publisher,
                "source_url": ds.source_url,
                "license": ds.license,
                "publication_period": ds.publication_period,
                "description": ds.description,
                "latest_version": (
                    {
                        "file_name": latest_ver.file_name,
                        "file_checksum_sha256": latest_ver.file_checksum_sha256,
                        "file_size_bytes": latest_ver.file_size_bytes,
                        "source_row_count": latest_ver.source_row_count,
                        "columns": latest_ver.columns_json,
                        "downloaded_at": latest_ver.downloaded_at.isoformat(),
                    }
                    if latest_ver
                    else None
                ),
                "latest_run": (
                    {
                        "id": str(latest_run.id),
                        "status": latest_run.status,
                        "original_row_count": latest_run.original_row_count,
                        "accepted_row_count": latest_run.accepted_row_count,
                        "rejected_row_count": latest_run.rejected_row_count,
                        "transformation_version": latest_run.transformation_version,
                        "completed_at": latest_run.completed_at.isoformat() if latest_run.completed_at else None,
                    }
                    if latest_run
                    else None
                ),
            }
        )
    return {"datasets": items}


@router.get("/ingestion-runs")
def list_ingestion_runs(
    limit: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    runs = db.execute(
        select(IngestionRun, Dataset.slug, Dataset.name)
        .join(Dataset, Dataset.id == IngestionRun.dataset_id)
        .order_by(IngestionRun.started_at.desc())
        .limit(limit)
    ).all()

    result = []
    for run, slug, name in runs:
        sample_errors = list(
            db.scalars(
                select(IngestionError)
                .where(IngestionError.ingestion_run_id == run.id)
                .limit(5)
            )
        )
        result.append(
            {
                "id": str(run.id),
                "dataset_slug": slug,
                "dataset_name": name,
                "transformation_version": run.transformation_version,
                "status": run.status,
                "original_row_count": run.original_row_count,
                "accepted_row_count": run.accepted_row_count,
                "rejected_row_count": run.rejected_row_count,
                "started_at": run.started_at.isoformat(),
                "completed_at": run.completed_at.isoformat() if run.completed_at else None,
                "error_summary": run.error_summary,
                "sample_errors": [
                    {
                        "row_number": e.source_row_number,
                        "error_code": e.error_code,
                        "error_message": e.error_message,
                    }
                    for e in sample_errors
                ],
            }
        )
    return {"ingestion_runs": result}


@router.get("/quality-report")
def get_datasets_quality_report(db: Session = Depends(get_db)) -> dict[str, Any]:
    error_breakdown = db.execute(
        select(IngestionError.error_code, func.count(IngestionError.id))
        .group_by(IngestionError.error_code)
        .order_by(func.count(IngestionError.id).desc())
    ).all()
    latest_runs = list_ingestion_runs(limit=15, db=db)["ingestion_runs"]
    return {
        "total_logged_errors": sum(int(r[1]) for r in error_breakdown),
        "error_breakdown": [{"error_code": r[0], "count": int(r[1])} for r in error_breakdown],
        "recent_runs": latest_runs,
    }


@router.get("/{dataset_id}")
def get_dataset_detail(dataset_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    import uuid

    ds: Dataset | None = None
    try:
        ds = db.get(Dataset, uuid.UUID(dataset_id))
    except ValueError:
        ds = db.scalar(select(Dataset).where(Dataset.slug == dataset_id))
    if ds is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    versions = list(
        db.scalars(
            select(DatasetVersion)
            .where(DatasetVersion.dataset_id == ds.id)
            .order_by(DatasetVersion.downloaded_at.desc())
        )
    )
    runs = list(
        db.scalars(
            select(IngestionRun)
            .where(IngestionRun.dataset_id == ds.id)
            .order_by(IngestionRun.started_at.desc())
            .limit(10)
        )
    )
    return {
        "id": str(ds.id),
        "slug": ds.slug,
        "name": ds.name,
        "publisher": ds.publisher,
        "source_url": ds.source_url,
        "license": ds.license,
        "publication_period": ds.publication_period,
        "description": ds.description,
        "versions": [
            {
                "version_tag": v.version_tag,
                "file_name": v.file_name,
                "file_checksum_sha256": v.file_checksum_sha256,
                "file_size_bytes": v.file_size_bytes,
                "source_row_count": v.source_row_count,
                "columns": v.columns_json,
                "downloaded_at": v.downloaded_at.isoformat(),
            }
            for v in versions
        ],
        "runs": [
            {
                "id": str(r.id),
                "status": r.status,
                "original_row_count": r.original_row_count,
                "accepted_row_count": r.accepted_row_count,
                "rejected_row_count": r.rejected_row_count,
                "started_at": r.started_at.isoformat(),
            }
            for r in runs
        ],
    }


@router.post("/ingest")
def trigger_ingestion_refresh(
    refresh_aggregates_only: bool = Query(default=True),
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Repeatable aggregate refresh or full ingestion runner trigger (Admin / Analyst only)."""
    org = db.scalar(select(Organization).where(Organization.id == current_user.organization_id))
    record_audit_log(
        db,
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        action="DATASET_INGEST_TRIGGERED",
        resource_type="dataset",
        details={"refresh_aggregates_only": refresh_aggregates_only},
    )
    if refresh_aggregates_only and org:
        refresh_energy_aggregates(db, org.id)
        db.commit()
        return {"status": "refreshed_aggregates", "organization_id": str(org.id)}

    db.commit()
    script_path = Path(REPO_ROOT) / "10-scripts" / "run_all_ingestion.py"
    proc = subprocess.run([sys.executable, str(script_path)], capture_output=True, text=True, check=False)
    return {
        "status": "completed" if proc.returncode == 0 else "failed",
        "return_code": proc.returncode,
        "stdout_tail": proc.stdout[-1500:],
        "stderr_tail": proc.stderr[-1000:],
    }
