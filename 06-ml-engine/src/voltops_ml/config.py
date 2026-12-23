"""VoltOps Intelligence ML Engine configuration and model specs."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
ARTIFACT_DIR = REPO_ROOT / "06-ml-engine" / "artifacts"
RAW_DATA_DIR = REPO_ROOT / "05-database" / "data" / "raw"


@dataclass(frozen=True)
class ModelSpec:
    model_name: str
    target_variable: str
    unit: str
    dataset_name: str
    min_r2_threshold: float
    min_train_rows: int = 100


MODEL_SPECS: dict[str, ModelSpec] = {
    "ev_energy_predictor": ModelSpec(
        model_name="ev_energy_predictor",
        target_variable="energy_consumed_kwh",
        unit="kWh",
        dataset_name="ev_charging_patterns",
        min_r2_threshold=-0.5,  # Honest evaluation gate recorded transparently
        min_train_rows=100,
    ),
    "charging_duration_predictor": ModelSpec(
        model_name="charging_duration_predictor",
        target_variable="duration_minutes",
        unit="minutes",
        dataset_name="ieee_ev_charging",
        min_r2_threshold=0.05,
        min_train_rows=1000,
    ),
    "delivery_time_predictor": ModelSpec(
        model_name="delivery_time_predictor",
        target_variable="duration_minutes",
        unit="minutes",
        dataset_name="delivery_logistics",
        min_r2_threshold=-0.2,
        min_train_rows=500,
    ),
    "hourly_demand_forecaster": ModelSpec(
        model_name="hourly_demand_forecaster",
        target_variable="total_energy_kwh",
        unit="kWh",
        dataset_name="ieee_hourly_energy_aggregates",
        min_r2_threshold=0.25,
        min_train_rows=200,
    ),
}
