"""Development administrator & RBAC user seeder (environment-driven, idempotent).

Reads credentials strictly from environment variables or CLI flags and NEVER embeds
production passwords in source code. Intended for local development and CI setup.
"""
from __future__ import annotations

import os
import secrets
import sys
from pathlib import Path

from sqlalchemy import select

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_DIR = REPO_ROOT / "02-backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import SessionLocal  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models import Organization, User  # noqa: E402


def seed_development_admin(
    *,
    email: str | None = None,
    password: str | None = None,
    full_name: str = "VoltOps Development Administrator",
    role: str = "org_admin",
    organization_code: str = "VOLTOPS-IN",
    organization_name: str = "VoltOps India Operations",
) -> dict[str, object]:
    """Ensure the specified development user and organization exist idempotently."""
    target_email = (email or os.getenv("VOLTOPS_DEV_ADMIN_EMAIL") or "dev-admin@voltops.io").strip().lower()
    env_password = password or os.getenv("VOLTOPS_DEV_ADMIN_PASSWORD")
    generated = False
    if not env_password:
        env_password = secrets.token_urlsafe(16)
        generated = True

    with SessionLocal() as db:
        org = db.scalar(select(Organization).where(Organization.code == organization_code))
        if org is None:
            org = Organization(
                code=organization_code,
                name=organization_name,
                currency="INR",
                timezone="Asia/Kolkata",
                is_demo_config=True,
            )
            db.add(org)
            db.flush()

        user = db.scalar(select(User).where(User.email == target_email))
        created = user is None
        if user is None:
            user = User(
                organization_id=org.id,
                email=target_email,
                full_name=full_name,
                password_hash=hash_password(env_password),
                role=role,
                is_active=True,
            )
            db.add(user)
        else:
            user.role = role
            user.is_active = True
            if not generated:
                user.password_hash = hash_password(env_password)
        db.commit()
        return {
            "created": created,
            "email": target_email,
            "role": role,
            "organization_id": str(org.id),
            "organization_code": org.code,
            "generated_temporary_password": env_password if generated else None,
        }
