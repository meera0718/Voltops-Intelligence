"""Phase 5 Financial Intelligence & ROI routes (/api/v1/analytics/financial-intelligence*)."""
from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import require_permissions
from app.models import User
from app.services import financial_service

router = APIRouter(prefix="/analytics", tags=["Phase 5: Financial Intelligence & ROI"])


@router.get("/financial-intelligence")
def get_financial_intelligence(
    depot_id: str | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    current_user: User = Depends(require_permissions("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return financial_service.get_financial_intelligence(
        db,
        current_user.organization_id,
        depot_id=depot_id,
        start_date=start_date,
        end_date=end_date,
    )


@router.get("/financial-intelligence/export")
def export_financial_csv(
    depot_id: str | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    current_user: User = Depends(require_permissions("reports:export")),
    db: Session = Depends(get_db),
) -> PlainTextResponse:
    csv_data = financial_service.export_financial_report_csv(
        db,
        current_user.organization_id,
        depot_id=depot_id,
        start_date=start_date,
        end_date=end_date,
    )
    return PlainTextResponse(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="voltops_financial_intelligence.csv"'},
    )
