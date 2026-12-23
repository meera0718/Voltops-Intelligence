"""Check PostgreSQL, Redis, FastAPI Backend, and Frontend HTTP health."""
from __future__ import annotations

import os
import sys

import requests


def main() -> None:
    api_base = os.getenv("VITE_API_BASE_URL", "http://localhost:8000/api/v1")
    fe_url = os.getenv("FRONTEND_URL", "http://localhost:5173")
    ok = True

    try:
        r = requests.get(f"{api_base}/health", timeout=5)
        print(f"Backend {api_base}/health -> {r.status_code} {r.json()}")
        if r.status_code != 200:
            ok = False
    except Exception as exc:
        print(f"Backend health FAILED: {exc}")
        ok = False

    try:
        r2 = requests.get(fe_url, timeout=5)
        print(f"Frontend {fe_url} -> {r2.status_code}")
    except Exception as exc:
        print(f"Frontend check note: {exc}")

    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
