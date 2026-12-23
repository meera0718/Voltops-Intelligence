"""Phase 8 Enterprise Reporting & Export routes (/api/v1/reports/*)."""
from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user, require_permissions
from app.models import User
from app.services import reporting_service

router = APIRouter(prefix="/reports", tags=["Phase 8: Enterprise Reporting"])


@router.get("/generate")
def generate_report(
    report_type: str = Query(...),
    report_format: str = Query(default="json", pattern="^(json|csv)$"),
    depot_id: str | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    current_user: User = Depends(require_permissions("reports:export")),
    db: Session = Depends(get_db),
) -> Any:
    res = reporting_service.generate_report(
        db,
        current_user,
        report_type=report_type,
        report_format=report_format,
        depot_id=depot_id,
        start_date=start_date,
        end_date=end_date,
    )
    if report_format == "csv":
        return PlainTextResponse(
            content=res.get("csv") or "",
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="voltops_{report_type}.csv"'},
        )
    return res


@router.get("/history")
def list_report_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return {"items": reporting_service.list_report_history(db, current_user.organization_id)}
