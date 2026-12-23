"""Unit tests for RBAC role equivalence, permissions matrix, bcrypt hashing, and rate limiting."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi import HTTPException

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "02-backend"))

from app.core.security import hash_password, hash_token, verify_password  # noqa: E402
from app.dependencies.auth import permissions_for_role  # noqa: E402
from app.middleware.security import LoginRateLimiter  # noqa: E402


def test_rbac_permission_boundaries() -> None:
    assert "platform:admin" in permissions_for_role("super_admin")
    assert "users:manage" in permissions_for_role("org_admin")
    assert "platform:admin" not in permissions_for_role("org_admin")
    assert "orders:write" in permissions_for_role("fleet_manager")
    assert "users:manage" not in permissions_for_role("fleet_manager")
    assert "tariff:approve" in permissions_for_role("depot_manager")
    assert "analytics:read" in permissions_for_role("analyst")
    assert "users:manage" not in permissions_for_role("analyst")


def test_password_and_token_hashing() -> None:
    hashed = hash_password("SecurePass#2026")
    assert hashed != "SecurePass#2026"
    assert verify_password("SecurePass#2026", hashed) is True
    assert verify_password("WrongPass", hashed) is False
    assert len(hash_token("sample-refresh-token")) == 64


def test_login_rate_limiter_enforces_window() -> None:
    limiter = LoginRateLimiter(max_failures=3, window_seconds=60)
    limiter.check_allowed("test@example.com")
    limiter.record_failure("test@example.com")
    limiter.record_failure("test@example.com")
    limiter.record_failure("test@example.com")
    with pytest.raises(HTTPException) as exc:
        limiter.check_allowed("test@example.com")
    assert exc.value.status_code == 429
    limiter.reset("test@example.com")
    limiter.check_allowed("test@example.com")
