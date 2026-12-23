"""Phase 5 Financial Intelligence & ROI computation service."""
from __future__ import annotations

import csv
import io
import uuid
from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.repositories.analytics_repository import AnalyticsRepository
from app.repositories.financial_repository import FinancialRepository


def get_financial_intelligence(
    db: Session,
    organization_id: uuid.UUID,
    *,
    depot_id: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict[str, Any]:
    a_repo = AnalyticsRepository(db)
    f_repo = FinancialRepository(db)
    org = f_repo.get_organization(organization_id)
    currency = org.currency if org else "INR"
    depot = a_repo.resolve_depot(organization_id, depot_id)
    depot_uuid = depot.id if depot else None

    verified_tariffs, unverified_tariffs = f_repo.list_tariffs(organization_id)
    tariff_breakdown = f_repo.cost_by_tariff_period(
        organization_id, depot_uuid=depot_uuid, start_date=start_date, end_date=end_date
    )
    depot_expenses = f_repo.depot_expenditure(
        organization_id, depot_uuid=depot_uuid, start_date=start_date, end_date=end_date
    )
    daily_costs, monthly_costs = f_repo.daily_and_monthly_costs(
        organization_id, depot_uuid=depot_uuid, start_date=start_date, end_date=end_date
    )
    roi_runs = f_repo.optimization_roi_runs(organization_id, depot_uuid=depot_uuid)

    total_energy_kwh = round(sum(d["energy_kwh"] for d in depot_expenses), 2)
    total_energy_cost = round(sum(d["energy_cost"] for d in depot_expenses), 2)
    total_demand_cost = round(sum(d["demand_cost"] for d in depot_expenses), 2)
    total_cost = round(sum(d["total_cost"] for d in depot_expenses), 2)
    total_sessions = sum(d["session_count"] for d in depot_expenses)
    total_vehicles = sum(d["vehicle_count"] for d in depot_expenses)
    total_deliveries = sum(d["completed_deliveries"] for d in depot_expenses)

    fixed_monthly = round(sum(float(t.fixed_charge_monthly) for t in verified_tariffs), 2)
    avg_tax_pct = (
        round(sum(float(t.tax_rate_pct) for t in verified_tariffs) / len(verified_tariffs), 3)
        if verified_tariffs
        else 0.0
    )

    latest_roi = roi_runs[0] if roi_runs else None

    return {
        "currency": currency,
        "tariff_governance": {
            "verified_tariff_count": len(verified_tariffs),
            "unverified_tariffs_excluded_count": len(unverified_tariffs),
            "production_tariffs_active": len(verified_tariffs) > 0,
            "fixed_monthly_charges": fixed_monthly,
            "effective_tax_rate_pct": avg_tax_pct,
            "tariffs": [
                {
                    "id": str(t.id),
                    "code": t.code,
                    "name": t.name,
                    "regulator": t.regulator,
                    "currency": t.currency,
                    "effective_from": t.effective_from.isoformat(),
                    "effective_to": t.effective_to.isoformat() if t.effective_to else None,
                    "approval_status": t.approval_status,
                    "fixed_charge_monthly": float(t.fixed_charge_monthly),
                    "tax_rate_pct": float(t.tax_rate_pct),
                }
                for t in verified_tariffs
            ],
        },
        "summary": {
            "total_energy_kwh": total_energy_kwh,
            "total_energy_cost": total_energy_cost,
            "total_demand_cost": total_demand_cost,
            "total_expenditure": total_cost,
            "cost_per_kwh": round(total_cost / total_energy_kwh, 4) if total_energy_kwh > 0 else 0.0,
            "cost_per_charging_session": round(total_cost / total_sessions, 2) if total_sessions > 0 else 0.0,
            "cost_per_vehicle": round(total_cost / total_vehicles, 2) if total_vehicles > 0 else None,
            "cost_per_delivery": round(total_cost / total_deliveries, 2) if total_deliveries > 0 else None,
            "completed_deliveries": total_deliveries,
            "total_sessions": total_sessions,
            "data_origin": "RECONSTRUCTED_DATA" if verified_tariffs else "DATA_UNAVAILABLE",
        },
        "tariff_period_breakdown": tariff_breakdown,
        "depot_expenditure": depot_expenses,
        "daily_cost_trends": daily_costs,
        "monthly_cost_trends": monthly_costs,
        "roi_analysis": {
            "status": "CALCULATED" if latest_roi else "OPTIMIZATION_NOT_YET_RUN",
            "latest_comparison": latest_roi,
            "history": roi_runs,
        },
    }


def export_financial_report_csv(
    db: Session,
    organization_id: uuid.UUID,
    *,
    depot_id: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> str:
    data = get_financial_intelligence(
        db, organization_id, depot_id=depot_id, start_date=start_date, end_date=end_date
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    currency = data["currency"]
    writer.writerow(
        [
            "Depot Code",
            "Depot Name",
            "Region",
            "Energy (kWh)",
            f"Energy Cost ({currency})",
            f"Demand Cost ({currency})",
            f"Total Cost ({currency})",
            f"Cost per kWh ({currency})",
            f"Cost per Session ({currency})",
            f"Cost per Delivery ({currency})",
        ]
    )
    for row in data["depot_expenditure"]:
        writer.writerow(
            [
                row["depot_code"],
                row["depot_name"],
                row["region_code"] or "",
                row["energy_kwh"],
                row["energy_cost"],
                row["demand_cost"],
                row["total_cost"],
                row["cost_per_kwh"],
                row["cost_per_session"],
                row["cost_per_delivery"] if row["cost_per_delivery"] is not None else "N/A",
            ]
        )
    return buf.getvalue()
