"""Tenant-isolated PostgreSQL repository for Phase 5 Financial Intelligence & ROI."""
from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    ChargingSession,
    DailyEnergyAggregate,
    DeliveryOrder,
    Depot,
    EnergyCostRecord,
    EnergyTariff,
    OptimizationMetric,
    OptimizationRun,
    Organization,
    TariffPeriod,
    Vehicle,
)


class FinancialRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_organization(self, organization_id: uuid.UUID) -> Organization | None:
        return self.db.get(Organization, organization_id)

    def list_tariffs(self, organization_id: uuid.UUID) -> tuple[list[EnergyTariff], list[EnergyTariff]]:
        verified = list(
            self.db.scalars(
                select(EnergyTariff)
                .where(
                    EnergyTariff.organization_id == organization_id,
                    EnergyTariff.approval_status == "VERIFIED",
                )
                .order_by(EnergyTariff.effective_from.desc())
            )
        )
        unverified = list(
            self.db.scalars(
                select(EnergyTariff)
                .where(
                    EnergyTariff.organization_id == organization_id,
                    EnergyTariff.approval_status != "VERIFIED",
                )
                .order_by(EnergyTariff.effective_from.desc())
            )
        )
        return verified, unverified

    def cost_by_tariff_period(
        self,
        organization_id: uuid.UUID,
        *,
        depot_uuid: uuid.UUID | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[dict]:
        filters = [EnergyCostRecord.organization_id == organization_id]
        if depot_uuid:
            filters.append(EnergyCostRecord.depot_id == depot_uuid)
        if start_date:
            filters.append(func.date(EnergyCostRecord.billing_hour) >= start_date)
        if end_date:
            filters.append(func.date(EnergyCostRecord.billing_hour) <= end_date)

        rows = self.db.execute(
            select(
                TariffPeriod.name,
                TariffPeriod.category,
                TariffPeriod.energy_rate_per_kwh,
                TariffPeriod.demand_charge_per_kw,
                func.coalesce(func.sum(EnergyCostRecord.energy_kwh), 0.0),
                func.coalesce(func.sum(EnergyCostRecord.energy_cost_amount), 0),
                func.coalesce(func.sum(EnergyCostRecord.demand_cost_amount), 0),
                func.coalesce(func.sum(EnergyCostRecord.total_cost_amount), 0),
            )
            .outerjoin(TariffPeriod, TariffPeriod.id == EnergyCostRecord.tariff_period_id)
            .where(*filters)
            .group_by(
                TariffPeriod.name,
                TariffPeriod.category,
                TariffPeriod.energy_rate_per_kwh,
                TariffPeriod.demand_charge_per_kw,
            )
        ).all()
        return [
            {
                "period_name": r[0] or "Standard Time-of-Day",
                "category": r[1] or "normal",
                "rate_per_kwh": round(float(r[2] or 0.0), 4),
                "demand_charge_per_kw": round(float(r[3] or 0.0), 4),
                "energy_kwh": round(float(r[4] or 0.0), 2),
                "energy_cost": round(float(r[5] or 0.0), 2),
                "demand_cost": round(float(r[6] or 0.0), 2),
                "total_cost": round(float(r[7] or 0.0), 2),
            }
            for r in rows
        ]

    def depot_expenditure(
        self,
        organization_id: uuid.UUID,
        *,
        depot_uuid: uuid.UUID | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[dict]:
        dep_q = select(Depot).where(Depot.organization_id == organization_id)
        if depot_uuid:
            dep_q = dep_q.where(Depot.id == depot_uuid)
        depots = list(self.db.scalars(dep_q.order_by(Depot.code)))

        rows = []
        for d in depots:
            cost_f = [EnergyCostRecord.organization_id == organization_id, EnergyCostRecord.depot_id == d.id]
            if start_date:
                cost_f.append(func.date(EnergyCostRecord.billing_hour) >= start_date)
            if end_date:
                cost_f.append(func.date(EnergyCostRecord.billing_hour) <= end_date)
            stats = self.db.execute(
                select(
                    func.coalesce(func.sum(EnergyCostRecord.energy_kwh), 0.0),
                    func.coalesce(func.sum(EnergyCostRecord.energy_cost_amount), 0),
                    func.coalesce(func.sum(EnergyCostRecord.demand_cost_amount), 0),
                    func.coalesce(func.sum(EnergyCostRecord.total_cost_amount), 0),
                ).where(*cost_f)
            ).one()
            ses_cnt = int(
                self.db.scalar(
                    select(func.count(ChargingSession.id)).where(
                        ChargingSession.organization_id == organization_id,
                        ChargingSession.depot_id == d.id,
                    )
                )
                or 0
            )
            veh_cnt = int(
                self.db.scalar(
                    select(func.count(Vehicle.id)).where(
                        Vehicle.organization_id == organization_id,
                        Vehicle.depot_id == d.id,
                    )
                )
                or 0
            )
            ord_cnt = int(
                self.db.scalar(
                    select(func.count(DeliveryOrder.id)).where(
                        DeliveryOrder.organization_id == organization_id,
                        DeliveryOrder.depot_id == d.id,
                        DeliveryOrder.status == "completed",
                    )
                )
                or 0
            )
            tot_cost = float(stats[3] or 0.0)
            tot_kwh = float(stats[0] or 0.0)
            rows.append(
                {
                    "depot_id": str(d.id),
                    "depot_code": d.code,
                    "depot_name": d.name,
                    "region_code": d.region_code,
                    "energy_kwh": round(tot_kwh, 2),
                    "energy_cost": round(float(stats[1] or 0.0), 2),
                    "demand_cost": round(float(stats[2] or 0.0), 2),
                    "total_cost": round(tot_cost, 2),
                    "cost_per_kwh": round(tot_cost / tot_kwh, 4) if tot_kwh > 0 else 0.0,
                    "session_count": ses_cnt,
                    "cost_per_session": round(tot_cost / ses_cnt, 2) if ses_cnt > 0 else 0.0,
                    "vehicle_count": veh_cnt,
                    "cost_per_vehicle": round(tot_cost / veh_cnt, 2) if veh_cnt > 0 else None,
                    "completed_deliveries": ord_cnt,
                    "cost_per_delivery": round(tot_cost / ord_cnt, 2) if ord_cnt > 0 else None,
                }
            )
        return rows

    def daily_and_monthly_costs(
        self,
        organization_id: uuid.UUID,
        *,
        depot_uuid: uuid.UUID | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> tuple[list[dict], list[dict]]:
        filters = [DailyEnergyAggregate.organization_id == organization_id]
        if depot_uuid:
            filters.append(DailyEnergyAggregate.depot_id == depot_uuid)
        if start_date:
            filters.append(DailyEnergyAggregate.aggregate_date >= start_date)
        if end_date:
            filters.append(DailyEnergyAggregate.aggregate_date <= end_date)
        daily_rows = self.db.execute(
            select(
                DailyEnergyAggregate.aggregate_date,
                func.sum(DailyEnergyAggregate.total_energy_kwh),
                func.sum(DailyEnergyAggregate.total_cost_amount),
                func.max(DailyEnergyAggregate.peak_power_kw),
            )
            .where(*filters)
            .group_by(DailyEnergyAggregate.aggregate_date)
            .order_by(DailyEnergyAggregate.aggregate_date.desc())
            .limit(45)
        ).all()
        daily = [
            {
                "date": r[0].isoformat(),
                "energy_kwh": round(float(r[1] or 0.0), 2),
                "total_cost": round(float(r[2] or 0.0), 2),
                "peak_power_kw": round(float(r[3] or 0.0), 2),
            }
            for r in reversed(daily_rows)
        ]

        monthly_buckets: dict[str, dict] = {}
        for row in self.db.execute(
            select(
                DailyEnergyAggregate.aggregate_date,
                DailyEnergyAggregate.total_energy_kwh,
                DailyEnergyAggregate.total_cost_amount,
                DailyEnergyAggregate.peak_power_kw,
            ).where(*filters)
        ).all():
            ym = row[0].strftime("%Y-%m")
            b = monthly_buckets.setdefault(
                ym, {"month": ym, "energy_kwh": 0.0, "total_cost": 0.0, "peak_power_kw": 0.0}
            )
            b["energy_kwh"] += float(row[1] or 0.0)
            b["total_cost"] += float(row[2] or 0.0)
            b["peak_power_kw"] = max(b["peak_power_kw"], float(row[3] or 0.0))

        monthly = [
            {
                "month": k,
                "energy_kwh": round(v["energy_kwh"], 2),
                "total_cost": round(v["total_cost"], 2),
                "peak_power_kw": round(v["peak_power_kw"], 2),
            }
            for k, v in sorted(monthly_buckets.items())
        ]
        return daily, monthly

    def optimization_roi_runs(
        self,
        organization_id: uuid.UUID,
        *,
        depot_uuid: uuid.UUID | None = None,
    ) -> list[dict]:
        q = select(OptimizationRun).where(
            OptimizationRun.organization_id == organization_id,
            OptimizationRun.feasible.is_(True),
        )
        if depot_uuid:
            q = q.where(OptimizationRun.depot_id == depot_uuid)
        runs = list(self.db.scalars(q.order_by(OptimizationRun.created_at.desc()).limit(10)))
        items = []
        for run in runs:
            metrics = list(
                self.db.scalars(select(OptimizationMetric).where(OptimizationMetric.optimization_run_id == run.id))
            )
            by_type = {m.scenario_type: m for m in metrics}
            base = by_type.get("baseline")
            opt = by_type.get("optimized")
            if not base or not opt:
                continue
            b_cost = float(base.energy_cost)
            o_cost = float(opt.energy_cost)
            savings = round(b_cost - o_cost, 2)
            savings_pct = round((savings / b_cost) * 100.0, 2) if b_cost > 0 else 0.0
            items.append(
                {
                    "run_id": str(run.id),
                    "run_code": run.run_code,
                    "name": run.name,
                    "solver_status": run.solver_status,
                    "created_at": run.created_at.isoformat(),
                    "workload_order_count": opt.workload_order_count,
                    "baseline_energy_cost": round(b_cost, 2),
                    "optimized_energy_cost": round(o_cost, 2),
                    "savings_amount": savings,
                    "savings_pct": savings_pct,
                    "baseline_peak_kw": round(float(base.peak_demand_kw), 2),
                    "optimized_peak_kw": round(float(opt.peak_demand_kw), 2),
                    "peak_reduction_kw": round(float(base.peak_demand_kw) - float(opt.peak_demand_kw), 2),
                    "baseline_cost_per_delivery": round(float(base.cost_per_delivery), 2),
                    "optimized_cost_per_delivery": round(float(opt.cost_per_delivery), 2),
                    "baseline_energy_kwh": round(float(base.total_energy_kwh), 2),
                    "optimized_energy_kwh": round(float(opt.total_energy_kwh), 2),
                    "fleet_utilization_delta_pct": round(float(opt.fleet_utilization_pct) - float(base.fleet_utilization_pct), 2),
                    "charger_utilization_delta_pct": round(float(opt.charger_utilization_pct) - float(base.charger_utilization_pct), 2),
                    "delivery_completion_delta_pct": round(float(opt.delivery_completion_pct) - float(base.delivery_completion_pct), 2),
                }
            )
        return items
