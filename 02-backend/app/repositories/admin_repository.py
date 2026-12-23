"""Tenant-isolated PostgreSQL repository for Phase 7 Governance, RBAC & Audit Administration."""
from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AuditLog, Organization, RefreshToken, ReportHistory, User


class AdminRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_users(self, organization_id: uuid.UUID, include_all_orgs: bool = False) -> list[User]:
        q = select(User)
        if not include_all_orgs:
            q = q.where(User.organization_id == organization_id)
        return list(self.db.scalars(q.order_by(User.created_at.desc())))

    def get_user_scoped(
        self, organization_id: uuid.UUID, user_id: uuid.UUID, allow_cross_org: bool = False
    ) -> User | None:
        q = select(User).where(User.id == user_id)
        if not allow_cross_org:
            q = q.where(User.organization_id == organization_id)
        return self.db.scalar(q)

    def get_organization(self, organization_id: uuid.UUID) -> Organization | None:
        return self.db.get(Organization, organization_id)

    def list_audit_logs(
        self,
        organization_id: uuid.UUID,
        *,
        action: str | None = None,
        resource_type: str | None = None,
        limit: int = 50,
        offset: int = 0,
        include_all_orgs: bool = False,
    ) -> tuple[int, list[AuditLog]]:
        filters = []
        if not include_all_orgs:
            filters.append(AuditLog.organization_id == organization_id)
        if action:
            filters.append(AuditLog.action == action)
        if resource_type:
            filters.append(AuditLog.resource_type == resource_type)
        total = int(self.db.scalar(select(func.count(AuditLog.id)).where(*filters)) or 0)
        rows = list(
            self.db.scalars(
                select(AuditLog)
                .where(*filters)
                .order_by(AuditLog.created_at.desc())
                .offset(offset)
                .limit(limit)
            )
        )
        return total, rows

    def list_sessions(self, organization_id: uuid.UUID) -> list[tuple[RefreshToken, User]]:
        return list(
            self.db.execute(
                select(RefreshToken, User)
                .join(User, User.id == RefreshToken.user_id)
                .where(User.organization_id == organization_id)
                .order_by(RefreshToken.created_at.desc())
                .limit(60)
            ).all()
        )

    def list_report_history(self, organization_id: uuid.UUID, limit: int = 30) -> list[ReportHistory]:
        return list(
            self.db.scalars(
                select(ReportHistory)
                .where(ReportHistory.organization_id == organization_id)
                .order_by(ReportHistory.created_at.desc())
                .limit(limit)
            )
        )
