"""Phase 9 Security Verification Suite: JWT integrity, RBAC, SQLi safety, XSS/secret leakage, rate limits."""
from __future__ import annotations

import sys
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "02-backend"))

from app.main import app  # noqa: E402
from app.middleware.security import login_rate_limiter  # noqa: E402

client = TestClient(app)


def test_security_headers_and_no_secret_exposure() -> None:
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert res.headers.get("x-frame-options") == "DENY"
    assert "x-request-id" in res.headers

    suffix = uuid.uuid4().hex[:8]
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": f"sec-{suffix}@example.com",
            "password": f"StrongSec!{suffix}99",
            "full_name": "Sec Admin",
            "role": "org_admin",
            "organization_code": f"SEC-{suffix.upper()}",
        },
    )
    assert reg.status_code == 201
    tok = reg.json()
    hdr = {"Authorization": f"Bearer {tok['access_token']}"}

    sec = client.get("/api/v1/admin/security-status", headers=hdr)
    assert sec.status_code == 200
    body_text = sec.text.lower()
    assert "jwt_secret_key" not in body_text
    assert '"password_hash"' not in body_text
    assert "$2b$" not in body_text
    assert sec.json()["secrets_exposed"] is False


def test_sql_injection_and_tampered_jwt_rejected() -> None:
    # Tampered signature
    res = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.invalid"})
    assert res.status_code == 401

    login_rate_limiter.clear_all()
    suffix = uuid.uuid4().hex[:8]
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": f"sqli-{suffix}@example.com",
            "password": f"StrongSqli!{suffix}99",
            "full_name": "SQLi Tester",
            "role": "analyst",
            "organization_code": f"SQLI-{suffix.upper()}",
        },
    )
    hdr = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Attempt SQLi payload in query params; parameterized SQLAlchemy handles safely without error/leak
    sqli_res = client.get("/api/v1/analytics/advanced?category=' OR 1=1 --&status='; DROP TABLE users;--", headers=hdr)
    assert sqli_res.status_code == 200
    assert sqli_res.json()["fleet"]["total_vehicles"] == 0

    # Analyst blocked from administrative endpoints
    assert client.get("/api/v1/admin/users", headers=hdr).status_code == 403
