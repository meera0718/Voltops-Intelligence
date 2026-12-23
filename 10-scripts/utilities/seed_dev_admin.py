"""CLI wrapper to seed an initial VoltOps development administrator account.

Usage:
    set VOLTOPS_DEV_ADMIN_EMAIL=admin@example.com
    set VOLTOPS_DEV_ADMIN_PASSWORD=<your-dev-password>
    02-backend/.venv/Scripts/python.exe 10-scripts/utilities/seed_dev_admin.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "05-database" / "seeds" / "development"))

from seed_dev_users import seed_development_admin  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed an initial VoltOps development admin user.")
    parser.add_argument("--email", help="Admin email (or set VOLTOPS_DEV_ADMIN_EMAIL)")
    parser.add_argument("--password", help="Admin password (or set VOLTOPS_DEV_ADMIN_PASSWORD)")
    parser.add_argument("--role", default="org_admin", help="User role (default: org_admin)")
    parser.add_argument("--org-code", default="VOLTOPS-IN", help="Organization code (default: VOLTOPS-IN)")
    args = parser.parse_args()

    result = seed_development_admin(
        email=args.email,
        password=args.password,
        role=args.role,
        organization_code=args.org_code,
    )
    print(
        f"Seeded user={result['email']} role={result['role']} "
        f"org={result['organization_code']} created={result['created']}"
    )
    if result["generated_temporary_password"]:
        print(
            "One-time generated development password (store safely, not saved to repository): "
            f"{result['generated_temporary_password']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
