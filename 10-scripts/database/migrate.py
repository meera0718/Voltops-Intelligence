"""Run Alembic migrations cleanly against configured PostgreSQL database."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_EXE = Path(sys.executable).parent / "alembic.exe"
if not ALEMBIC_EXE.exists():
    ALEMBIC_EXE = Path("alembic")


def main() -> None:
    res = subprocess.run(
        [str(ALEMBIC_EXE), "-c", str(REPO_ROOT / "02-backend" / "alembic.ini"), "upgrade", "head"],
        check=False,
    )
    raise SystemExit(res.returncode)


if __name__ == "__main__":
    main()
