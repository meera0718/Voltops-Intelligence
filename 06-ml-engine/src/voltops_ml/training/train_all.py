"""End-to-end leakage-free ML training, evaluation, and PostgreSQL registry pipeline."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from voltops_ml.config import MODEL_SPECS, REPO_ROOT
from voltops_ml.data.loader import (
    load_charging_sessions_df,
    load_delivery_orders_df,
    load_ev_patterns_df,
    load_hourly_energy_df,
)
from voltops_ml.evaluation.metrics import compute_regression_metrics
from voltops_ml.features.feature_builders import (
    build_charging_duration_features,
    build_delivery_time_features,
    build_ev_energy_features,
    build_hourly_demand_features,
)
from voltops_ml.registry.model_registry import register_trained_model, save_model_artifact


def _train_and_select(
    *,
    X_train: pd.DataFrame,
    y_train: np.ndarray,
    X_test: pd.DataFrame,
    y_test: np.ndarray,
    feature_names: list[str],
    model_name: str,
    version: str,
    dataset_name: str,
    target_variable: str,
) -> dict[str, Any]:
    # 1. Baseline DummyRegressor
    baseline = DummyRegressor(strategy="median").fit(X_train, y_train)
    base_metrics = compute_regression_metrics(y_test, baseline.predict(X_test))

    candidates: list[tuple[str, Any]] = [
        ("Ridge", Pipeline([("scaler", StandardScaler()), ("reg", Ridge(alpha=1.0))])),
        ("HistGradientBoosting", HistGradientBoostingRegressor(max_depth=5, random_state=42)),
        (
            "XGBRegressor",
            XGBRegressor(
                n_estimators=120,
                max_depth=4,
                learning_rate=0.08,
                subsample=0.85,
                random_state=42,
                n_jobs=2,
            ),
        ),
    ]

    best_name = ""
    best_model = None
    best_metrics: dict[str, float] = {}
    best_mae = float("inf")

    for algo_name, est in candidates:
        est.fit(X_train, y_train)
        preds = est.predict(X_test)
        metrics = compute_regression_metrics(y_test, preds)
        if metrics["mae"] < best_mae:
            best_mae = metrics["mae"]
            best_name = algo_name
            best_model = est
            best_metrics = metrics

    beats_baseline = best_metrics["mae"] < base_metrics["mae"]
    spec = MODEL_SPECS[model_name]
    approval_status = "APPROVED" if (beats_baseline and best_metrics["r2"] >= spec.min_r2_threshold and best_metrics["r2"] > 0) else "REJECTED"

    full_metrics = {
        **best_metrics,
        "baseline_median_mae": base_metrics["mae"],
        "beats_baseline": beats_baseline,
        "threshold_r2": spec.min_r2_threshold,
    }
    metadata = {
        "model_name": model_name,
        "version": version,
        "algorithm": best_name,
        "training_dataset": dataset_name,
        "target_variable": target_variable,
        "features": feature_names,
        "metrics": full_metrics,
        "approval_status": approval_status,
        "train_rows": len(X_train),
        "eval_rows": len(X_test),
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    artifact_path = save_model_artifact(
        model_name=model_name,
        version=version,
        pipeline_obj=best_model,
        metadata=metadata,
    )
    rel_artifact = str(artifact_path.relative_to(REPO_ROOT))
    return {**metadata, "artifact_path": rel_artifact}


def train_all_supported_models(db: Any, MlModelCls: Any, organization_id: uuid.UUID | None) -> list[dict[str, Any]]:
    """Train Models A, B, C, D on verified historical datasets with chronological splits."""
    version = datetime.now(timezone.utc).strftime("v%Y%m%d%H%M")
    results: list[dict[str, Any]] = []
    engine = db.get_bind()

    # Model A: EV Energy Predictor (ev_charging_patterns.csv, chronological split)
    ev_df = load_ev_patterns_df()
    if len(ev_df) >= MODEL_SPECS["ev_energy_predictor"].min_train_rows:
        X, cols = build_ev_energy_features(ev_df)
        y = ev_df["Energy Consumed (kWh)"].astype(float).to_numpy()
        split = int(len(X) * 0.8)
        meta = _train_and_select(
            X_train=X.iloc[:split],
            y_train=y[:split],
            X_test=X.iloc[split:],
            y_test=y[split:],
            feature_names=cols,
            model_name="ev_energy_predictor",
            version=version,
            dataset_name="ev_charging_patterns",
            target_variable="energy_consumed_kwh",
        )
        register_trained_model(
            db,
            MlModelCls=MlModelCls,
            organization_id=organization_id,
            model_name=meta["model_name"],
            version=version,
            algorithm=meta["algorithm"],
            training_dataset=meta["training_dataset"],
            dataset_version="2024-02-24",
            target_variable=meta["target_variable"],
            features=cols,
            metrics=meta["metrics"],
            artifact_path=meta["artifact_path"],
            approval_status=meta["approval_status"],
            train_rows=meta["train_rows"],
            eval_rows=meta["eval_rows"],
        )
        results.append(meta)

    # Model B: Charging Duration Predictor (IEEE charging_sessions, chronological split)
    ses_df = load_charging_sessions_df(engine)
    if len(ses_df) >= MODEL_SPECS["charging_duration_predictor"].min_train_rows:
        X, cols = build_charging_duration_features(ses_df)
        y = ses_df["duration_minutes"].astype(float).to_numpy()
        split = int(len(X) * 0.8)
        meta = _train_and_select(
            X_train=X.iloc[:split],
            y_train=y[:split],
            X_test=X.iloc[split:],
            y_test=y[split:],
            feature_names=cols,
            model_name="charging_duration_predictor",
            version=version,
            dataset_name="ieee_ev_charging",
            target_variable="duration_minutes",
        )
        register_trained_model(
            db,
            MlModelCls=MlModelCls,
            organization_id=organization_id,
            model_name=meta["model_name"],
            version=version,
            algorithm=meta["algorithm"],
            training_dataset=meta["training_dataset"],
            dataset_version="2022-09-30",
            target_variable=meta["target_variable"],
            features=cols,
            metrics=meta["metrics"],
            artifact_path=meta["artifact_path"],
            approval_status=meta["approval_status"],
            train_rows=meta["train_rows"],
            eval_rows=meta["eval_rows"],
        )
        results.append(meta)

    # Model C: Delivery Time Predictor (LaDe delivery_orders, chronological split)
    ord_df = load_delivery_orders_df(engine)
    if len(ord_df) >= MODEL_SPECS["delivery_time_predictor"].min_train_rows:
        X, cols = build_delivery_time_features(ord_df)
        y = ord_df["duration_minutes"].astype(float).to_numpy()
        split = int(len(X) * 0.8)
        meta = _train_and_select(
            X_train=X.iloc[:split],
            y_train=y[:split],
            X_test=X.iloc[split:],
            y_test=y[split:],
            feature_names=cols,
            model_name="delivery_time_predictor",
            version=version,
            dataset_name="delivery_logistics",
            target_variable="duration_minutes",
        )
        register_trained_model(
            db,
            MlModelCls=MlModelCls,
            organization_id=organization_id,
            model_name=meta["model_name"],
            version=version,
            algorithm=meta["algorithm"],
            training_dataset=meta["training_dataset"],
            dataset_version="2023-LaDe-JL",
            target_variable=meta["target_variable"],
            features=cols,
            metrics=meta["metrics"],
            artifact_path=meta["artifact_path"],
            approval_status=meta["approval_status"],
            train_rows=meta["train_rows"],
            eval_rows=meta["eval_rows"],
        )
        results.append(meta)

    # Model D: Hourly Depot Demand Forecaster (hourly_energy_aggregates, chronological split)
    hr_df = load_hourly_energy_df(engine)
    if len(hr_df) >= MODEL_SPECS["hourly_demand_forecaster"].min_train_rows:
        X, y_series, cols = build_hourly_demand_features(hr_df)
        y = y_series.to_numpy()
        split = int(len(X) * 0.8)
        meta = _train_and_select(
            X_train=X.iloc[:split],
            y_train=y[:split],
            X_test=X.iloc[split:],
            y_test=y[split:],
            feature_names=cols,
            model_name="hourly_demand_forecaster",
            version=version,
            dataset_name="ieee_hourly_energy_aggregates",
            target_variable="total_energy_kwh",
        )
        register_trained_model(
            db,
            MlModelCls=MlModelCls,
            organization_id=organization_id,
            model_name=meta["model_name"],
            version=version,
            algorithm=meta["algorithm"],
            training_dataset=meta["training_dataset"],
            dataset_version="2022-09-30",
            target_variable=meta["target_variable"],
            features=cols,
            metrics=meta["metrics"],
            artifact_path=meta["artifact_path"],
            approval_status=meta["approval_status"],
            train_rows=meta["train_rows"],
            eval_rows=meta["eval_rows"],
        )
        results.append(meta)

    db.commit()
    return results
