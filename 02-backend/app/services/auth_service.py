"""Authentication, session token rotation, and organization bootstrap service."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    create_refresh_token_raw,
    hash_password,
    hash_token,
    verify_password,
)
from app.dependencies.auth import record_audit_log
from app.models import Organization, RefreshToken, User
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)


def _to_user_response(user: User) -> UserResponse:
    return UserResponse(
        id=str(user.id),
        organization_id=str(user.organization_id),
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
    )


def _issue_tokens(db: Session, user: User) -> TokenResponse:
    settings = get_settings()
    access = create_access_token(
        user_id=user.id,
        organization_id=user.organization_id,
        email=user.email,
        role=user.role,
    )
    raw_refresh = create_refresh_token_raw()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(raw_refresh),
            expires_at=datetime.now(timezone.utc)
            + timedelta(days=settings.refresh_token_expire_days),
            revoked=False,
        )
    )
    db.flush()
    return TokenResponse(
        access_token=access,
        refresh_token=raw_refresh,
        expires_in_minutes=settings.access_token_expire_minutes,
        user=_to_user_response(user),
    )


def register_user(db: Session, payload: RegisterRequest) -> TokenResponse:
    existing = db.scalar(select(User).where(User.email == payload.email.lower()))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    org = db.scalar(select(Organization).where(Organization.code == payload.organization_code))
    if org is None:
        org = Organization(
            code=payload.organization_code,
            name=f"{payload.organization_code} Organization",
            currency="INR",
            timezone="Asia/Kolkata",
            is_demo_config=False,
        )
        db.add(org)
        db.flush()

    user = User(
        organization_id=org.id,
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    db.flush()
    record_audit_log(
        db,
        organization_id=org.id,
        user_id=user.id,
        action="USER_REGISTERED",
        resource_type="user",
        resource_id=str(user.id),
        details={"role": user.role},
    )
    tokens = _issue_tokens(db, user)
    db.commit()
    return tokens


def login_user(db: Session, payload: LoginRequest) -> TokenResponse:
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled.",
        )
    record_audit_log(
        db,
        organization_id=user.organization_id,
        user_id=user.id,
        action="USER_LOGIN",
        resource_type="user",
        resource_id=str(user.id),
    )
    tokens = _issue_tokens(db, user)
    db.commit()
    return tokens


def refresh_session(db: Session, raw_refresh_token: str) -> TokenResponse:
    tok_hash = hash_token(raw_refresh_token)
    rt = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == tok_hash))
    if rt is None or rt.revoked or rt.expires_at < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        )
    user = db.get(User, rt.user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User inactive or not found.",
        )
    rt.revoked = True
    tokens = _issue_tokens(db, user)
    db.commit()
    return tokens


def logout_user(db: Session, user: User, raw_refresh_token: str | None) -> dict[str, str]:
    if raw_refresh_token:
        rt = db.scalar(
            select(RefreshToken).where(
                RefreshToken.user_id == user.id,
                RefreshToken.token_hash == hash_token(raw_refresh_token),
            )
        )
        if rt:
            rt.revoked = True
    record_audit_log(
        db,
        organization_id=user.organization_id,
        user_id=user.id,
        action="USER_LOGOUT",
        resource_type="user",
        resource_id=str(user.id),
    )
    db.commit()
    return {"status": "logged_out"}
