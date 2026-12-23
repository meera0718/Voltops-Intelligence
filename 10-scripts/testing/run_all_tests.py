"""Run full monorepo test suite (Optimization, Simulation, ML, Backend, Frontend)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PYTEST_EXE = Path(sys.executable).parent / "pytest.exe"
if not PYTEST_EXE.exists():
    PYTEST_EXE = Path("pytest")


def main() -> None:
    targets = [
        str(REPO_ROOT / "03-optimization-engine" / "tests" / "test_optimizer_unit.py"),
        str(REPO_ROOT / "04-simulation-engine" / "tests" / "test_simulation_unit.py"),
        str(REPO_ROOT / "06-ml-engine" / "tests" / "test_ml_unit.py"),
        str(REPO_ROOT / "08-testing" / "backend" / "test_api_and_ingestion.py"),
        str(REPO_ROOT / "08-testing" / "backend" / "test_phase2_integration.py"),
        str(REPO_ROOT / "08-testing" / "integration" / "test_full_system_acceptance.py"),
    ]
    existing = [t for t in targets if Path(t).exists()]
    res = subprocess.run([str(PYTEST_EXE), *existing, "-v"], check=False)
    if res.returncode != 0:
        raise SystemExit(res.returncode)

    fe_res = subprocess.run(["npm", "run", "test"], cwd=str(REPO_ROOT / "01-frontend"), shell=True, check=False)
    raise SystemExit(fe_res.returncode)


if __name__ == "__main__":
    main()
