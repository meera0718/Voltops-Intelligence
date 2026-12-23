# 10-scripts

Reusable operational, database, ML, optimization, simulation, testing, and health automation scripts for VoltOps Intelligence.

## Available Commands

```powershell
# 1. Dependency & Environment Check
& "02-backend\.venv\Scripts\python.exe" "10-scripts\setup\check_dependencies.py"

# 2. Database Migration & Dataset Pipeline
& "02-backend\.venv\Scripts\python.exe" "10-scripts\database\migrate.py"
& "02-backend\.venv\Scripts\python.exe" "10-scripts\run_all_ingestion.py"
& "02-backend\.venv\Scripts\python.exe" "10-scripts\verify_database.py"

# 3. ML Training & Evaluation
& "02-backend\.venv\Scripts\python.exe" "10-scripts\ml\train_all_models.py"

# 4. Optimization & Simulation Benchmarks
& "02-backend\.venv\Scripts\python.exe" "03-optimization-engine\benchmarks\benchmark_cp_sat.py"
& "02-backend\.venv\Scripts\python.exe" "04-simulation-engine\examples\run_chaos_demo.py"

# 5. Full Monorepo Test Suite & Live Health Check
& "02-backend\.venv\Scripts\python.exe" "10-scripts\testing\run_all_tests.py"
& "02-backend\.venv\Scripts\python.exe" "10-scripts\infrastructure\health_check.py"
```
