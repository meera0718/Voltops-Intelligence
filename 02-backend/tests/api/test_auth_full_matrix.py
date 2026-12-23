"""Comprehensive Authentication, Google OAuth, Password Reset & Email Verification Test Matrix."""
from __future__ import annotations

import re
import smtplib
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "02-backend"))

from app.core.config import get_settings  # noqa: E402
from app.core.database import SessionLocal  # noqa: E402
from app.core.security import hash_token  # noqa: E402
from app.main import app  # noqa: E402
from app.middleware.security import login_rate_limiter  # noqa: E402
from app.models import PasswordResetToken  # noqa: E402
from app.services import auth_service  # noqa: E402

client = TestClient(app)


class _DummySMTP:
    sent_messages: list[str] = []

    def __init__(self, *_args, **_kwargs) -> None:
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_args) -> None:
        return None

    def starttls(self) -> None:
        pass

    def login(self, _user: str, _pw: str) -> None:
        pass

    def send_message(self, msg) -> None:
        body_part = msg.get_body(preferencelist=("plain",))
        type(self).sent_messages.append(body_part.get_content() if body_part else msg.as_string())


def test_registration_role_guard_and_duplicate_email() -> None:
    suf = uuid.uuid4().hex[:8]
    # Reject super_admin always
    r_super = client.post(
        "/api/v1/auth/register",
        json={
            "email": f"super-{suf}@example.com",
            "password": "ValidPassword123",
            "full_name": "Super Wannabe",
            "role": "super_admin",
            "organization_code": f"SAFE-{suf.upper()}",
            "accept_terms": True,
        },
    )
    assert r_super.status_code == 403

    # Terms must be accepted
    r_terms = client.post(
        "/api/v1/auth/register",
        json={
            "email": f"terms-{suf}@example.com",
            "password": "ValidPassword123",
            "full_name": "Terms User",
            "accept_terms": False,
        },
    )
    assert r_terms.status_code == 400

    # Weak password (missing digit) rejected
    r_weak = client.post(
        "/api/v1/auth/register",
        json={
            "email": f"weak-{suf}@example.com",
            "password": "OnlyLettersPassword",
            "full_name": "Weak Pass",
            "accept_terms": True,
        },
    )
    assert r_weak.status_code == 422

    # Valid analyst registration
    email = f"reg-{suf}@example.com"
    r_ok = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "ValidPassword123",
            "full_name": "Legit Analyst",
            "organization_code": "VOLTOPS-IN",
            "accept_terms": True,
        },
    )
    assert r_ok.status_code == 201
    assert r_ok.json()["user"]["role"] == "analyst"

    # Duplicate email rejected cleanly
    r_dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "ValidPassword123",
            "full_name": "Duplicate User",
            "accept_terms": True,
        },
    )
    assert r_dup.status_code == 409

    # Self-assigning org_admin on existing org VOLTOPS-IN rejected
    r_esc = client.post(
        "/api/v1/auth/register",
        json={
            "email": f"esc-{suf}@example.com",
            "password": "ValidPassword123",
            "full_name": "Privilege Escalator",
            "role": "org_admin",
            "organization_code": "VOLTOPS-IN",
            "accept_terms": True,
        },
    )
    assert r_esc.status_code == 403


def test_google_oauth_unconfigured_and_verified_rs256_id_token() -> None:
    # Unconfigured server must return honest 503
    unconf = client.post("/api/v1/auth/google", json={"id_token": "dummy.jwt.token"})
    assert unconf.status_code == 503

    # Generate RSA test keypair & sign a genuine RS256 Google OIDC JWT
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()
    suf = uuid.uuid4().hex[:8]
    g_email = f"google-{suf}@example.com"
    client_id = "test-google-client-id.apps.googleusercontent.com"

    now = datetime.now(timezone.utc)
    valid_id_token = jwt.encode(
        {
            "iss": "https://accounts.google.com",
            "aud": client_id,
            "sub": f"google-sub-{suf}",
            "email": g_email,
            "email_verified": True,
            "name": "Google EV Operator",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
        },
        private_key,
        algorithm="RS256",
        headers={"kid": "test-kid-1"},
    )
    unverified_token = jwt.encode(
        {
            "iss": "https://accounts.google.com",
            "aud": client_id,
            "sub": f"google-sub-unv-{suf}",
            "email": f"unv-{suf}@example.com",
            "email_verified": False,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
        },
        private_key,
        algorithm="RS256",
        headers={"kid": "test-kid-1"},
    )

    class _FakeJwkClient:
        def get_signing_key_from_jwt(self, _tok: str):
            return SimpleNamespace(key=public_key)

    settings = get_settings()
    with (
        patch.object(settings, "google_client_id", client_id),
        patch("app.services.google_oauth_service._get_google_jwk_client", return_value=_FakeJwkClient()),
    ):
        prov = client.get("/api/v1/auth/providers")
        assert prov.status_code == 200
        assert prov.json()["google_enabled"] is True

        # Unverified Google account rejected
        r_unv = client.post("/api/v1/auth/google", json={"id_token": unverified_token})
        assert r_unv.status_code == 403

        # Tampered token rejected
        r_bad = client.post("/api/v1/auth/google", json={"id_token": valid_id_token + "tamper"})
        assert r_bad.status_code == 401

        # Valid Google token provisions user & issues VoltOps JWT
        r_ok = client.post("/api/v1/auth/google", json={"id_token": valid_id_token})
        assert r_ok.status_code == 200, r_ok.text
        body = r_ok.json()
        assert body["access_token"]
        assert body["user"]["email"] == g_email
        assert body["user"]["role"] == "analyst"
        assert body["user"]["auth_provider"] == "google"

        # Local password login against a Google-only account returns explicit guidance
        r_pw = client.post("/api/v1/auth/login", json={"email": g_email, "password": "AnyPassword123"})
        assert r_pw.status_code == 400


