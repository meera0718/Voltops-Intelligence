"""SimPy discrete-event EV Fleet & Depot Digital Twin with Chaos Mode & Re-Optimization."""
from __future__ import annotations

import math
import random
from typing import Any, Callable

import simpy

from voltops_simulation.config import (
    ChaosEventSpec,
    SimEventLog,
    SimOrderSpec,
    SimulationConfig,
    SimulationResult,
)
from voltops_simulation.entities.twin_entities import (
    SimChargerDevice,
    SimChargingBay,
    SimEnergyAssets,
    SimOrderState,
    SimVehicleState,
)


class DepotDigitalTwin:
    """Discrete-event SimPy digital twin supporting pause, resume, step, reset, and chaos injection."""

    def __init__(
        self,
        config: SimulationConfig,
        reoptimizer_fn: Callable[[list[SimVehicleState], list[SimOrderState], list[SimChargerDevice], float], dict[str, Any]] | None = None,
    ) -> None:
        self.config = config
        self.reoptimizer_fn = reoptimizer_fn
        self.reset()

    def reset(self) -> None:
        self.env = simpy.Environment()
        self.rng = random.Random(self.config.random_seed)
        self.status = "IDLE"
        self.paused = False
        self.total_minutes = self.config.duration_hours * 60.0
        self.reoptimization_triggered = False
        self.reoptimization_summary: dict[str, Any] | None = None

        self.vehicles: dict[str, SimVehicleState] = {
            v.vehicle_id: SimVehicleState(
                vehicle_id=v.vehicle_id,
                code=v.code,
                battery_capacity_kwh=v.battery_capacity_kwh,
                soc_pct=v.initial_soc_pct,
                efficiency_kwh_per_km=v.efficiency_kwh_per_km,
                max_charging_power_kw=v.max_charging_power_kw,
            )
            for v in self.config.vehicles
        }
        self.chargers: dict[str, SimChargerDevice] = {
            c.charger_id: SimChargerDevice(
                charger_id=c.charger_id,
                code=c.code,
                bay_id=c.bay_id,
                max_power_kw=c.max_power_kw,
                efficiency=c.efficiency,
            )
            for c in self.config.chargers
        }
        self.bays: dict[str, SimChargingBay] = {
            c.bay_id: SimChargingBay(bay_id=c.bay_id, charger_id=c.charger_id)
            for c in self.config.chargers
        }
        self.orders: list[SimOrderState] = [
            SimOrderState(
                order_id=o.order_id,
                code=o.code,
                distance_km=o.distance_km,
                scheduled_minute=o.scheduled_minute,
            )
            for o in self.config.orders
        ]
        self.assets = SimEnergyAssets(
            solar_peak_kw=self.config.solar_peak_kw,
            bess_capacity_kwh=self.config.bess_capacity_kwh,
            bess_soc_kwh=self.config.bess_capacity_kwh * 0.5,
            bess_max_power_kw=self.config.bess_max_power_kw,
            current_depot_power_cap_kw=self.config.depot_power_cap_kw,
        )
        self.events: list[SimEventLog] = []
        self.charger_resource = simpy.Resource(self.env, capacity=max(1, len(self.chargers)))
        self.total_charging_sessions = 0
        self.total_grid_energy_kwh = 0.0
        self.total_energy_cost_inr = 0.0
        self.peak_grid_kw = 0.0

        # Schedule processes in SimPy
        self.env.process(self._dispatch_and_meter_loop())
        for chaos in self.config.chaos_events:
            self.env.process(self._chaos_event_process(chaos))

    def pause(self) -> None:
        self.paused = True
        self.status = "PAUSED"

    def resume(self) -> None:
        self.paused = False
        self.status = "RUNNING"

    def step(self, minutes: float | None = None) -> SimulationResult:
        step_size = minutes or float(self.config.interval_minutes)
        target = min(self.total_minutes, self.env.now + step_size)
        self.status = "RUNNING"
        self.env.run(until=target)
        if self.env.now >= self.total_minutes:
            self.status = "COMPLETED"
        return self.build_result()

    def run(self) -> SimulationResult:
        self.status = "RUNNING"
        self.paused = False
        self.env.run(until=self.total_minutes)
        self.status = "COMPLETED"
        return self.build_result()

    def _rate_for_minute(self, sim_minute: float) -> float:
        hour = int((sim_minute // 60) % 24)
        base = self.config.hourly_rates_inr.get(hour, 8.10)
        return round(base * self.assets.tariff_multiplier, 4)

    def _solar_kw_at(self, sim_minute: float) -> float:
        if self.assets.solar_peak_kw <= 0:
            return 0.0
        hour = (sim_minute / 60.0) % 24.0
        if 7.0 <= hour <= 17.0:
            angle = math.pi * (hour - 7.0) / 10.0
            return round(self.assets.solar_peak_kw * math.sin(angle), 2)
        return 0.0

    def _dispatch_and_meter_loop(self):
        dt = float(self.config.interval_minutes)
        dt_hours = dt / 60.0
        while True:
            now = float(self.env.now)
            # 1. Dispatch pending orders ready at `now`
            for order in self.orders:
                if order.status != "pending" or order.scheduled_minute > now:
                    continue
                avail = [
                    v
                    for v in self.vehicles.values()
                    if v.status == "available"
                    and (v.soc_pct / 100.0 * v.battery_capacity_kwh)
                    > (order.distance_km * v.efficiency_kwh_per_km * self.assets.traffic_energy_multiplier + 0.15 * v.battery_capacity_kwh)
                ]
                if avail:
                    veh = max(avail, key=lambda x: x.soc_pct)
                    order.status = "assigned"
                    order.assigned_vehicle_id = veh.vehicle_id
                    self.env.process(self._execute_delivery_and_charge(veh, order))

            # 2. Compute interval depot power balance (charging + solar + BESS)
            active_load_kw = sum(
                min(c.max_power_kw, 50.0)
                for c in self.chargers.values()
                if c.status == "active"
            )
            solar_kw = self._solar_kw_at(now)
            bess_discharge_kw = 0.0
            if active_load_kw > self.assets.current_depot_power_cap_kw and self.assets.bess_soc_kwh > 0:
                deficit_kw = active_load_kw - self.assets.current_depot_power_cap_kw
                bess_discharge_kw = min(deficit_kw, self.assets.bess_max_power_kw, self.assets.bess_soc_kwh / dt_hours)
                self.assets.bess_soc_kwh = max(0.0, self.assets.bess_soc_kwh - bess_discharge_kw * dt_hours)

            net_grid_kw = max(0.0, min(self.assets.current_depot_power_cap_kw, active_load_kw - solar_kw - bess_discharge_kw))
            grid_kwh = net_grid_kw * dt_hours
            rate = self._rate_for_minute(now)
            self.total_grid_energy_kwh += grid_kwh
            self.total_energy_cost_inr += grid_kwh * rate
            self.peak_grid_kw = max(self.peak_grid_kw, net_grid_kw)

            self.assets.timeline_points.append(
                {
                    "sim_minute": now,
                    "active_load_kw": round(active_load_kw, 2),
                    "solar_kw": solar_kw,
                    "bess_discharge_kw": round(bess_discharge_kw, 2),
                    "net_grid_kw": round(net_grid_kw, 2),
                    "depot_cap_kw": self.assets.current_depot_power_cap_kw,
                    "rate_inr_kwh": rate,
                }
            )
            yield self.env.timeout(dt)

    def _execute_delivery_and_charge(self, veh: SimVehicleState, order: SimOrderState):
        veh.status = "in_transit"
        travel_min = max(15.0, (order.distance_km / 28.0) * 60.0 * self.assets.traffic_energy_multiplier)
        self.events.append(
            SimEventLog(
                sim_minute=float(self.env.now),
                event_type="vehicle_departed",
                severity="info",
                entity_ref=veh.code,
                description=f"{veh.code} departed for {order.code} ({order.distance_km:.1f} km).",
            )
        )
        yield self.env.timeout(travel_min)

        if veh.status == "breakdown":
            order.status = "unserved"
            self.events.append(
                SimEventLog(
                    sim_minute=float(self.env.now),
                    event_type="delivery_aborted",
                    severity="critical",
                    entity_ref=order.code,
                    description=f"{order.code} aborted mid-route after {veh.code} breakdown.",
                )
            )
            return

        used_kwh = order.distance_km * veh.efficiency_kwh_per_km * self.assets.traffic_energy_multiplier
        veh.energy_consumed_kwh += used_kwh
        cur_kwh = max(0.0, (veh.soc_pct / 100.0 * veh.battery_capacity_kwh) - used_kwh)
        veh.soc_pct = round(100.0 * cur_kwh / max(0.1, veh.battery_capacity_kwh), 2)
        order.status = "completed"
        veh.orders_completed += 1
        self.events.append(
            SimEventLog(
                sim_minute=float(self.env.now),
                event_type="delivery_completed",
                severity="success",
                entity_ref=order.code,
                description=f"{veh.code} completed {order.code}; SoC now {veh.soc_pct:.1f}%.",
            )
        )

        # Queue for depot charging if below 80% SoC
        if veh.soc_pct < 80.0:
            with self.charger_resource.request() as req:
                yield req
                avail_chg = next((c for c in self.chargers.values() if c.status == "available"), None)
                if avail_chg is None or veh.status == "breakdown":
                    veh.status = "available" if veh.status != "breakdown" else "breakdown"
                    return
                avail_chg.status = "active"
                bay = self.bays.get(avail_chg.bay_id)
                if bay:
                    bay.occupied_by_vehicle_id = veh.vehicle_id
                veh.status = "charging"
                self.total_charging_sessions += 1

                target_kwh = 0.85 * veh.battery_capacity_kwh
                needed_kwh = max(0.0, target_kwh - (veh.soc_pct / 100.0 * veh.battery_capacity_kwh))
                charge_kw = min(veh.max_charging_power_kw, avail_chg.max_power_kw, max(5.0, self.assets.current_depot_power_cap_kw * 0.4))
                charge_min = max(15.0, (needed_kwh / max(1.0, charge_kw * avail_chg.efficiency)) * 60.0)
                yield self.env.timeout(min(charge_min, 120.0))

                if avail_chg.status != "faulted" and veh.status != "breakdown":
                    added_kwh = min(needed_kwh, charge_kw * avail_chg.efficiency * min(charge_min, 120.0) / 60.0)
                    avail_chg.energy_delivered_kwh += added_kwh
                    veh.soc_pct = round(min(100.0, veh.soc_pct + 100.0 * added_kwh / max(0.1, veh.battery_capacity_kwh)), 2)
                    veh.status = "available"
                if avail_chg.status != "faulted":
                    avail_chg.status = "available"
                if bay:
                    bay.occupied_by_vehicle_id = None
        else:
            veh.status = "available"

    def _chaos_event_process(self, spec: ChaosEventSpec):
        yield self.env.timeout(max(0.0, spec.trigger_minute))
        impact: dict[str, Any] = {"event_type": spec.event_type, "magnitude": spec.magnitude}

        if spec.event_type == "vehicle_breakdown":
            target = self.vehicles.get(spec.target_id or "") or next(iter(self.vehicles.values()), None)
            if target:
                target.status = "breakdown"
                impact["vehicle_code"] = target.code
                msg = spec.description or f"Chaos: {target.code} experienced traction inverter breakdown."
            else:
                msg = "Chaos vehicle breakdown triggered (no vehicles present)."
        elif spec.event_type == "charger_failure":
            target_c = self.chargers.get(spec.target_id or "") or next(iter(self.chargers.values()), None)
            if target_c:
                target_c.status = "faulted"
                impact["charger_code"] = target_c.code
                msg = spec.description or f"Chaos: EVSE {target_c.code} faulted offline."
            else:
                msg = "Chaos charger failure triggered (no chargers present)."
        elif spec.event_type == "power_cap_reduction":
            new_cap = round(max(20.0, self.assets.current_depot_power_cap_kw * max(0.1, spec.magnitude)), 2)
            impact["previous_cap_kw"] = self.assets.current_depot_power_cap_kw
            impact["new_cap_kw"] = new_cap
            self.assets.current_depot_power_cap_kw = new_cap
            msg = spec.description or f"Chaos: Depot power cap reduced to {new_cap} kW."
        elif spec.event_type == "rush_orders":
            count = max(1, int(spec.magnitude))
            for i in range(count):
                oid = f"RUSH-{int(self.env.now)}-{i + 1}"
                self.orders.append(
                    SimOrderState(
                        order_id=oid,
                        code=oid,
                        distance_km=round(self.rng.uniform(12.0, 28.0), 1),
                        scheduled_minute=float(self.env.now),
                    )
                )
            impact["added_orders"] = count
            msg = spec.description or f"Chaos: Injected {count} sudden rush delivery orders."
        elif spec.event_type == "traffic_congestion":
            self.assets.traffic_energy_multiplier = max(1.1, spec.magnitude)
            msg = spec.description or f"Chaos: Congestion increased trip time/energy by {self.assets.traffic_energy_multiplier:.2f}x."
        elif spec.event_type == "tariff_change":
            self.assets.tariff_multiplier = max(1.05, spec.magnitude)
            msg = spec.description or f"Chaos: Peak tariff surge multiplier {self.assets.tariff_multiplier:.2f}x applied."
        else:
            msg = f"Chaos event {spec.event_type} injected."

        self.events.append(
            SimEventLog(
                sim_minute=float(self.env.now),
                event_type=f"chaos_{spec.event_type}",
                severity="critical",
                entity_ref=spec.target_id or self.config.depot_code,
                description=msg,
                impact_json=impact,
            )
        )

        if self.config.trigger_reoptimization_on_chaos and self.reoptimizer_fn is not None:
            self.reoptimization_triggered = True
            self.reoptimization_summary = self.reoptimizer_fn(
                list(self.vehicles.values()),
                self.orders,
                list(self.chargers.values()),
                self.assets.current_depot_power_cap_kw,
            )
            self.events.append(
                SimEventLog(
                    sim_minute=float(self.env.now),
                    event_type="reoptimization_triggered",
                    severity="warning",
                    entity_ref=self.config.depot_code,
                    description=f"Triggered OR-Tools CP-SAT recovery plan: {self.reoptimization_summary}",
                    impact_json=self.reoptimization_summary,
                )
            )

    def build_result(self) -> SimulationResult:
        completed = sum(1 for o in self.orders if o.status == "completed")
        unserved = sum(1 for o in self.orders if o.status in ("pending", "unserved"))
        breakdowns = sum(1 for v in self.vehicles.values() if v.status == "breakdown")
        faulted_chg = sum(1 for c in self.chargers.values() if c.status == "faulted")

        return SimulationResult(
            scenario_name=self.config.scenario_name,
            scenario_type=self.config.scenario_type,
            status=self.status,
            random_seed=self.config.random_seed,
            duration_hours=self.config.duration_hours,
            interval_minutes=self.config.interval_minutes,
            data_origin="SIMULATED_DEMO_DATA",
            fleet_metrics={
                "total_vehicles": len(self.vehicles),
                "breakdown_vehicles": breakdowns,
                "orders_total": len(self.orders),
                "orders_completed": completed,
                "orders_unserved": unserved,
                "completion_pct": round(100.0 * completed / max(1, len(self.orders)), 2),
                "total_vehicle_energy_kwh": round(sum(v.energy_consumed_kwh for v in self.vehicles.values()), 2),
            },
            charging_metrics={
                "total_chargers": len(self.chargers),
                "faulted_chargers": faulted_chg,
                "charging_bays": len(self.bays),
                "charging_sessions_started": self.total_charging_sessions,
                "energy_delivered_kwh": round(sum(c.energy_delivered_kwh for c in self.chargers.values()), 2),
            },
            energy_metrics={
                "total_grid_energy_kwh": round(self.total_grid_energy_kwh, 2),
                "peak_grid_demand_kw": round(self.peak_grid_kw, 2),
                "final_depot_cap_kw": self.assets.current_depot_power_cap_kw,
                "bess_remaining_kwh": round(self.assets.bess_soc_kwh, 2),
            },
            cost_metrics={
                "simulated_energy_cost_inr": round(self.total_energy_cost_inr, 2),
                "currency": "INR",
            },
            timeline=self.assets.timeline_points,
            events=self.events,
            reoptimization_triggered=self.reoptimization_triggered,
            reoptimization_summary=self.reoptimization_summary,
        )
