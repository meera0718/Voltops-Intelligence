"""Check Python, Node.js, Git, Docker, and required Python packages."""
from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys

REQUIRED_PKGS = [
    "fastapi",
    "sqlalchemy",
    "alembic",
    "psycopg",
    "ortools",
    "simpy",
    "sklearn",
    "xgboost",
    "joblib",
    "pandas",
    "numpy",
    "pytest",
]


def main() -> None:
    print(f"Python: {sys.version.split()[0]}")
    for cmd in ("node", "npm", "git", "docker"):
        path = shutil.which(cmd)
        print(f"CLI {cmd}: {'OK (' + path + ')' if path else 'MISSING'}")

    missing = [p for p in REQUIRED_PKGS if importlib.util.find_spec(p) is None]
    if missing:
        print(f"Missing Python packages: {missing}")
        raise SystemExit(1)
    print("All required Python packages verified.")
    res = subprocess.run([sys.executable, "-c", "import ortools, simpy, sklearn, xgboost; print('Core engines OK')"], check=False)
    raise SystemExit(res.returncode)


if __name__ == "__main__":
    main()
