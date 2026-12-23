"""API Contract Tests verifying /api/v1 OpenAPI route coverage and zero duplicate routes."""
from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "02-backend"))

from app.main import app  # noqa: E402


def test_openapi_schema_has_expected_routes_and_no_duplicates() -> None:
    schema = app.openapi()
    paths = set(schema["paths"].keys())

    seen: list[tuple[str, tuple[str, ...]]] = []
    for route in app.router.routes:
        methods = tuple(sorted(getattr(route, "methods", set()) or set()))
        path = getattr(route, "path", "")
        if path.startswith("/api/v1"):
            sig = (path, methods)
            assert sig not in seen, f"Duplicate route signature: {sig}"
            seen.append(sig)

    for expected in (
        "/api/v1/health",
        "/api/v1/auth/login",
        "/api/v1/auth/register",
        "/api/v1/analytics/advanced",
        "/api/v1/analytics/financial-intelligence",
        "/api/v1/scenarios/execute",
        "/api/v1/admin/users",
        "/api/v1/admin/audit-logs",
        "/api/v1/reports/generate",
    ):
        assert expected in paths, f"Missing expected endpoint: {expected}"
