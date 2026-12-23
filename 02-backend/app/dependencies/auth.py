"""Authentication, RBAC, and tenant isolation dependencies for FastAPI."""
from __future__ import annotations

import uuid
from typing import Callable

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models import AuditLog, User

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials required.",
        )
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = uuid.UUID(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
        ) from exc

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account inactive or not found.",
        )
    return user


def get_optional_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    if credentials is None or not credentials.credentials:
        return None
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = uuid.UUID(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        return None
    user = db.get(User, user_id)
    return user if user and user.is_active else None


ROLE_EQUIVALENCE: dict[str, set[str]] = {
    "super_admin": {"super_admin", "org_admin", "admin", "fleet_manager", "dispatcher", "depot_manager", "energy_manager", "analyst"},
    "org_admin": {"org_admin", "admin", "fleet_manager", "dispatcher", "depot_manager", "energy_manager", "analyst"},
    "admin": {"org_admin", "admin", "fleet_manager", "dispatcher", "depot_manager", "energy_manager", "analyst"},
    "fleet_manager": {"fleet_manager", "dispatcher", "analyst"},
    "dispatcher": {"fleet_manager", "dispatcher", "analyst"},
    "depot_manager": {"depot_manager", "energy_manager", "analyst"},
    "energy_manager": {"depot_manager", "energy_manager", "analyst"},
    "analyst": {"analyst"},
    "viewer": {"viewer"},
}

ROLE_PERMISSIONS: dict[str, set[str]] = {
    "super_admin": {
        "platform:admin",
        "org:manage",
        "users:manage",
        "audit:read",
        "fleet:read",
        "fleet:write",
        "orders:write",
        "depot:write",
        "tariff:write",
        "tariff:approve",
        "optimization:run",
        "simulation:run",
        "analytics:read",
        "reports:export",
    },
    "org_admin": {
        "org:manage",
        "users:manage",
        "audit:read",
        "fleet:read",
        "fleet:write",
        "orders:write",
        "depot:write",
        "tariff:write",
        "tariff:approve",
        "optimization:run",
        "simulation:run",
        "analytics:read",
        "reports:export",
    },
    "fleet_manager": {
        "fleet:read",
        "fleet:write",
        "orders:write",
        "optimization:run",
        "simulation:run",
        "analytics:read",
        "reports:export",
    },
    "depot_manager": {
        "fleet:read",
        "depot:write",
        "tariff:write",
        "tariff:approve",
        "optimization:run",
        "simulation:run",
        "analytics:read",
        "reports:export",
    },
    "analyst": {"fleet:read", "analytics:read", "optimization:run", "simulation:run", "reports:export"},
    "viewer": {"fleet:read", "analytics:read"},
}
ROLE_PERMISSIONS["admin"] = ROLE_PERMISSIONS["org_admin"]
ROLE_PERMISSIONS["dispatcher"] = ROLE_PERMISSIONS["fleet_manager"]
ROLE_PERMISSIONS["energy_manager"] = ROLE_PERMISSIONS["depot_manager"]


def effective_roles_for(role: str) -> set[str]:
    return ROLE_EQUIVALENCE.get(role, {role})


def permissions_for_role(role: str) -> set[str]:
    return ROLE_PERMISSIONS.get(role, set())


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    allowed_set = set(allowed_roles)

    def _role_guard(current_user: User = Depends(get_current_user)) -> User:
        if not (effective_roles_for(current_user.role) & allowed_set):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role}' is not authorized. Required: {', '.join(allowed_roles)}.",
            )
        return current_user

    return _role_guard


def require_permissions(*required_perms: str) -> Callable[[User], User]:
    req_set = set(required_perms)

    def _perm_guard(current_user: User = Depends(get_current_user)) -> User:
        user_perms = permissions_for_role(current_user.role)
        if not req_set.issubset(user_perms):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role}' lacks required permissions: {', '.join(sorted(req_set - user_perms))}.",
            )
        return current_user

    return _perm_guard


def record_audit_log(
    db: Session,
    *,
    organization_id: uuid.UUID,
    user_id: uuid.UUID | None,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    details: dict | None = None,
) -> None:
    db.add(
        AuditLog(
            organization_id=organization_id,
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details_json=details,
        )
    )
