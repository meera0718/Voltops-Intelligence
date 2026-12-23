"""Train, evaluate, and register all supported ML models in PostgreSQL."""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "02-backend"))
sys.path.insert(0, str(REPO_ROOT / "06-ml-engine" / "src"))

from sqlalchemy import select  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.models import MlModel, Organization  # noqa: E402
from voltops_ml.training.train_all import train_all_supported_models  # noqa: E402


def main() -> None:
    with SessionLocal() as db:
        org = db.scalar(select(Organization).where(Organization.code == "VOLTOPS-IN"))
        results = train_all_supported_models(db, MlModel, org.id if org else None)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
