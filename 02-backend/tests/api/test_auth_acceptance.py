"""Authentication & Session Acceptance Tests (Stage 2).

Covers:
1. Backend health endpoint
2. Database connectivity
3. Valid login + CORS header presence
4. Invalid login (wrong password / unknown email)
5. Missing email (422)
6. Missing password (422)
7. Expired access token (401)
8. Refresh-token rotation flow + reuse rejection
9. Logout & refresh-token revocation
10. Protected route access with valid JWT
11. Unauthorized access without token
12. Frontend API schema alignment check (UserResponse / TokenResponse + rate limit)
"""
from __future__ import annotations

import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "02-backend"))

from app.core.config import get_settings  # noqa: E402
from app.main import app  # noqa: E402
from app.middleware.security import login_rate_limiter  # noqa: E402

client = TestClient(app)


def test_health_and_database_connectivity() -> None:
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "healthy"
    assert body["database"] == "connected"


def test_auth_full_lifecycle_acceptance() -> None:
    login_rate_limiter.clear_all()
    suffix = uuid.uuid4().hex[:8]
    email = f"auth-accept-{suffix}@example.com"
    password = f"VoltOps!{suffix}99"
    org_code = f"AUTH-ACCEPT-{suffix.upper()}"

    # 11. Unauthorized protected route access
    unauth = client.get("/api/v1/auth/me")
    assert unauth.status_code == 401

    # Register fresh user
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": "Auth Acceptance Admin",
            "role": "org_admin",
            "organization_code": org_code,
            "organization_name": "Acceptance Test Org",
        },
        headers={"Origin": "http://localhost:5173"},
    )
    assert reg.status_code == 201
    assert reg.headers.get("access-control-allow-origin") == "http://localhost:5173"

    # 5 & 6. Missing email and missing password validation (422)
    assert client.post("/api/v1/auth/login", json={"password": password}).status_code == 422
    assert client.post("/api/v1/auth/login", json={"email": email}).status_code == 422

    # 4. Invalid credentials
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "wrong-password-123"},
        headers={"Origin": "http://localhost:5173"},
    )
    assert bad_login.status_code == 401
    assert bad_login.headers.get("access-control-allow-origin") == "http://localhost:5173"

    # 3. Login with valid credentials
    good_login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
        headers={"Origin": "http://localhost:5173"},
    )
    assert good_login.status_code == 200
    assert good_login.headers.get("access-control-allow-origin") == "http://localhost:5173"
    tok = good_login.json()
    assert tok["token_type"] == "bearer"
    assert tok["access_token"]
    assert tok["refresh_token"]
    assert tok["user"]["email"] == email

    # 10. Protected route access (/auth/me & /depots)
    hdr = {"Authorization": f"Bearer {tok['access_token']}"}
    me = client.get("/api/v1/auth/me", headers=hdr)
    assert me.status_code == 200
    assert me.json()["role"] == "org_admin"
    assert client.get("/api/v1/depots", headers=hdr).status_code == 200

    # 7. Expired access token rejected
    settings = get_settings()
    expired_payload = {
        "sub": tok["user"]["id"],
        "org_id": tok["user"]["organization_id"],
        "email": email,
        "role": "org_admin",
        "type": "access",
        "iat": int((datetime.now(timezone.utc) - timedelta(hours=2)).timestamp()),
        "exp": int((datetime.now(timezone.utc) - timedelta(minutes=5)).timestamp()),
    }
    expired_jwt = jwt.encode(expired_payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_jwt}"}).status_code == 401

    # 8. Refresh-token rotation flow
    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": tok["refresh_token"]})
    assert refreshed.status_code == 200
    tok2 = refreshed.json()
    assert tok2["refresh_token"] != tok["refresh_token"]
    # Old refresh token cannot be reused
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": tok["refresh_token"]}).status_code == 401

    # 9. Logout revokes new refresh token
    out = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": tok2["refresh_token"]},
        headers={"Authorization": f"Bearer {tok2['access_token']}"},
    )
    assert out.status_code == 200
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": tok2["refresh_token"]}).status_code == 401


def test_login_rate_limiting_triggers_after_threshold() -> None:
    login_rate_limiter.clear_all()
    email = f"ratelimit-{uuid.uuid4().hex[:6]}@example.com"
    for _ in range(login_rate_limiter.max_failures):
        res = client.post("/api/v1/auth/login", json={"email": email, "password": "bad"})
        assert res.status_code == 401
    blocked = client.post("/api/v1/auth/login", json={"email": email, "password": "bad"})
    assert blocked.status_code == 429
    login_rate_limiter.clear_all()
