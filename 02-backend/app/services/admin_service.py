"""Phase 7 Enterprise Security, RBAC, Multi-Tenancy, Audit & Administration Service."""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.dependencies.auth import ROLE_PERMISSIONS, effective_roles_for, record_audit_log
from app.middleware.security import login_rate_limiter
from app.models import Organization, RefreshToken, User
from app.repositories.admin_repository import AdminRepository

ENTERPRISE_ROLES = [
    {"role": "super_admin", "label": "Super Administrator", "permissions": sorted(ROLE_PERMISSIONS["super_admin"])},
    {"role": "org_admin", "label": "Organization Administrator", "permissions": sorted(ROLE_PERMISSIONS["org_admin"])},
    {"role": "fleet_manager", "label": "Fleet Manager", "permissions": sorted(ROLE_PERMISSIONS["fleet_manager"])},
    {"role": "depot_manager", "label": "Depot Manager", "permissions": sorted(ROLE_PERMISSIONS["depot_manager"])},
    {"role": "analyst", "label": "Analyst", "permissions": sorted(ROLE_PERMISSIONS["analyst"])},
]


def _is_super_admin(user: User) -> bool:
    return "super_admin" in effective_roles_for(user.role) and user.role == "super_admin"


def list_org_users(db: Session, current_user: User) -> list[dict[str, Any]]:
    repo = AdminRepository(db)
    users = repo.list_users(current_user.organization_id, include_all_orgs=_is_super_admin(current_user))
    return [
        {
            "id": str(u.id),
            "organization_id": str(u.organization_id),
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role,
            "is_active": u.is_active,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            "created_at": u.created_at.isoformat(),
        }
        for u in users
    ]


def create_managed_user(db: Session, current_user: User, payload: dict[str, Any]) -> dict[str, Any]:
    email = str(payload["email"]).strip().lower()
    if db.scalar(select(User).where(User.email == email)) is not None:
        raise HTTPException(status_code=409, detail="Email already registered.")
    role = str(payload.get("role", "analyst"))
    if role == "super_admin" and not _is_super_admin(current_user):
        raise HTTPException(status_code=403, detail="Only Super Administrators may grant super_admin role.")

    user = User(
        organization_id=current_user.organization_id,
        email=email,
        full_name=str(payload["full_name"]).strip(),
        password_hash=hash_password(str(payload["password"])),
        role=role,
        is_active=True,
    )
    db.add(user)
    db.flush()
    record_audit_log(
        db,
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        action="ADMIN_USER_CREATED",
        resource_type="user",
        resource_id=str(user.id),
        details={"role": role, "email": email},
    )
    db.commit()
    return {
        "id": str(user.id),
        "organization_id": str(user.organization_id),
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "is_active": user.is_active,
    }