def test_password_reset_and_email_verification_flows() -> None:
    login_rate_limiter.clear_all()
    auth_service.password_reset_rate_limiter.clear_all()
    suf = uuid.uuid4().hex[:8]
    email = f"reset-{suf}@example.com"

    # Without SMTP configured, forgot-password returns honest 503
    assert client.post("/api/v1/auth/forgot-password", json={"email": email}).status_code == 503

    settings = get_settings()
    _DummySMTP.sent_messages.clear()

    with (
        patch.object(settings, "smtp_host", "localhost"),
        patch.object(settings, "smtp_port", 1025),
        patch.object(settings, "smtp_from_email", "no-reply@voltops.io"),
        patch.object(settings, "smtp_use_tls", False),
        patch.object(settings, "auth_require_email_verification", True),
        patch.object(smtplib, "SMTP", _DummySMTP),
    ):
        # Register while email verification is mandatory: should NOT emit access_token
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": "InitialPassword123",
                "full_name": "Reset Tester",
                "organization_code": f"RST-{suf.upper()}",
                "accept_terms": True,
            },
        )
        assert reg.status_code == 201, reg.text
        reg_json = reg.json()
        assert reg_json["requires_email_verification"] is True
        assert reg_json["verification_sent"] is True
        assert reg_json["access_token"] is None

        # Cannot log in prior to verification
        assert (
            client.post("/api/v1/auth/login", json={"email": email, "password": "InitialPassword123"}).status_code
            == 403
        )

        # Extract real verification token from SMTP message body & verify
        ver_match = re.search(r"/verify-email\?token=([A-Za-z0-9_\-]+)", _DummySMTP.sent_messages[-1])
        assert ver_match is not None
        ver_token = ver_match.group(1)

        assert client.post("/api/v1/auth/verify-email", json={"token": ver_token}).status_code == 200
        # Replay verification token rejected
        assert client.post("/api/v1/auth/verify-email", json={"token": ver_token}).status_code == 400

        # Login now succeeds and issues refresh token
        login_ok = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "InitialPassword123"},
        )
        assert login_ok.status_code == 200
        old_refresh = login_ok.json()["refresh_token"]

        # Forgot password for nonexistent user returns identical neutral 200 (anti-enumeration)
        ghost = client.post("/api/v1/auth/forgot-password", json={"email": f"nobody-{suf}@example.com"})
        assert ghost.status_code == 200

        # Forgot password for real user sends reset email
        fp = client.post("/api/v1/auth/forgot-password", json={"email": email})
        assert fp.status_code == 200
        assert fp.json()["message"] == ghost.json()["message"]

        rst_match = re.search(r"/reset-password\?token=([A-Za-z0-9_\-]+)", _DummySMTP.sent_messages[-1])
        assert rst_match is not None
        raw_reset_token = rst_match.group(1)

        # Reset password succeeds, revokes existing refresh session, updates hash
        rp = client.post(
            "/api/v1/auth/reset-password",
            json={"token": raw_reset_token, "new_password": "UpdatedPassword999"},
        )
        assert rp.status_code == 200
        assert rp.json()["revoked_sessions"] >= 1

        # Reused reset token rejected
        assert (
            client.post(
                "/api/v1/auth/reset-password",
                json={"token": raw_reset_token, "new_password": "AnotherPassword123"},
            ).status_code
            == 400
        )

        # Old refresh token revoked
        assert client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh}).status_code == 401
        # Old password invalid, new password works
        assert client.post("/api/v1/auth/login", json={"email": email, "password": "InitialPassword123"}).status_code == 401
        assert client.post("/api/v1/auth/login", json={"email": email, "password": "UpdatedPassword999"}).status_code == 200

        # Expired reset token rejected
        expired_tok = f"exp-{uuid.uuid4().hex}-expiredtoken"
        with SessionLocal() as db:
            uid = uuid.UUID(login_ok.json()["user"]["id"])
            db.add(
                PasswordResetToken(
                    user_id=uid,
                    token_hash=hash_token(expired_tok),
                    expires_at=datetime.now(timezone.utc) - timedelta(minutes=5),
                )
            )
            db.commit()
        assert (
            client.post(
                "/api/v1/auth/reset-password",
                json={"token": expired_tok, "new_password": "NeverAccepted123"},
            ).status_code
            == 400
        )
