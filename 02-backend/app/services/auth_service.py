"""Authentication, Google OAuth, password reset, email verification, and session token rotation service."""
from __future__ import annotations

import re
import secrets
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
from app.middleware.security import LoginRateLimiter, login_rate_limiter
from app.models import (
    EmailVerificationToken,
    Organization,
    PasswordResetToken,
    RefreshToken,
    User,
)
from app.schemas.auth import (
    GoogleAuthRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services import email_service, google_oauth_service

password_reset_rate_limiter = LoginRateLimiter(max_failures=5, window_seconds=300)


def _validate_password_policy(password: str) -> None:
    if len(password) < 8:
        raise HTTPException(status_code=422, detail="Password must be at least 8 characters long.")
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        raise HTTPException(
            status_code=422,
            detail="Password must contain at least one letter and one numeric digit.",
        )


def _to_user_response(user: User) -> UserResponse:
    return UserResponse(
        id=str(user.id),
        organization_id=str(user.organization_id),
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
        email_verified=bool(user.email_verified),
        auth_provider=user.auth_provider,
    )


def _issue_tokens(db: Session, user: User, *, message: str | None = None) -> TokenResponse:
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
        requires_email_verification=False,
        verification_sent=False,
        message=message,
        user=_to_user_response(user),
    )


def _revoke_all_user_refresh_tokens(db: Session, user: User) -> int:
    active = list(
        db.scalars(
            select(RefreshToken).where(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked.is_(False),
            )
        )
    )
    for rt in active:
        rt.revoked = True
    return len(active)


def _resolve_or_create_org(
    db: Session, *, org_code: str, org_name: str | None
) -> tuple[Organization, bool]:
    org = db.scalar(select(Organization).where(Organization.code == org_code))
    if org is not None:
        return org, False
    display_name = (org_name or "").strip() or f"{org_code} Organization"
    org = Organization(
        code=org_code,
        name=display_name,
        currency="INR",
        timezone="Asia/Kolkata",
        is_demo_config=False,
    )
    db.add(org)
    db.flush()
    return org, True


def register_user(db: Session, payload: RegisterRequest) -> TokenResponse:
    settings = get_settings()
    if not payload.accept_terms:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You must accept the Terms of Service and Privacy Policy to create an account.",
        )

    _validate_password_policy(payload.password)

    if payload.role == "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Public registration cannot assign super_admin role.",
        )

    normalized_email = payload.email.strip().lower()
    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    org, created_new_org = _resolve_or_create_org(
        db, org_code=payload.organization_code, org_name=payload.organization_name
    )

    # Privileged roles can NEVER be self-assigned into an existing organization via public signup
    privileged_roles = {"org_admin", "admin", "fleet_manager", "dispatcher", "depot_manager", "energy_manager"}
    assigned_role = payload.role
    if assigned_role in privileged_roles and not created_new_org:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot self-assign privileged roles on an existing organization. Request an administrator invite.",
        )
    # Force safe analyst default if verification is required (no privileged unverified signups)
    require_verify = bool(settings.auth_require_email_verification)
    if require_verify and assigned_role != "analyst" and created_new_org and not email_service.is_smtp_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Email verification is required, but SMTP email delivery is not configured.",
        )

    user = User(
        organization_id=org.id,
        email=normalized_email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=assigned_role,
        is_active=True,
        email_verified=not require_verify,
        auth_provider="local",
        terms_accepted_at=datetime.now(timezone.utc),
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
        details={"role": user.role, "email_verified": user.email_verified},
    )

    if require_verify:
        raw_token = secrets.token_urlsafe(48)
        db.add(
            EmailVerificationToken(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                expires_at=datetime.now(timezone.utc) + timedelta(hours=settings.email_verification_expire_hours),
            )
        )
        db.flush()
        sent, err = email_service.send_verification_email(
            to_email=user.email,
            full_name=user.full_name,
            raw_token=raw_token,
            expire_hours=settings.email_verification_expire_hours,
        )
        if not sent:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=err or "Verification email could not be dispatched.",
            )
        db.commit()
        return TokenResponse(
            access_token=None,
            refresh_token=None,
            expires_in_minutes=0,
            requires_email_verification=True,
            verification_sent=True,
            message="Registration accepted. Please verify your email address using the link sent to your inbox before signing in.",
            user=_to_user_response(user),
        )

    if email_service.is_smtp_configured():
        email_service.send_registration_confirmation_email(
            to_email=user.email,
            full_name=user.full_name,
            organization_name=org.name,
        )

    tokens = _issue_tokens(db, user, message=f"Account created for {user.email}.")
    db.commit()
    return tokens


