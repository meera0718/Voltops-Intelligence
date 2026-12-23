# VoltOps Intelligence Security Guide

## 1. Authentication & Session Controls
- **Password Hashing:** `bcrypt` with cost factor 12 (`02-backend/app/core/security.py`).
- **JWT Access Tokens:** Signed HMAC-SHA256 tokens carrying `sub`, `org_id`, `email`, `role`, `type="access"`, `iat`, and `exp`.
- **Refresh Tokens:** Cryptographic `secrets.token_urlsafe(48)` stored hashed (SHA-256) in `refresh_tokens`, rotated on every `/api/v1/auth/refresh`, and revocable individually via `/api/v1/admin/sessions/{id}/revoke` or `/api/v1/auth/logout`.
- **Rate Limiting:** `LoginRateLimiter` enforces sliding-window HTTP `429` lockouts on repeated failed logins.

## 2. Role-Based Access Control (RBAC) & Multi-Tenancy
- Supported enterprise roles: `super_admin`, `org_admin`, `fleet_manager`, `depot_manager`, and `analyst`.
- All operational, financial, scenario, and administrative queries filter strictly by `current_user.organization_id`.
- Security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `X-Request-ID`) are injected globally via `SecurityHeadersMiddleware`.
- CORS-safe `SQLAlchemyError` exception handler ensures database outages return structured JSON `503` without exposing tracebacks or credentials.
