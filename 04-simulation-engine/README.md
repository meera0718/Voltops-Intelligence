# 04-simulation-engine (`voltops_simulation`)

Discrete-event SimPy EV Fleet & Charging Depot Digital Twin with interactive Chaos Mode disruption testing.

## Architecture

- `src/voltops_simulation/config.py` — Typed `SimulationConfig`, `ChaosEventSpec`, `SimulationResult` (`data_origin="SIMULATED_DEMO_DATA"`)
- `src/voltops_simulation/entities/twin_entities.py` — Runtime states separating `SimChargingBay` (bay) from `SimChargerDevice` (EVSE), plus `SimVehicleState`, `SimOrderState`, and `SimEnergyAssets` (Solar PV + BESS)
- `src/voltops_simulation/engine.py` — `DepotDigitalTwin` built on `simpy.Environment`, supporting `run()`, `step()`, `pause()`, `resume()`, `reset()`, and OR-Tools re-optimization hooks
- `tests/` — Unit tests verifying determinism, pause/step/reset, and chaos event re-optimization

## Run Tests & Example

```powershell
& "02-backend\.venv\Scripts\pytest.exe" "04-simulation-engine\tests\test_simulation_unit.py" -v
& "02-backend\.venv\Scripts\python.exe" "04-simulation-engine\examples\run_chaos_demo.py"
```
