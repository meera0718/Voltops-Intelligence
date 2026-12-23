"""Deterministic feature engineering for energy, charging, delivery, and hourly demand models."""
from __future__ import annotations

import pandas as pd


def build_ev_energy_features(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    out = pd.DataFrame(
        {
            "distance_km": df["Distance Driven (since last charge) (km)"].astype(float),
            "battery_capacity_kwh": df["Battery Capacity (kWh)"].astype(float),
            "temperature_c": df["Temperature (°C)"].fillna(22.0).astype(float),
            "vehicle_age_years": df["Vehicle Age (years)"].fillna(2.0).astype(float),
            "start_soc_pct": df["State of Charge (Start %)"].astype(float),
        }
    )
    return out, list(out.columns)


def build_charging_duration_features(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    ts = pd.to_datetime(df["start_time"], utc=True)
    out = pd.DataFrame(
        {
            "energy_demand_kwh": df["energy_demand_kwh"].astype(float),
            "start_hour": ts.dt.hour.astype(float),
            "start_dayofweek": ts.dt.day_of_week.astype(float),
            "is_dc": (df["ac_dc_mode"].astype(str).str.upper() == "DC").astype(float),
            "charging_type_code": pd.to_numeric(df["charging_type"], errors="coerce").fillna(0.0),
        }
    )
    return out, list(out.columns)


def build_delivery_time_features(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    ts = pd.to_datetime(df["pickup_time"], utc=True)
    out = pd.DataFrame(
        {
            "distance_km": df["distance_km"].astype(float),
            "pickup_hour": ts.dt.hour.astype(float),
            "pickup_dayofweek": ts.dt.day_of_week.astype(float),
            "pickup_lat": df["pickup_lat"].astype(float),
            "pickup_lng": df["pickup_lng"].astype(float),
            "delivery_lat": df["delivery_lat"].astype(float),
            "delivery_lng": df["delivery_lng"].astype(float),
        }
    )
    return out, list(out.columns)


def build_hourly_demand_features(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, list[str]]:
    sorted_df = df.sort_values("hour_timestamp").reset_index(drop=True).copy()
    ts = pd.to_datetime(sorted_df["hour_timestamp"], utc=True)
    sorted_df["lag_1h"] = sorted_df["total_energy_kwh"].shift(1)
    sorted_df["lag_24h"] = sorted_df["total_energy_kwh"].shift(24)
    sorted_df["rolling_24h"] = sorted_df["total_energy_kwh"].shift(1).rolling(24).mean()
    sorted_df["hour_of_day_f"] = ts.dt.hour.astype(float)
    sorted_df["day_of_week_f"] = ts.dt.day_of_week.astype(float)
    sorted_df["is_weekend"] = (ts.dt.day_of_week >= 5).astype(float)
    clean = sorted_df.dropna(subset=["lag_1h", "lag_24h", "rolling_24h"]).reset_index(drop=True)
    cols = ["lag_1h", "lag_24h", "rolling_24h", "hour_of_day_f", "day_of_week_f", "is_weekend"]
    return clean[cols], clean["total_energy_kwh"].astype(float), cols
