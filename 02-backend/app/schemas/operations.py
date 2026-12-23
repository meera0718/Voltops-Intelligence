"""Pydantic schemas for tariffs, tariff approval workflow, and optimization runs."""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

TariffApprovalDecision = Literal["VERIFIED", "REJECTED", "PENDING_REVIEW", "EXPIRED"]
ObjectiveMode = Literal[
    "minimize_cost",
    "minimize_demand",
    "minimize_delay",
    "minimize_distance",
    "reduce_degradation",
    "balanced",
]


class TariffPeriodIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    category: Literal["solar", "off_peak", "normal", "peak"]
    start_hour: int = Field(ge=0, le=23)
    end_hour: int = Field(ge=1, le=24)
    energy_rate_per_kwh: Decimal = Field(gt=0, le=100)
    demand_charge_per_kw: Decimal = Field(default=Decimal("0.00"), ge=0, le=2000)
    demand_charge_per_kva: Decimal = Field(default=Decimal("0.00"), ge=0, le=2000)


class TariffCreateRequest(BaseModel):
    depot_id: str | None = None
    code: str = Field(min_length=3, max_length=64)
    name: str = Field(min_length=3, max_length=255)
    consumer_category: str = Field(min_length=2, max_length=120)
    regulator: str = Field(min_length=2, max_length=120)
    source_url: str = Field(min_length=5)
    currency: str = "INR"
    unit: str = "kWh"
    effective_from: date
    effective_to: date | None = None
    tax_rate_pct: Decimal = Field(default=Decimal("0.000"), ge=0, le=50)
    fixed_charge_monthly: Decimal = Field(default=Decimal("0.00"), ge=0, le=100000)
    document_filename: str | None = None
    document_checksum_sha256: str | None = None
    verification_notes: str | None = None
    periods: list[TariffPeriodIn] = Field(min_length=1)


class TariffApprovalRequest(BaseModel):
    decision: TariffApprovalDecision
    notes: str | None = Field(default=None, max_length=1000)
    rejection_reason: str | None = Field(default=None, max_length=500)


class OptimizationRunCreateRequest(BaseModel):
    depot_id: str
    name: str = Field(default="Joint EV Dispatch & ToD Charging Run", min_length=3, max_length=255)
    objective: ObjectiveMode = "balanced"
    depot_power_cap_kw: float | None = Field(default=None, gt=0, le=50000)
    planning_horizon_hours: int = Field(default=12, ge=1, le=24)
    tariff_id: str | None = None
    vehicle_ids: list[str] | None = None
    order_ids: list[str] | None = None
    min_reserve_soc_pct: float = Field(default=15.0, ge=5, le=80)
    require_verified_tariff: bool = True
