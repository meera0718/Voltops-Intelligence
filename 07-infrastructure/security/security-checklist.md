# VoltOps Intelligence Security & Secrets Checklist

1. **No Committed Credentials:** `.env`, `*.pem`, `*.key`, and `.kaggle/kaggle.json` are excluded in `.gitignore` and `.dockerignore`.
2. **Database Isolation:** PostgreSQL and Redis bind to configured host ports cleanly; production Compose/firewall rules must restrict direct DB access to private networks.
3. **JWT & Password Hashing:** Passwords hashed via `bcrypt` (cost factor 12); JWT HS256 access tokens + SHA-256 hashed rotating refresh tokens (`refresh_tokens`).
4. **RBAC & Multi-Tenant Enforcement:** Mutating endpoints enforce `require_roles(...)` and filter strictly by `current_user.organization_id`.
5. **Tariff Governance:** Only `VERIFIED` tariffs can be selected for production optimization calculations.