def update_managed_user(
    db: Session, current_user: User, target_user_id: str, payload: dict[str, Any]
) -> dict[str, Any]:
    try:
        target_uuid = uuid.UUID(target_user_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid user ID") from exc

    repo = AdminRepository(db)
    target = repo.get_user_scoped(
        current_user.organization_id, target_uuid, allow_cross_org=_is_super_admin(current_user)
    )
    if target is None:
        raise HTTPException(status_code=404, detail="User not found in your organization")

    if "role" in payload and payload["role"] is not None:
        new_role = str(payload["role"])
        if new_role == "super_admin" and not _is_super_admin(current_user):
            raise HTTPException(status_code=403, detail="Only Super Administrators may assign super_admin.")
        old_role = target.role
        target.role = new_role
        record_audit_log(
            db,
            organization_id=target.organization_id,
            user_id=current_user.id,
            action="USER_ROLE_CHANGED",
            resource_type="user",
            resource_id=str(target.id),
            details={"old_role": old_role, "new_role": new_role},
        )

    if "is_active" in payload and payload["is_active"] is not None:
        if target.id == current_user.id and payload["is_active"] is False:
            raise HTTPException(status_code=400, detail="Administrators cannot deactivate their own active session.")
        target.is_active = bool(payload["is_active"])
        record_audit_log(
            db,
            organization_id=target.organization_id,
            user_id=current_user.id,
            action="USER_STATUS_CHANGED",
            resource_type="user",
            resource_id=str(target.id),
            details={"is_active": target.is_active},
        )

    db.commit()
    return {
        "id": str(target.id),
        "organization_id": str(target.organization_id),
        "email": target.email,
        "full_name": target.full_name,
        "role": target.role,
        "is_active": target.is_active,
    }


def get_organization_config(db: Session, current_user: User) -> dict[str, Any]:
    org = db.get(Organization, current_user.organization_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organization not found")
    return {
        "id": str(org.id),
        "code": org.code,
        "name": org.name,
        "currency": org.currency,
        "timezone": org.timezone,
        "is_demo_config": org.is_demo_config,
        "settings": org.settings_json or {"session_timeout_minutes": 60, "max_failed_logins": 8},
        "created_at": org.created_at.isoformat(),
    }


def update_organization_config(db: Session, current_user: User, payload: dict[str, Any]) -> dict[str, Any]:
    org = db.get(Organization, current_user.organization_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Organization not found")
    if "name" in payload and payload["name"]:
        org.name = str(payload["name"]).strip()
    if "currency" in payload and payload["currency"]:
        org.currency = str(payload["currency"]).upper()[:8]
    if "timezone" in payload and payload["timezone"]:
        org.timezone = str(payload["timezone"])[:64]
    if "settings" in payload and isinstance(payload["settings"], dict):
        merged = dict(org.settings_json or {})
        merged.update(payload["settings"])
        org.settings_json = merged
    record_audit_log(
        db,
        organization_id=org.id,
        user_id=current_user.id,
        action="ORGANIZATION_SETTINGS_UPDATED",
        resource_type="organization",
        resource_id=str(org.id),
        details={"currency": org.currency, "timezone": org.timezone},
    )
    db.commit()
    return get_organization_config(db, current_user)


def list_audit_logs(
    db: Session,
    current_user: User,
    *,
    action: str | None = None,
    resource_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    repo = AdminRepository(db)
    total, rows = repo.list_audit_logs(
        current_user.organization_id,
        action=action,
        resource_type=resource_type,
        limit=limit,
        offset=offset,
        include_all_orgs=_is_super_admin(current_user),
    )
    return {
        "total": total,
        "items": [
            {
                "id": str(r.id),
                "organization_id": str(r.organization_id),
                "user_id": str(r.user_id) if r.user_id else None,
                "action": r.action,
                "resource_type": r.resource_type,
                "resource_id": r.resource_id,
                "details": r.details_json,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ],
    }


def list_active_sessions(db: Session, current_user: User) -> list[dict[str, Any]]:
    repo = AdminRepository(db)
    rows = repo.list_sessions(current_user.organization_id)
    return [
        {
            "id": str(rt.id),
            "user_id": str(u.id),
            "user_email": u.email,
            "user_role": u.role,
            "revoked": rt.revoked,
            "expires_at": rt.expires_at.isoformat(),
            "created_at": rt.created_at.isoformat(),
        }
        for rt, u in rows
    ]


def revoke_session(db: Session, current_user: User, session_id: str) -> dict[str, Any]:
    try:
        rt_uuid = uuid.UUID(session_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid session ID") from exc
    row = db.execute(
        select(RefreshToken, User)
        .join(User, User.id == RefreshToken.user_id)
        .where(RefreshToken.id == rt_uuid, User.organization_id == current_user.organization_id)
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Session not found in your organization")
    rt, u = row
    rt.revoked = True
    record_audit_log(
        db,
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        action="SESSION_REVOKED",
        resource_type="refresh_token",
        resource_id=str(rt.id),
        details={"target_user_email": u.email},
    )
    db.commit()
    return {"id": str(rt.id), "revoked": True}


def get_security_status(current_user: User) -> dict[str, Any]:
    settings = get_settings()
    return {
        "organization_id": str(current_user.organization_id),
        "jwt_algorithm": settings.jwt_algorithm,
        "access_token_expire_minutes": settings.access_token_expire_minutes,
        "refresh_token_expire_days": settings.refresh_token_expire_days,
        "password_hashing": "bcrypt (12 rounds)",
        "login_rate_limit_max_failures": login_rate_limiter.max_failures,
        "login_rate_limit_window_seconds": login_rate_limiter.window_seconds,
        "cors_origins_configured_count": len(settings.cors_origin_list),
        "multi_tenant_isolation": "STRICT_ORG_UUID_SCOPING",
        "secrets_exposed": False,
    }
