"""Tenant-isolated PostgreSQL repository for Phase 4 Fleet, Depot Energy, Charging & ML Analytics."""
from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Charger,
    ChargingSession,
    DailyEnergyAggregate,
    DeliveryOrder,
    Depot,
    DepotElectricalConfig,
    EnergyCostRecord,
    HourlyEnergyAggregate,
    MlModel,
    MlPrediction,
    Organization,
    Vehicle,
    VehicleAssignment,
    VehicleBatteryReading,
)


class AnalyticsRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_organization(self, organization_id: uuid.UUID) -> Organization | None:
        return self.db.get(Organization, organization_id)

    def resolve_depot(self, organization_id: uuid.UUID, depot_id: str | None) -> Depot | None:
        if not depot_id or depot_id == "all":
            return None
        try:
            d_uuid = uuid.UUID(depot_id)
            return self.db.scalar(
                select(Depot).where(Depot.id == d_uuid, Depot.organization_id == organization_id)
            )
        except ValueError:
            return self.db.scalar(
                select(Depot).where(Depot.code == depot_id, Depot.organization_id == organization_id)
            )

    def fleet_status_breakdown(
        self,
        organization_id: uuid.UUID,
        *,
        depot_uuid: uuid.UUID | None = None,
        category: str | None = None,
        status: str | None = None,
    ) -> list[tuple[str, int]]:
        filters = [Vehicle.organization_id == organization_id]
        if depot_uuid:
            filters.append(Vehicle.depot_id == depot_uuid)
        if category and category != "all":
            filters.append(Vehicle.category == category)
        if status and status != "all":
            filters.append(Vehicle.current_status == status)
        return list(
            self.db.execute(
                select(Vehicle.current_status, func.count(Vehicle.id))
                .where(*filters)
                .group_by(Vehicle.current_status)
            ).all()
        )

    def fleet_category_efficiency(
        self,
        organization_id: uuid.UUID,
        *,
        depot_uuid: uuid.UUID | None = None,
        category: str | None = None,
        status: str | None = None,
    ) -> list[tuple[str, int, float | None, float | None]]:
        filters = [Vehicle.organization_id == organization_id]
        if depot_uuid:
            filters.append(Vehicle.depot_id == depot_uuid)
        if category and category != "all":
            filters.append(Vehicle.category == category)
        if status and status != "all":
            filters.append(Vehicle.current_status == status)
        return list(
            self.db.execute(
                select(
                    Vehicle.category,
                    func.count(Vehicle.id),
                    func.avg(Vehicle.efficiency_kwh_per_km),
                    func.avg(Vehicle.battery_capacity_kwh),
                )
                .where(*filters)
                .group_by(Vehicle.category)
                .order_by(func.count(Vehicle.id).desc())
            ).all()
        )

    def average_battery_soc(
        self,
        organization_id: uuid.UUID,
        *,
        depot_uuid: uuid.UUID | None = None,
    ) -> tuple[float | None, int]:
        q = (
            select(func.avg(VehicleBatteryReading.soc_percent), func.count(VehicleBatteryReading.id))
            .join(Vehicle, Vehicle.id == VehicleBatteryReading.vehicle_id)
            .where(
                Vehicle.organization_id == organization_id,
                VehicleBatteryReading.soc_percent.is_not(None),
            )
        )
        if depot_uuid:
            q = q.where(Vehicle.depot_id == depot_uuid)
        row = self.db.execute(q).one()
        return (round(float(row[0]), 2) if row[0] is not None else None, int(row[1] or 0))

    def delivery_stats(
        self,
        organization_id: uuid.UUID,
        *,
        depot_uuid: uuid.UUID | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> tuple[int, int, float]:
        filters = [DeliveryOrder.organization_id == organization_id]
        if depot_uuid:
            filters.append(DeliveryOrder.depot_id == depot_uuid)
        if start_date:
            filters.append(func.date(DeliveryOrder.created_at) >= start_date)
        if end_date:
            filters.append(func.date(DeliveryOrder.created_at) <= end_date)
        total = int(self.db.scalar(select(func.count(DeliveryOrder.id)).where(*filters)) or 0)
        completed = int(
            self.db.scalar(select(func.count(DeliveryOrder.id)).where(*filters, DeliveryOrder.status == "completed"))
            or 0
        )
        dist = float(
            self.db.scalar(select(func.coalesce(func.sum(DeliveryOrder.distance_km), 0.0)).where(*filters)) or 0.0
        )
        return total, completed, dist

    def assigned_vehicle_count(self, organization_id: uuid.UUID) -> int:
        return int(
            self.db.scalar(
                select(func.count(func.distinct(VehicleAssignment.vehicle_id))).where(
                    VehicleAssignment.organization_id == organization_id
                )
            )
            or 0
        )

    def depot_energy_breakdown(
        self,
        organization_id: uuid.UUID,
        *,
        depot_uuid: uuid.UUID | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[dict]:
        depots_q = select(Depot).where(Depot.organization_id == organization_id)
        if depot_uuid:
            depots_q = depots_q.where(Depot.id == depot_uuid)
        depots = list(self.db.scalars(depots_q.order_by(Depot.code)))

        results = []
        for dep in depots:
            cfg = self.db.scalar(
                select(DepotElectricalConfig)
                .where(DepotElectricalConfig.depot_id == dep.id)
                .order_by(DepotElectricalConfig.effective_from.desc())
                .limit(1)
            )
            ses_f = [ChargingSession.organization_id == organization_id, ChargingSession.depot_id == dep.id]
            if start_date:
                ses_f.append(func.date(ChargingSession.start_time) >= start_date)
            if end_date:
                ses_f.append(func.date(ChargingSession.start_time) <= end_date)
            ses_stats = self.db.execute(
                select(
                    func.count(ChargingSession.id),
                    func.coalesce(func.sum(ChargingSession.energy_demand_kwh), 0.0),
                    func.coalesce(func.avg(ChargingSession.duration_minutes), 0.0),
                    func.coalesce(func.avg(ChargingSession.avg_power_kw), 0.0),
                ).where(*ses_f)
            ).one()

            hr_f = [HourlyEnergyAggregate.organization_id == organization_id, HourlyEnergyAggregate.depot_id == dep.id]
            if start_date:
                hr_f.append(func.date(HourlyEnergyAggregate.hour_timestamp) >= start_date)
            if end_date:
                hr_f.append(func.date(HourlyEnergyAggregate.hour_timestamp) <= end_date)
            hr_stats = self.db.execute(
                select(
                    func.coalesce(func.max(HourlyEnergyAggregate.peak_power_kw), 0.0),
                    func.coalesce(func.avg(HourlyEnergyAggregate.avg_power_kw), 0.0),
                ).where(*hr_f)
            ).one()

            cost_f = [EnergyCostRecord.organization_id == organization_id, EnergyCostRecord.depot_id == dep.id]
            if start_date:
                cost_f.append(func.date(EnergyCostRecord.billing_hour) >= start_date)
            if end_date:
                cost_f.append(func.date(EnergyCostRecord.billing_hour) <= end_date)
            cost_total = float(
                self.db.scalar(select(func.coalesce(func.sum(EnergyCostRecord.total_cost_amount), 0)).where(*cost_f)) or 0.0
            )

            cap_kw = float(cfg.power_limit_kw) if cfg else 0.0
            pf = float(cfg.power_factor) if cfg and cfg.power_factor else 0.94
            peak_kw = float(hr_stats[0] or 0.0)
            avg_kw = float(hr_stats[1] or 0.0)
            apparent_kva = round(peak_kw / pf, 2) if pf > 0 else 0.0
            headroom_kw = round(max(0.0, cap_kw - peak_kw), 2) if cap_kw > 0 else 0.0
            util_pct = round(min(100.0, (avg_kw / cap_kw) * 100.0), 2) if cap_kw > 0 else 0.0

            results.append(
                {
                    "depot_id": str(dep.id),
                    "depot_code": dep.code,
                    "depot_name": dep.name,
                    "region_code": dep.region_code,
                    "session_count": int(ses_stats[0] or 0),
                    "charging_energy_kwh": round(float(ses_stats[1] or 0.0), 2),
                    "avg_duration_minutes": round(float(ses_stats[2] or 0.0), 2),
                    "peak_demand_kw": round(peak_kw, 2),
                    "average_demand_kw": round(avg_kw, 2),
                    "apparent_power_kva": apparent_kva,
                    "power_factor": pf,
                    "configured_power_cap_kw": round(cap_kw, 2),
                    "available_headroom_kw": headroom_kw,
                    "power_utilization_pct": util_pct,
                    "bess_capacity_kwh": float(cfg.bess_capacity_kwh) if cfg else 0.0,
                    "reconstructed_energy_cost": round(cost_total, 2),
                }
            )
        return results

    def charging_status_counts(
        self,
        organization_id: uuid.UUID,
        *,
        depot_uuid: uuid.UUID | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> dict[str, int]:
        filters = [ChargingSession.organization_id == organization_id]
        if depot_uuid:
            filters.append(ChargingSession.depot_id == depot_uuid)
        if start_date:
            filters.append(func.date(ChargingSession.start_time) >= start_date)
        if end_date:
            filters.append(func.date(ChargingSession.start_time) <= end_date)
        rows = self.db.execute(
            select(ChargingSession.status, func.count(ChargingSession.id)).where(*filters).group_by(ChargingSession.status)
        ).all()
        return {str(r[0]): int(r[1]) for r in rows}

    def charger_availability_counts(
        self,
        organization_id: uuid.UUID,
        *,
        depot_uuid: uuid.UUID | None = None,
    ) -> dict[str, int]:
        filters = [Charger.organization_id == organization_id]
        if depot_uuid:
            filters.append(Charger.depot_id == depot_uuid)
        rows = self.db.execute(
            select(Charger.status, func.count(Charger.id)).where(*filters).group_by(Charger.status)
        ).all()
        return {str(r[0]): int(r[1]) for r in rows}

    def hourly_profile(
        self,
        organization_id: uuid.UUID,
        *,
        depot_uuid: uuid.UUID | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[dict[str, float]]:
        filters = [HourlyEnergyAggregate.organization_id == organization_id]
        if depot_uuid:
            filters.append(HourlyEnergyAggregate.depot_id == depot_uuid)
        if start_date:
            filters.append(func.date(HourlyEnergyAggregate.hour_timestamp) >= start_date)
        if end_date:
            filters.append(func.date(HourlyEnergyAggregate.hour_timestamp) <= end_date)
        rows = self.db.execute(
            select(
                HourlyEnergyAggregate.hour_of_day,
                func.coalesce(func.avg(HourlyEnergyAggregate.avg_power_kw), 0.0),
                func.coalesce(func.max(HourlyEnergyAggregate.peak_power_kw), 0.0),
                func.coalesce(func.sum(HourlyEnergyAggregate.total_energy_kwh), 0.0),
                func.coalesce(func.sum(HourlyEnergyAggregate.session_count), 0),
                func.coalesce(func.sum(HourlyEnergyAggregate.total_cost_amount), 0.0),
            )
            .where(*filters)
            .group_by(HourlyEnergyAggregate.hour_of_day)
            .order_by(HourlyEnergyAggregate.hour_of_day)
        ).all()
        by_hr = {int(r[0]): r for r in rows}
        return [
            {
                "hour_of_day": h,
                "avg_demand_kw": round(float(by_hr[h][1]), 2) if h in by_hr else 0.0,
                "peak_demand_kw": round(float(by_hr[h][2]), 2) if h in by_hr else 0.0,
                "total_energy_kwh": round(float(by_hr[h][3]), 2) if h in by_hr else 0.0,
                "session_intervals": int(by_hr[h][4]) if h in by_hr else 0,
                "reconstructed_cost": round(float(by_hr[h][5]), 2) if h in by_hr else 0.0,
            }
            for h in range(24)
        ]

    def daily_series(
        self,
        organization_id: uuid.UUID,
        *,
        depot_uuid: uuid.UUID | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        limit: int = 60,
    ) -> list[dict]:
        filters = [DailyEnergyAggregate.organization_id == organization_id]
        if depot_uuid:
            filters.append(DailyEnergyAggregate.depot_id == depot_uuid)
        if start_date:
            filters.append(DailyEnergyAggregate.aggregate_date >= start_date)
        if end_date:
            filters.append(DailyEnergyAggregate.aggregate_date <= end_date)
        rows = self.db.execute(
            select(
                DailyEnergyAggregate.aggregate_date,
                func.sum(DailyEnergyAggregate.session_count),
                func.sum(DailyEnergyAggregate.total_energy_kwh),
                func.max(DailyEnergyAggregate.peak_power_kw),
                func.sum(DailyEnergyAggregate.total_cost_amount),
            )
            .where(*filters)
            .group_by(DailyEnergyAggregate.aggregate_date)
            .order_by(DailyEnergyAggregate.aggregate_date.desc())
            .limit(limit)
        ).all()
        return [
            {
                "date": r[0].isoformat(),
                "session_count": int(r[1] or 0),
                "total_energy_kwh": round(float(r[2] or 0.0), 2),
                "peak_power_kw": round(float(r[3] or 0.0), 2),
                "reconstructed_cost": round(float(r[4] or 0.0), 2),
            }
            for r in reversed(rows)
        ]

    def recent_ml_models_and_predictions(self, organization_id: uuid.UUID) -> tuple[list[MlModel], list[MlPrediction]]:
        models = list(self.db.scalars(select(MlModel).order_by(MlModel.trained_at.desc())))
        preds = list(
            self.db.scalars(
                select(MlPrediction)
                .where((MlPrediction.organization_id == organization_id) | (MlPrediction.organization_id.is_(None)))
                .order_by(MlPrediction.created_at.desc())
                .limit(20)
            )
        )
        return models, preds
