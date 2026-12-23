"""Background task definitions for Celery / scheduled analytics & report generation."""
from __future__ import annotations

import uuid
from celery import Celery

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.services.ingestion_common import refresh_operational_aggregates

settings = get_settings()
celery_app = Celery(
    "voltops_workers",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)
celery_app.conf.update(task_serializer="json", accept_content=["json"], result_serializer="json", timezone="UTC")


@celery_app.task(name="voltops.refresh_aggregates")
def task_refresh_aggregates(organization_id: str) -> dict[str, int]:
    """Recompute canonical hourly and daily energy aggregates for an organization."""
    with SessionLocal() as db:
        return refresh_operational_aggregates(db, uuid.UUID(organization_id))
