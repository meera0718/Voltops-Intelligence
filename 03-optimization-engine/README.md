# 03-optimization-engine (`voltops_optimizer`)

Google OR-Tools CP-SAT Joint EV Fleet Dispatch and Depot Charging Optimization Engine.

## Package Layout

- `src/voltops_optimizer/models/` — Typed `OptimizationRequest`, `VehicleInput`, `OrderInput`, `ChargerInput`, `TariffSlotInput`, `OptimizationResult`, `ObjectiveBreakdown`, `ScenarioMetricOutput`, `ExplanationCard`
- `src/voltops_optimizer/preprocessing/` — Request validation, kW vs kVA (`power_factor`) cap resolution, trip energy estimation, and vehicle-order/charger compatibility
- `src/voltops_optimizer/baselines/` — Workload-matched deterministic immediate-charging baseline (`compute_immediate_baseline`)
- `src/voltops_optimizer/validation/` — Independent post-solve constraint & SoC balance checker (`validate_solution`)
- `src/voltops_optimizer/explanations/` — Solver-grounded decision explainability cards (`build_explanation_cards`)
- `src/voltops_optimizer/engine.py` — CP-SAT solver modeling `x[v,o]`, `p[v,t]`, `soc[v,t]`, `z[v,c,t]`, `start[o]`, `delay[o]` across 15/30/60-min intervals
- `tests/` — Pytest unit suite
- `examples/` & `benchmarks/` — Standalone executable demo and scalability benchmark

## Run Tests & Benchmarks

```powershell
& "02-backend\.venv\Scripts\pytest.exe" "03-optimization-engine\tests\test_optimizer_unit.py" -v
& "02-backend\.venv\Scripts\python.exe" "03-optimization-engine\examples\run_sample_depot.py"
& "02-backend\.venv\Scripts\python.exe" "03-optimization-engine\benchmarks\benchmark_cp_sat.py"
```