def login_user(db: Session, payload: LoginRequest) -> TokenResponse:
    settings = get_settings()
    normalized_email = payload.email.strip().lower()
    login_rate_limiter.check_allowed(normalized_email)
    user = db.scalar(select(User).where(User.email == normalized_email))

    if user is not None and user.password_hash is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This account uses Google Sign-In. Continue with Google or set a password via Forgot Password.",
        )

    if user is None or not user.password_hash or not verify_password(payload.password, user.password_hash):
        login_rate_limiter.record_failure(normalized_email)
        if user is not None:
            record_audit_log(
                db,
                organization_id=user.organization_id,
                user_id=user.id,
                action="USER_LOGIN_FAILED",
                resource_type="user",
                resource_id=str(user.id),
                details={"reason": "invalid_password"},
            )
            db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled.",
        )

    if settings.auth_require_email_verification and not user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email verification is required before signing in. Check your inbox or request a new verification link.",
        )

    login_rate_limiter.reset(normalized_email)
    user.last_login_at = datetime.now(timezone.utc)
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


def authenticate_google_user(db: Session, payload: GoogleAuthRequest) -> TokenResponse:
    settings = get_settings()
    raw_id_token = payload.id_token
    if not raw_id_token and payload.code:
        raw_id_token = google_oauth_service.exchange_google_auth_code(
            code=payload.code, redirect_uri=payload.redirect_uri
        )
    if not raw_id_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide a valid Google id_token or authorization code.",
        )

    claims = google_oauth_service.verify_google_id_token(raw_id_token)
    google_sub = str(claims["sub"])
    email = str(claims["email"]).strip().lower()
    full_name = str(claims.get("name") or email.split("@")[0]).strip()

    user = db.scalar(select(User).where(User.google_sub == google_sub))
    if user is None:
        user_by_email = db.scalar(select(User).where(User.email == email))
        if user_by_email is not None:
            # Verified email from Google OIDC allows secure account linking
            user_by_email.google_sub = google_sub
            user_by_email.email_verified = True
            if user_by_email.auth_provider == "local":
                user_by_email.auth_provider = "local+google"
            user = user_by_email
            record_audit_log(
                db,
                organization_id=user.organization_id,
                user_id=user.id,
                action="GOOGLE_ACCOUNT_LINKED",
                resource_type="user",
                resource_id=str(user.id),
            )
        else:
            if not settings.google_allow_auto_register:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Self-registration via Google OAuth is disabled. Contact your workspace administrator.",
                )
            org_code = (payload.organization_code or "VOLTOPS-IN").strip().upper()
            org, _ = _resolve_or_create_org(db, org_code=org_code, org_name=payload.organization_name)
            user = User(
                organization_id=org.id,
                email=email,
                full_name=full_name,
                password_hash=None,
                role="analyst",
                is_active=True,
                email_verified=True,
                auth_provider="google",
                google_sub=google_sub,
                terms_accepted_at=datetime.now(timezone.utc),
            )
            db.add(user)
            db.flush()
            record_audit_log(
                db,
                organization_id=org.id,
                user_id=user.id,
                action="USER_REGISTERED_GOOGLE",
                resource_type="user",
                resource_id=str(user.id),
                details={"role": user.role},
            )

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User account is disabled.")

    user.last_login_at = datetime.now(timezone.utc)
    record_audit_log(
        db,
        organization_id=user.organization_id,
        user_id=user.id,
        action="USER_LOGIN_GOOGLE",
        resource_type="user",
        resource_id=str(user.id),
    )
    tokens = _issue_tokens(db, user, message="Signed in via verified Google OAuth.")
    db.commit()
    return tokens


