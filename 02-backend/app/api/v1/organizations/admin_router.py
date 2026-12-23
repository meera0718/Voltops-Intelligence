"""Phase 7 Enterprise Security, RBAC, Governance & Administration routes (/api/v1/admin/*)."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user, require_permissions
from app.models import User
from app.schemas.auth import UserRole
from app.services import admin_service

router = APIRouter(prefix="/admin", tags=["Phase 7: Enterprise Administration & Governance"])


class AdminUserCreateRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)
    role: UserRole = "analyst"


class AdminUserUpdateRequest(BaseModel):
    role: UserRole | None = None
    is_active: bool | None = None


class OrganizationUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    currency: str | None = Field(default=None, min_length=3, max_length=8)
    timezone: str | None = Field(default=None, min_length=2, max_length=64)
    settings: dict[str, Any] | None = None


@router.get("/roles")
def list_roles(_current_user: User = Depends(get_current_user)) -> dict[str, Any]:
    return {"items": admin_service.ENTERPRISE_ROLES}


@router.get("/users")
def list_users(
    current_user: User = Depends(require_permissions("users:manage")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return {"items": admin_service.list_org_users(db, current_user)}


@router.post("/users", status_code=201)
def create_user(
    payload: AdminUserCreateRequest,
    current_user: User = Depends(require_permissions("users:manage")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return admin_service.create_managed_user(db, current_user, payload.model_dump())


@router.patch("/users/{user_id}")
def update_user(
    user_id: str,
    payload: AdminUserUpdateRequest,
    current_user: User = Depends(require_permissions("users:manage")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return admin_service.update_managed_user(db, current_user, user_id, payload.model_dump())


@router.get("/organization")
def get_organization(
    current_user: User = Depends(require_permissions("org:manage")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return admin_service.get_organization_config(db, current_user)


@router.patch("/organization")
def update_organization(
    payload: OrganizationUpdateRequest,
    current_user: User = Depends(require_permissions("org:manage")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return admin_service.update_organization_config(db, current_user, payload.model_dump())


@router.get("/audit-logs")
def get_audit_logs(
    action: str | None = Query(default=None),
    resource_type: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(require_permissions("audit:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return admin_service.list_audit_logs(
        db, current_user, action=action, resource_type=resource_type, limit=limit, offset=offset
    )


@router.get("/sessions")
def list_sessions(
    current_user: User = Depends(require_permissions("users:manage")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return {"items": admin_service.list_active_sessions(db, current_user)}


@router.post("/sessions/{session_id}/revoke")
def revoke_session(
    session_id: str,
    current_user: User = Depends(require_permissions("users:manage")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return admin_service.revoke_session(db, current_user, session_id)


@router.get("/security-status")
def security_status(
    current_user: User = Depends(require_permissions("org:manage")),
) -> dict[str, Any]:
    return admin_service.get_security_status(current_user)
