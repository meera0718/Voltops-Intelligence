"""Model artifact serialization & PostgreSQL ml_models registry integration."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
from sqlalchemy import select
from sqlalchemy.orm import Session

from voltops_ml.config import ARTIFACT_DIR, REPO_ROOT


def save_model_artifact(
    *,
    model_name: str,
    version: str,
    pipeline_obj: Any,
    metadata: dict[str, Any],
) -> Path:
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    artifact_path = ARTIFACT_DIR / f"{model_name}__{version}.joblib"
    meta_path = ARTIFACT_DIR / f"{model_name}__{version}.metadata.json"
    joblib.dump(pipeline_obj, artifact_path)
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return artifact_path


def load_model_artifact(artifact_path: str) -> Any:
    path = Path(artifact_path.replace("\\", "/"))
    if not path.is_absolute():
        path = REPO_ROOT / path
    return joblib.load(path)


def register_trained_model(
    db: Session,
    *,
    MlModelCls: Any,
    organization_id: uuid.UUID | None,
    model_name: str,
    version: str,
    algorithm: str,
    training_dataset: str,
    dataset_version: str,
    target_variable: str,
    features: list[str],
    metrics: dict[str, Any],
    artifact_path: str,
    approval_status: str,
    train_rows: int,
    eval_rows: int,
) -> Any:
    existing = db.scalar(
        select(MlModelCls).where(
            MlModelCls.model_name == model_name,
            MlModelCls.version == version,
        )
    )
    if existing is not None:
        return existing

    # Never silently overwrite previously approved models; deprecate older only when new model is APPROVED
    rec = MlModelCls(
        organization_id=organization_id,
        model_name=model_name,
        version=version,
        algorithm=algorithm,
        training_dataset=training_dataset,
        dataset_version=dataset_version,
        target_variable=target_variable,
        features_json=features,
        metrics_json=metrics,
        artifact_path=artifact_path,
        approval_status=approval_status,
        train_rows=train_rows,
        eval_rows=eval_rows,
        trained_at=datetime.now(timezone.utc),
    )
    db.add(rec)
    db.flush()
    return rec
