"""Phase 4 Advanced Analytics & Predictive Intelligence routes (/api/v1/analytics/*)."""
from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user, require_permissions
from app.models import User
from app.repositories.analytics_repository import AnalyticsRepository
from app.services import advanced_analytics_service, ml_service

router = APIRouter(prefix="/analytics", tags=["Phase 4: Advanced Analytics & Predictive ML"])


@router.get("/advanced")
def get_advanced_analytics(
    depot_id: str | None = Query(default=None),
    category: str | None = Query(default=None),
    status: str | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    current_user: User = Depends(require_permissions("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return advanced_analytics_service.get_advanced_analytics(
        db,
        current_user.organization_id,
        depot_id=depot_id,
        category=category,
        status=status,
        start_date=start_date,
        end_date=end_date,
    )


@router.get("/predictive/forecasts")
def get_predictive_forecasts(
    depot_id: str | None = Query(default=None),
    day_of_week: int = Query(default=2, ge=0, le=6),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    repo = AnalyticsRepository(db)
    depot = repo.resolve_depot(current_user.organization_id, depot_id)
    hourly = repo.hourly_profile(current_user.organization_id, depot_uuid=depot.id if depot else None)
    return ml_service.run_demand_forecasts(db, historical_hourly_baseline=hourly, day_of_week=day_of_week)
