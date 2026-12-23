"""Validated historical dataset loaders pulling from PostgreSQL or raw verified CSVs."""
from __future__ import annotations

import pandas as pd
from sqlalchemy import text

from voltops_ml.config import RAW_DATA_DIR


def load_ev_patterns_df() -> pd.DataFrame:
    path = RAW_DATA_DIR / "ev_charging_patterns" / "ev_charging_patterns.csv"
    df = pd.read_csv(path)
    df = df.dropna(
        subset=[
            "Battery Capacity (kWh)",
            "Energy Consumed (kWh)",
            "Distance Driven (since last charge) (km)",
            "State of Charge (Start %)",
            "State of Charge (End %)",
            "Charging Start Time",
        ]
    ).copy()
    df = df[
        (df["State of Charge (Start %)"].between(0, 100))
        & (df["State of Charge (End %)"].between(0, 100))
        & (df["Battery Capacity (kWh)"] > 0)
        & (df["Energy Consumed (kWh)"] > 0)
        & (df["Distance Driven (since last charge) (km)"] > 0)
    ].copy()
    df["start_ts"] = pd.to_datetime(df["Charging Start Time"], errors="coerce", utc=True)
    df = df.dropna(subset=["start_ts"]).sort_values("start_ts").reset_index(drop=True)
    return df


def load_charging_sessions_df(db_engine) -> pd.DataFrame:
    query = text(
        """
        SELECT cs.start_time, cs.duration_minutes, cs.energy_demand_kwh, cs.avg_power_kw,
               COALESCE(cs.charging_type, '0') AS charging_type,
               c.external_charger_id, COALESCE(c.ac_dc_mode, 'AC') AS ac_dc_mode,
               COALESCE(c.location_category, 'unknown') AS location_category
        FROM charging_sessions cs
        JOIN chargers c ON c.id = cs.charger_id
        WHERE cs.duration_minutes > 0 AND cs.energy_demand_kwh > 0
        ORDER BY cs.start_time ASC
        """
    )
    df = pd.read_sql(query, db_engine)
    df["start_time"] = pd.to_datetime(df["start_time"], utc=True)
    return df


def load_delivery_orders_df(db_engine) -> pd.DataFrame:
    query = text(
        """
        SELECT pickup_time, delivery_time, duration_minutes, distance_km,
               pickup_lat, pickup_lng, delivery_lat, delivery_lng,
               COALESCE(region_code, 'CN-JL') AS region_code
        FROM delivery_orders
        WHERE duration_minutes IS NOT NULL AND duration_minutes > 0
          AND distance_km IS NOT NULL AND distance_km > 0
          AND pickup_time IS NOT NULL
        ORDER BY pickup_time ASC
        """
    )
    df = pd.read_sql(query, db_engine)
    df["pickup_time"] = pd.to_datetime(df["pickup_time"], utc=True)
    return df


def load_hourly_energy_df(db_engine) -> pd.DataFrame:
    query = text(
        """
        SELECT hour_timestamp, hour_of_day,
               SUM(total_energy_kwh) AS total_energy_kwh,
               SUM(session_count) AS session_count
        FROM hourly_energy_aggregates
        GROUP BY hour_timestamp, hour_of_day
        ORDER BY hour_timestamp ASC
        """
    )
    df = pd.read_sql(query, db_engine)
    df["hour_timestamp"] = pd.to_datetime(df["hour_timestamp"], utc=True)
    return df
