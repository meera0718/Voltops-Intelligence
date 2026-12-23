"""Ingest official/documented TNERC EV tariff schedule into energy_tariffs and tariff_periods."""
from __future__ import annotations

import json
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "02-backend"))

from app.core.database import SessionLocal  # noqa: E402
from app.models import EnergyTariff, TariffPeriod  # noqa: E402
from app.services.ingestion_common import (  # noqa: E402
    ensure_canonical_org_and_depots,
    finish_ingestion_run,
    get_or_create_dataset_and_version,
    start_ingestion_run,
)


def main() -> None:
    raw_file = REPO_ROOT / "05-database" / "data" / "raw" / "tnerc_tariffs" / "tnerc_ev_tariff_template.json"
    if not raw_file.exists():
        raise FileNotFoundError(f"Missing tariff file: {raw_file}")

    payload = json.loads(raw_file.read_text(encoding="utf-8"))
    tariffs_data = payload.get("tariffs", [])

    with SessionLocal() as db:
        ids = ensure_canonical_org_and_depots(db)
        org_id = ids["org_id"]
        chennai_depot_id = ids["DEPOT-CHENNAI-01"]

        ds, dv = get_or_create_dataset_and_version(
            db,
            slug="tnerc_tariffs",
            file_path=raw_file,
            row_count=len(tariffs_data),
            columns=["code", "name", "consumer_category", "periods"],
        )
        run = start_ingestion_run(db, ds, dv, len(tariffs_data))

        accepted = 0
        for item in tariffs_data:
            eff_from = date.fromisoformat(payload["effective_from"])
            eff_to = date.fromisoformat(payload["effective_to"]) if payload.get("effective_to") else None
            tariff = db.scalar(
                select(EnergyTariff).where(
                    EnergyTariff.organization_id == org_id,
                    EnergyTariff.code == item["code"],
                    EnergyTariff.effective_from == eff_from,
                )
            )
            if tariff is None:
                tariff = EnergyTariff(
                    organization_id=org_id,
                    depot_id=chennai_depot_id,
                    code=item["code"],
                    name=item["name"],
                    consumer_category=item["consumer_category"],
                    regulator=payload["regulator"],
                    source_url=payload["source_url"],
                    currency=payload["currency"],
                    unit=payload["unit"],
                    effective_from=eff_from,
                    effective_to=eff_to,
                    tax_rate_pct=Decimal(str(item.get("tax_rate_pct", 0.0))),
                    fixed_charge_monthly=Decimal(str(item.get("fixed_charge_monthly", 0.0))),
                    source_dataset_id=ds.id,
                    data_origin="REAL_HISTORICAL_DATA",
                )
                db.add(tariff)
                db.flush()

            for p in item.get("periods", []):
                existing_p = db.scalar(
                    select(TariffPeriod).where(
                        TariffPeriod.tariff_id == tariff.id,
                        TariffPeriod.name == p["name"],
                        TariffPeriod.start_hour == p["start_hour"],
                        TariffPeriod.end_hour == p["end_hour"],
                    )
                )
                if existing_p is None:
                    db.add(
                        TariffPeriod(
                            tariff_id=tariff.id,
                            name=p["name"],
                            category=p["category"],
                            start_hour=int(p["start_hour"]),
                            end_hour=int(p["end_hour"]),
                            energy_rate_per_kwh=Decimal(str(p["energy_rate_per_kwh"])),
                            demand_charge_per_kw=Decimal(str(p["demand_charge_per_kw"])),
                            demand_charge_per_kva=Decimal(str(p["demand_charge_per_kva"])),
                        )
                    )
            accepted += 1

        finish_ingestion_run(db, run, accepted_count=accepted, rejected_count=0, errors=[])
        db.commit()
        print(f"[ingest_tariffs] Completed: {accepted} tariff schedules verified/loaded.")


if __name__ == "__main__":
    main()
