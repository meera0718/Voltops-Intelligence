"""Repeatable end-to-end VoltOps Intelligence dataset ingestion orchestrator."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
PYTHON_EXE = sys.executable

PIPELINE = [
    "download_datasets.py",
    "inspect_datasets.py",
    "validate_datasets.py",
    "ingest_tariffs.py",
    "ingest_geography.py",
    "ingest_charging_sessions.py",
    "ingest_ev_patterns.py",
    "ingest_logistics.py",
    "verify_database.py",
]


def main() -> None:
    for script in PIPELINE:
        path = SCRIPTS_DIR / script
        print(f"\n=== Running {script} ===")
        res = subprocess.run([PYTHON_EXE, str(path)], check=False)
        if res.returncode != 0:
            raise SystemExit(f"Pipeline failed at {script} with exit code {res.returncode}")
    print("\n=== Full VoltOps Intelligence ingestion pipeline completed successfully ===")


if __name__ == "__main__":
    main()