def request_password_reset(db: Session, email: str) -> dict[str, object]:
    settings = get_settings()
    normalized_email = email.strip().lower()
    password_reset_rate_limiter.check_allowed(normalized_email)
    password_reset_rate_limiter.record_failure(normalized_email)

    if not email_service.is_smtp_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Email delivery provider (SMTP) is not configured. Password reset emails cannot be sent.",
        )

    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is not None and user.is_active:
        now = datetime.now(timezone.utc)
        prior_tokens = list(
            db.scalars(
                select(PasswordResetToken).where(
                    PasswordResetToken.user_id == user.id,
                    PasswordResetToken.used_at.is_(None),
                )
            )
        )
        for pt in prior_tokens:
            pt.used_at = now

        raw_token = secrets.token_urlsafe(48)
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                expires_at=now + timedelta(minutes=settings.password_reset_expire_minutes),
            )
        )
        db.flush()
        sent, err = email_service.send_password_reset_email(
            to_email=user.email,
            full_name=user.full_name,
            raw_token=raw_token,
            expire_minutes=settings.password_reset_expire_minutes,
        )
        if not sent:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=err or "Failed to deliver password reset email.",
            )
        record_audit_log(
            db,
            organization_id=user.organization_id,
            user_id=user.id,
            action="PASSWORD_RESET_REQUESTED",
            resource_type="user",
            resource_id=str(user.id),
        )
        db.commit()

    return {
        "sent": True,
        "message": "If an active account exists for that email address, a password reset link has been sent.",
    }


def reset_password_with_token(db: Session, *, raw_token: str, new_password: str) -> dict[str, object]:
    _validate_password_policy(new_password)
    tok_hash = hash_token(raw_token)
    now = datetime.now(timezone.utc)
    rec = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == tok_hash))
    if rec is None or rec.used_at is not None or rec.expires_at < now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid, used, or expired password reset token.",
        )

    user = db.get(User, rec.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Account is unavailable.")

    user.password_hash = hash_password(new_password)
    user.email_verified = True
    rec.used_at = now
    revoked_count = _revoke_all_user_refresh_tokens(db, user)
    login_rate_limiter.reset(user.email)

    record_audit_log(
        db,
        organization_id=user.organization_id,
        user_id=user.id,
        action="PASSWORD_RESET_COMPLETED",
        resource_type="user",
        resource_id=str(user.id),
        details={"revoked_sessions": revoked_count},
    )
    db.commit()
    return {
        "reset": True,
        "revoked_sessions": revoked_count,
        "message": "Your password has been updated and active sessions have been revoked. You may now sign in.",
    }


def verify_email_with_token(db: Session, raw_token: str) -> dict[str, object]:
    tok_hash = hash_token(raw_token)
    now = datetime.now(timezone.utc)
    rec = db.scalar(select(EmailVerificationToken).where(EmailVerificationToken.token_hash == tok_hash))
    if rec is None or rec.used_at is not None or rec.expires_at < now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid, already-used, or expired email verification token.",
        )
    user = db.get(User, rec.user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User account not found.")
    user.email_verified = True
    rec.used_at = now
    record_audit_log(
        db,
        organization_id=user.organization_id,
        user_id=user.id,
        action="EMAIL_VERIFIED",
        resource_type="user",
        resource_id=str(user.id),
    )
    db.commit()
    return {"verified": True, "email": user.email, "message": "Email verified successfully. You may now sign in."}


def resend_verification_email(db: Session, email: str) -> dict[str, object]:
    settings = get_settings()
    if not email_service.is_smtp_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="SMTP email delivery is not configured on the server.",
        )
    normalized_email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is not None and user.is_active and not user.email_verified:
        now = datetime.now(timezone.utc)
        for old in db.scalars(
            select(EmailVerificationToken).where(
                EmailVerificationToken.user_id == user.id,
                EmailVerificationToken.used_at.is_(None),
            )
        ):
            old.used_at = now
        raw_token = secrets.token_urlsafe(48)
        db.add(
            EmailVerificationToken(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                expires_at=now + timedelta(hours=settings.email_verification_expire_hours),
            )
        )
        db.flush()
        sent, err = email_service.send_verification_email(
            to_email=user.email,
            full_name=user.full_name,
            raw_token=raw_token,
            expire_hours=settings.email_verification_expire_hours,
        )
        if not sent:
            db.rollback()
            raise HTTPException(status_code=502, detail=err or "Failed to send verification email.")
        db.commit()
    return {"sent": True, "message": "If the account exists and awaits verification, a new link has been sent."}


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
