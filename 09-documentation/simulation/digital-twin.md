# Digital Twin & Chaos Simulation (`04-simulation-engine`)

Implemented on `simpy.Environment` in `04-simulation-engine/src/voltops_simulation/engine.py`.

## Modeled Entities

- `SimChargingBay` (physical parking slot) separated from `SimChargerDevice` (EVSE power hardware & efficiency)
- `SimVehicleState` (SoC, capacity, kWh/km efficiency, breakdown status)
- `SimOrderState` (distance, scheduled arrival minute, completion/abort state)
- `SimEnergyAssets` (Solar PV curve + BESS discharge buffer + active depot kW ceiling)

## Chaos Mode Disruptions

Injected deterministically by simulation minute (`ChaosEventSpec`):
1. `vehicle_breakdown`
2. `charger_failure`
3. `rush_orders`
4. `power_cap_reduction`
5. `traffic_congestion`
6. `tariff_change`

When `trigger_reoptimization_on_chaos=True`, disruptions invoke OR-Tools CP-SAT recovery on remaining unserved orders and operational vehicles/chargers, persisting `SimulationRun` (`data_origin="SIMULATED_DEMO_DATA"`) and `SimulationEvent` records to PostgreSQL.
