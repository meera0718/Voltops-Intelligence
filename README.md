<div align="center">

![VoltOps Intelligence Hero Banner](09-documentation/assets/readme/voltops-hero.png)

# ⚡ VoltOps Intelligence

### EV Fleet Dispatch, Depot Energy & Charging Optimization Platform

*"Dispatch smarter. Charge strategically. Optimize every kilowatt."*

<p>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-0.115%2B-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/React-18.3-61DAFB?style=flat-square&logo=react&logoColor=050807" alt="React" />
  <img src="https://img.shields.io/badge/TypeScript-5.7-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript" />
  <img src="https://img.shields.io/badge/PostgreSQL-16-4169E1?style=flat-square&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/PostGIS-3.4-174D36?style=flat-square&logo=postgresql&logoColor=white" alt="PostGIS" />
  <img src="https://img.shields.io/badge/Google_OR--Tools-CP--SAT-4285F4?style=flat-square&logo=google&logoColor=white" alt="OR-Tools" />
  <img src="https://img.shields.io/badge/SimPy-Discrete_Event-78864A?style=flat-square" alt="SimPy" />
  <img src="https://img.shields.io/badge/Scikit--learn_%26_XGBoost-ML-F7931E?style=flat-square&logo=scikitlearn&logoColor=white" alt="Scikit-learn" />
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white" alt="Docker" />
</p>

<p>
  <a href="#table-of-contents">Contents</a> ·
  <a href="#product-screenshots">Screenshots</a> ·
  <a href="#system-architecture">Architecture</a> ·
  <a href="#installation-and-setup">Setup</a> ·
  <a href="#api-documentation">API Reference</a> ·
  <a href="#testing-and-development-status">Verification Status</a>
</p>

</div>

---

## Table of Contents

- [Product Introduction](#product-introduction)
- [Problem Statement](#problem-statement)
- [Solution](#solution)
- [Product Vision](#product-vision)
- [Product Screenshots](#product-screenshots)
- [Core Functional Modules](#core-functional-modules)
- [Specialized Dashboards](#specialized-dashboards)
- [Predictive Intelligence](#predictive-intelligence)
- [Digital Twin and Simulation](#digital-twin-and-simulation)
- [System Architecture](#system-architecture)
- [Optimization Workflow](#optimization-workflow)
- [Technology Stack](#technology-stack)
- [Repository Structure](#repository-structure)
- [Dataset Sources and Data Provenance](#dataset-sources-and-data-provenance)
- [Installation and Setup](#installation-and-setup)
- [API Documentation](#api-documentation)
- [Testing and Development Status](#testing-and-development-status)
- [Limitations and Scope](#limitations-and-scope)
- [Roadmap](#roadmap)
- [Contribution Guidance](#contribution-guidance)
- [Closing Product Statement](#closing-product-statement)

---

## Product Introduction

**VoltOps Intelligence** is an enterprise-grade, software-only optimization SaaS platform that unifies commercial electric vehicle (EV) fleet dispatch, delivery order planning, depot charging management, electricity tariff intelligence, predictive analytics, and operational simulation inside a single system.

Instead of treating route assignment and battery charging as disconnected tasks, VoltOps combines deterministic mathematical optimization (**Google OR-Tools CP-SAT**), discrete-event simulation (**SimPy**), machine learning (**Scikit-learn** & **XGBoost**), and geospatial storage (**PostgreSQL 16 + PostGIS 3.4**) to determine **which vehicle should serve which order, when it should charge, which charger it should use, and how much power should be drawn under depot electrical and tariff constraints.**

---

## Problem Statement

Commercial EV fleet operations involve tightly coupled transportation and energy constraints that legacy fleet tools, spreadsheets, and isolated systems handle poorly:

- **Uncoordinated Dispatch:** Vehicles are assigned deliveries without verifying battery state of charge (SoC), payload eligibility, or trip energy feasibility.
- **Costly Charging Schedules:** Unmanaged charging clusters around expensive evening peak Time-of-Day (ToD) electricity windows.
- **Depot Electrical Bottlenecks:** Concurrent high-power DC fast charging can breach site active power caps (`kW`) or apparent transformer ratings (`kVA`).
- **Disruption Vulnerability:** Vehicle breakdowns, charger outages, urgent orders, traffic slowdowns, and sudden power-cap reductions derail manual plans.
- **Opaque Operations:** Dispatchers and energy managers lack shared visibility across delivery completion, depot load profiles, and financial unit economics.
- **Fragile Estimates:** Uncalibrated energy, charging-duration, and delivery-time assumptions weaken planning reliability.

**Core Insight:** Commercial EV fleet dispatch and depot energy management cannot be optimized effectively in isolation.

---

## Solution

VoltOps Intelligence bridges operations research, operational digital-twin simulation, and multi-tenant enterprise software into one modular monolith:

- **Joint Dispatch and Charging Optimization:** Simultaneously assigns EVs to delivery orders and allocates 15-minute charging schedules using CP-SAT.
- **Physical & Electrical Feasibility Enforcement:** Enforces vehicle range, battery SoC bounds, charger single-output non-overlap constraints, and depot `kW`/`kVA` limits.
- **Tariff-Aware Energy Governance:** Computes energy and demand costs exclusively against effective-dated, reviewed and `VERIFIED` tariff structures.
- **Auditable Baseline Comparisons:** Evaluates Baseline vs. Optimized schedules on identical orders, fleet states, chargers, and tariff periods without fabricated savings.
- **Explainable Decision Intelligence:** Records per-run solver rationales explaining vehicle selections, rejections, charger assignments, and binding constraints.
- **Non-Destructive Digital Twin:** Runs SimPy disruption scenarios (*Chaos Mode*) and triggers CP-SAT re-optimization without mutating live operational tables.
- **Strict Provenance Tracking:** Labels historical dataset records, mathematically reconstructed intervals, controlled simulations, unavailable live feeds, and ML fallbacks explicitly across database, API, and UI layers.

---

## Product Vision

### One intelligence layer for the entire EV fleet ecosystem.

VoltOps aims to serve as the operational intelligence core for electric commercial fleets—linking route execution, charging bay utilization, utility rate schedules, and depot transformer capacity.

#### Guiding Principles

1. **Operational Feasibility First:** Every dispatch and charging plan respects real battery, payload, time-window, and charger limits.
2. **Energy-Aware Dispatch:** Remaining SoC and post-trip recharge needs influence vehicle assignment from the outset.
3. **Cost-Aware Scheduling:** Time-of-day tariffs and demand charges are modeled transparently with decimal precision.
4. **Validated Predictive Intelligence:** ML models face baseline gates; rejected models fall back safely to physics equations.
5. **Explainable Recommendations:** Operators can inspect *why* a vehicle or charger window was chosen or rejected.
6. **Simulation Before Execution:** High-risk disruptions and tariff shocks are stress-tested in the digital twin before deployment.
7. **Honest Data Integrity:** Public historical data, reconstructed intervals, simulated scenarios, and unconfigured telemetry never masquerade as live hardware feeds.

#### Target Users

| Persona | Primary Responsibilities in VoltOps |
|---|---|
| **Fleet Managers** | Vehicle utilization, payload readiness, order assignment, and dispatch execution |
| **Depot & Charging Managers** | Bay occupancy, charger health, charging schedules, and kW/kVA cap governance |
| **Energy Managers** | Electricity tariff approvals, ToD peak shifting, demand charge mitigation, and cost control |
| **Operations Analysts** | Predictive forecasts, baseline-vs-optimized comparisons, simulation history, and exports |
| **Enterprise Administrators** | Organization settings, currency/timezone rules, 5-role RBAC, session revocation, and audit logs |

---

## Product Screenshots

All screenshots below were captured directly from the running Vite + FastAPI + PostgreSQL application (`1440×900` viewport). Demo banners, `REAL HISTORICAL DATA`, `RECONSTRUCTED DATA`, `APPROVED ML`, and `DATA UNAVAILABLE` tags reflect live platform provenance indicators.

### Authentication and Interactive 360° EV Fleet Showcase

| Sign-In Experience (`/login`) | Multi-Vehicle Category Selector & Illustrative Specs |
|---|---|
| ![VoltOps Neon Login and 3D Electric Car Showcase](09-documentation/assets/readme/screenshots/login-page.png) | ![VoltOps 360 Multi-Vehicle Showcase with Heavy Electric Lorry Specifications](09-documentation/assets/readme/screenshots/vehicle-showcase.png) |
| *Split Neon dark workspace featuring VoltOps branding, email/password authentication, Google OIDC entry point, and interactive Three.js 360° Electric Car showcase with hotspots.* | *Five selectable fleet categories (`CAR`, `SCOOTER`, `BIKE`, `AUTO`, `LORRY`) backed by category-specific `.glb` geometry and clearly labeled Illustrative Demo Specifications.* |

### Core Operational Dashboards

| Executive Operations Overview (`/app/overview`) | Live Fleet Operations (`/app/dashboard/fleet-operations`) |
|---|---|
| ![VoltOps Executive Control Overview Dashboard](09-documentation/assets/readme/screenshots/overview-dashboard.png) | ![VoltOps Live Fleet Operations Dashboard](09-documentation/assets/readme/screenshots/fleet-operations.png) |
| *Database-backed executive overview uniting fleet counts (`1,301` vehicles, `72,105` sessions, `30,463` orders), reconstructed energy costs, and depot load trends.* | *Regional order telemetry (`6.637 km` avg distance), canonical depot inventory, and explicit `DATA UNAVAILABLE` flagging where live vehicle GPS is disconnected.* |

| Depot Energy and Charging (`/app/dashboard/depot-energy`) | Optimization and ROI Intelligence (`/app/dashboard/optimization-roi`) |
|---|---|
| ![VoltOps Depot Energy and Charging Dashboard](09-documentation/assets/readme/screenshots/depot-energy.png) | ![VoltOps Optimization and ROI Dashboard](09-documentation/assets/readme/screenshots/optimization-roi.png) |
| *Configured depot active caps (`10,550 kW`) separated from transformer apparent ratings (`12,765 kVA`), 24h reconstructed demand profile, and hourly energy bars.* | *Baseline vs. optimized operating cost, energy cost, peak demand, and utilization comparison generated on identical constraints.* |

### Predictive Intelligence, Financial Economics, Simulation & Governance

| Advanced Analytics and ML (`/app/analytics/advanced`) | Financial Intelligence and ROI (`/app/analytics/financial-intelligence`) |
|---|---|
| ![VoltOps Advanced Analytics and Predictive ML Page](09-documentation/assets/readme/screenshots/advanced-analytics.png) | ![VoltOps Financial Intelligence and ROI Page](09-documentation/assets/readme/screenshots/financial-intelligence.png) |
| *24-hour demand forecast using `APPROVED` ML pipeline (`hourly_demand_forecaster`), canonical charging demand trends, and model governance controls.* | *Organization-currency (`INR`) cost-per-kWh, cost-per-session, cost-per-delivery breakdown, and transparent exclusion of unverified tariff templates.* |

| Scenario Planning and Chaos Mode (`/app/optimization/scenario-planning`) | Enterprise Administration (`/app/settings/administration`) |
|---|---|
| ![VoltOps Advanced Scenario Planning Page](09-documentation/assets/readme/screenshots/scenario-planning.png) | ![VoltOps Enterprise Governance and Administration Page](09-documentation/assets/readme/screenshots/administration.png) |
| *Non-destructive SimPy digital-twin + OR-Tools CP-SAT stress testing for depot cap drops, demand surges, tariff spikes, and breakdowns.* | *Tenant-scoped user provisioning, 5-role RBAC permission visibility, bcrypt/JWT/rate-limit policy overview, and organization configuration.* |

---

## Core Functional Modules

VoltOps is structured into ten interconnected functional modules inside one FastAPI + React codebase:

| Module | Primary Capabilities |
|---|---|
| **Authentication & Identity** | Email/password login (`bcrypt`), JWT access + rotating refresh tokens, Google OIDC token verification (`RS256` JWKS), registration, password reset, email verification, and audit logging |
| **EV Fleet Management** | Vehicle inventory, battery capacity, health metrics, SoC tracking, category classification, and availability windows |
| **Delivery & Order Management** | Order intake, payload weights, origin/destination geography, priority tiers, time windows, and regional separation rules |
| **Depot Management** | Multi-depot profiles, active `kW` caps, distinct `kVA` transformer ratings, bay configuration, and dataset provenance scoping |
| **Charging Infrastructure & Scheduling** | Charger ratings (`AC`/`DC`), single-output mutual exclusion, 15-minute charging slots, and power allocation schedules |
| **Fleet Dispatch Optimization** | CP-SAT vehicle-to-order assignment, eligibility checks, route sequencing, and post-delivery departure SoC targets |
| **Energy & Tariff Governance** | Hourly/daily consumption analytics, effective-dated tariffs, ToD peak/off-peak schedules, demand charges, and admin verification workflows |
| **Decision Intelligence** | Auditable solver explanations detailing selected vehicles/chargers, rejected candidates, binding power caps, and baseline deltas |
| **Digital Twin & Chaos Simulation** | SimPy discrete-event simulation of fleet trips, charger queues, battery drain, disruption injections, and re-optimization hooks |
| **Analytics, Reporting & Admin** | Predictive forecasting, financial ROI analysis, CSV/PDF report exports (`report_history`), tenant isolation, and notifications |

---

## Specialized Dashboards

In addition to dedicated CRUD, optimization, and governance views, VoltOps centers daily operations on **four connected dashboard views**:

1. **General Executive Overview (`/app/overview`):** Consolidates fleet readiness, historical session totals, delivery counts, total kWh, reconstructed INR tariff spend, and daily power profiles.
2. **Live Fleet Operations (`/app/dashboard/fleet-operations`):** Tracks order volume, haversine delivery distances, trip durations, regional depot counts, MapLibre canvas positioning, and explicit unavailable-telemetry indicators.
3. **Depot Energy & Charging (`/app/dashboard/depot-energy`):** Separates active depot load (`kW`) against configured caps from apparent transformer limits (`kVA`), visualizes 24h peak vs. cap envelopes, and tracks AC/DC charger distribution (`1,128 AC · 1,000 DC` across historical records).
4. **Optimization & ROI (`/app/dashboard/optimization-roi`):** Contrasts Baseline vs. Optimized scenarios across operating cost, energy expenditure, cost per delivery, peak kW demand, completion rate, and utilization.

---

## Predictive Intelligence

The machine-learning layer (`06-ml-engine/`) trains tabular and time-series pipelines strictly on verified historical splits using leakage-free chronological 80/20 splits and compares every candidate against a `DummyRegressor(strategy="median")` baseline:

| Model Identifier | Target Variable | Feature Inputs | Dataset Split | Validation Governance & Behavior |
|---|---|---|---|---|
| `ev_energy_predictor` | `energy_consumed_kwh` | Distance, pack kWh, temperature, vehicle age, start SoC | `ev_charging_patterns.csv` (`932` train / `234` eval) | **`REJECTED`** ($R^2 \le 0$); safely quarantined to deterministic physics fallback (`distance_km * efficiency_kwh_per_km`) |
| `charging_duration_predictor` | `duration_minutes` | Energy kWh, start hour, weekday, AC/DC mode, charger type | IEEE `charging_sessions` (`57,684` train / `14,421` eval) | **`APPROVED`** (passes $R^2 \ge 0.05$ and beats baseline MAE) |
| `delivery_time_predictor` | `duration_minutes` | Distance km, pickup hour/weekday, origin/destination coords | LaDe `delivery_orders` (`24,332` train / `6,084` eval) | **`APPROVED`** (beats baseline MAE and $R^2 > 0$) |
| `hourly_demand_forecaster` | `total_energy_kwh` | `lag_1h`, `lag_24h`, `rolling_24h`, hour, weekday, weekend | `hourly_energy_aggregates` (`6,992` train / `1,748` eval) | **`APPROVED`** (passes $R^2 \ge 0.25$ and beats baseline MAE) |

> When no `APPROVED` model exists for a requested prediction (such as `ev_energy_predictor`), inference explicitly marks `is_fallback: true` with `fallback_reason` so operators never mistake heuristic physics equations for trained statistical predictions.

---

## Digital Twin and Simulation

The simulation module (`04-simulation-engine/`) provides a seeded, reproducible SimPy operational digital twin supporting non-destructive scenario stress testing:

- **Simulated Processes:** Vehicle departure/return movement, state-of-charge depletion and charging efficiency curves, charger queue waiting, bay occupancy, and energy metering.
- **Chaos Mode Disruption Events:**
  - Depot electrical power-cap reductions (`%`)
  - Rush order / demand surges (`%`)
  - Electricity tariff multipliers (`+%`)
  - Road congestion / traffic delays (`+%`)
  - Vehicle breakdowns (count)
  - Charger failures (count)
- **Closed-Loop Recovery:** When disruptions alter feasibility or violate SLAs, the digital twin invokes the OR-Tools CP-SAT engine to compute recovery schedules and compares pre- vs. post-disruption performance in PostgreSQL `simulation_runs`.

---

## System Architecture

VoltOps is implemented as a modular monolith integrating the React SPA, FastAPI service layer, OR-Tools optimization engine, SimPy digital twin, ML engine, PostgreSQL/PostGIS database, Redis cache/broker, and WebSocket event dispatcher. VoltOps is strictly **software-only** and does not interface with physical OCPP chargers or hardware GPS transponders.

### High-Level Platform Architecture

```mermaid
flowchart TB
    U["Fleet Managers / Depot Managers / Analysts"]
    FE["React 18 + TypeScript Frontend (Vite, ECharts, MapLibre, Three.js)"]
    API["FastAPI Backend (86 REST Endpoints)"]
    AUTH["Auth & Organization Services (JWT, RBAC, Google OIDC, SMTP)"]
    OPS["Fleet, Orders, Depots, Charging & Tariffs Services"]
    OPT["OR-Tools CP-SAT Optimization Engine"]
    SIM["SimPy Digital Twin & Chaos Engine"]
    ML["Scikit-learn & XGBoost ML Engine"]
    AN["Analytics, Financial ROI & Reporting Services"]
    DB[("PostgreSQL 16 + PostGIS 3.4 (Canonical Store)")]
    REDIS[("Redis 7 (Cache & Worker Broker)")]
    WS["WebSocket Event Channels"]

    U --> FE
    FE --> API
    FE <--> WS
    API --> AUTH
    API --> OPS
    API --> OPT
    API --> SIM
    API --> ML
    API --> AN
    AUTH --> DB
    OPS --> DB
    OPT --> DB
    SIM --> DB
    ML --> DB
    AN --> DB
    SIM -->|Chaos Re-Optimization| OPT
    ML -->|Approved Model or Physics Fallback| OPT
    API <--> REDIS
    API --> WS
```

### Canonical Data Flow & Invariants

```mermaid
flowchart LR
    ING["10-scripts Data Pipeline"] -->|"Manifests + Validation"| DB[("PostgreSQL + PostGIS (40+ Tables)")]
    DB -->|"Strict Tenant UUID Scoping"| SVC["FastAPI Service & Repository Layer"]
    SVC -->|"Live Historical + Reconstructed + Verified Tariffs"| DASH["4 Operational Dashboards + Analytics"]
    SVC -->|"Validated Problem Payload"| OPT["OR-Tools CP-SAT Solver"]
    OPT -->|"Assignments + 15-min Schedules + Explanations"| DB
```

1. **Single Canonical Store:** Core entities, provenance metadata (`datasets`, `dataset_versions`, `ingestion_runs`, `ingestion_errors`), auth tokens (`users`, `refresh_tokens`, `email_verification_tokens`, `password_reset_tokens`), operations, optimization outputs, simulations, ML models, and audit logs live in PostgreSQL/PostGIS.
2. **Geographic Regional Isolation:** Public datasets from distinct regions—Chennai (`IN-TN-CHN`), Jilin (`CN-JL`), Korea (`KR-CHARGING`), and US multi-city patterns (`US-PATTERNS`)—occupy separate depots and cannot be cross-dispatched into invalid routes.
3. **Explicit kW vs. kVA Separation:** Active depot charging caps (`kW`) remain distinct from transformer apparent capacity (`kVA`), with explicit power-factor conversion where required.

---

## Optimization Workflow

The OR-Tools CP-SAT joint solver optimizes dispatch assignments (`x[v,o]`), 15-minute charging power (`p[v,t]`), battery SoC trajectories (`soc[v,t]`), charger allocations (`z[v,c,t]`), and delivery timings (`start[o]`, `delay[o]`):

```mermaid
flowchart TD
    A["Fleet, Orders, Chargers, Depot Caps & Verified Tariffs"] --> B["Input Schema & Regional Compatibility Check"]
    B --> C["Vehicle Eligibility & Trip Energy Feasibility"]
    C --> D["Joint CP-SAT Dispatch & 15-Min Charging Solve"]
    D --> E["Post-Solve Battery, Charger & kW/kVA Validation"]
    E --> F{"Feasible Solution?"}
    F -->|Yes| G["Generate Per-Decision Solver Explanations"]
    F -->|No| H["Surface Explicit Infeasibility Reasons"]
    G --> I["Run Identical-Constraint Baseline Comparison"]
    I --> J["Persist Run, Schedules & Metrics to PostgreSQL"]
    J --> K["Fleet Dispatch & Charging Dashboards"]
    J --> L["Optimization & Financial ROI Views"]
    J --> M["Digital Twin / Scenario Stress Testing"]
```

```mermaid
flowchart TD
    P1["Import Fleet, Orders, Tariffs & Depot Data"] --> P2["Validate Data & Provenance"]
    P2 --> P3["Build Operational State"]
    P3 --> P4["Predict Energy, Charging Time & Demand"]
    P4 --> P5["Optimize Vehicle Dispatch"]
    P5 --> P6["Optimize Charging Schedule"]
    P6 --> P7["Validate Operational Constraints"]
    P7 --> P8["Simulate Operational Scenarios"]
    P8 --> P9["Explain Decisions & Compare Baseline"]
    P9 --> P10["Present Fleet, Energy & ROI Dashboards"]
    P10 --> P11["Review and Approve Operational Plan"]
    P8 -->|Disruption Detected| P5
```

---

## Technology Stack

| Layer | Technologies Used in Repository |
|---|---|
| **Frontend Framework** | React `18.3`, TypeScript `5.7`, Vite `6.0` |
| **UI, Styling & 3D** | Tailwind CSS `3.4`, Radix UI / shadcn patterns, Lucide React `0.468`, Three.js `0.188` |
| **Routing, Forms & State** | React Router DOM `7.1`, TanStack Query `5.62`, Zustand `5.0`, React Hook Form `7.54`, Zod `3.24` |
| **Maps & Visualization** | MapLibre GL JS `4.7`, Apache ECharts `5.5`, Axios `1.7`, `date-fns` `4.1` |
| **Backend Framework** | Python (`02-backend/.venv`), FastAPI, Uvicorn, Pydantic v2, `PyJWT` + `cryptography`, `bcrypt` |
| **Database & Geospatial** | PostgreSQL `16` (`postgis/postgis:16-3.4`), PostGIS `3.4`, SQLAlchemy, Alembic (`05-database/migrations/`) |
| **Optimization Engine** | Google OR-Tools (`CP-SAT`), NumPy, Pandas |
| **Simulation Engine** | SimPy Discrete-Event Simulation |
| **Machine Learning** | Scikit-learn, XGBoost, Joblib |
| **Cache, Broker & Realtime** | Redis `7` (`redis:7-alpine`), WebSockets (`WS /api/v1/ws/...`) |
| **Infrastructure & Observability** | Docker, Docker Compose, Nginx (`07-infrastructure/docker/`), Prometheus metrics config |
| **Quality & Testing** | Pytest, Vitest `2.1`, Testing Library, ESLint `9`, Prettier `3.4` |

---

## Repository Structure

```text
VoltOps-Intelligence/
│
├── .github/                      # CI workflow definitions
├── 01-frontend/                  # React + TypeScript + Vite SPA, brand assets & Vitest suite
│   ├── public/brand/             # Vector VoltOps logos, symbol, wordmark & favicon SVGs
│   ├── public/assets/vehicles/   # 5 distinct 3D EV GLB models + 5 SVG fallbacks
│   ├── src/modules/              # Auth showcase, dashboards, optimization, analytics, admin
│   └── tests/                    # Vitest application test suite (app.test.tsx)
├── 02-backend/                   # FastAPI modular monolith API, services, RBAC & OAuth/SMTP
│   ├── app/api/v1/               # Versioned REST & WebSocket routers (86 endpoints)
│   ├── app/services/             # Auth, Google OIDC, SMTP mailer, optimization, analytics, reporting
│   ├── alembic.ini               # Alembic configuration pointing to 05-database/migrations
│   └── tests/                    # Unit, auth matrix, and multi-phase integration tests
├── 03-optimization-engine/       # Google OR-Tools CP-SAT dispatch & charging optimization package
├── 04-simulation-engine/         # SimPy EV fleet & depot digital twin + Chaos Mode engine
├── 05-database/                  # Canonical schema docs, Alembic migrations, seeds & local raw data
│   ├── migrations/versions/      # Migration chain up to d4b1e720a811 (Auth OAuth + Verification)
│   └── seeds/development/        # Idempotent CLI & dev user seeders
├── 06-ml-engine/                 # ML training pipelines, evaluation gates & saved artifacts
├── 07-infrastructure/            # Dockerfiles (backend/frontend), monitoring & security configs
├── 08-testing/                   # Cross-cutting unit, API, security, benchmark & E2E suites
├── 09-documentation/             # Architecture specs, API docs, phase reports & README visuals
│   └── assets/readme/            # Hero banner (voltops-hero.png) & 10 live product screenshots
├── 10-scripts/                   # Dataset ingestion, verification, seeding & GLB asset generators
├── .env.example                  # Documented environment variable template
├── .gitignore                    # Excludes secrets, node_modules, venvs & raw datasets
├── .dockerignore                 # Docker build context exclusions
├── docker-compose.yml            # PostgreSQL+PostGIS, Redis, Backend & Frontend services
└── README.md
```

---

## Dataset Sources and Data Provenance

VoltOps uses real public and government-referenced development datasets stored locally under `05-database/data/raw/` (excluded from Git via `.gitignore`) with checksummed manifests tracked in PostgreSQL:

| Dataset | Purpose in VoltOps | Source / License | Verified Ingestion Notes |
|---|---|---|---|
| **IEEE EV Charging Records** | Historical charging sessions (`72,105` loaded), `2,128` chargers (`1,128` AC / `1,000` DC), duration & energy demand | IEEE PES Data Sharing (`CC BY 4.0`) | Lacks fleet vehicle IDs and 15-min intervals; interval `kW` values are tagged `RECONSTRUCTED_DATA` |
| **Delivery Logistics Dataset (`LaDe`)** | `30,463` real Jilin delivery records, pickup/drop coordinates & trip durations | Cainiao-AI LaDe (`Apache-2.0`) | Kept strictly in `CN-JL` region; lacks `payload_kg` and charging links (never fabricated) |
| **EV Charging Patterns** | Supplemental user/session battery profiles & ML energy features | Kaggle mirror (`MIT`-licensed mirror; verify original terms) | Loaded via Kaggle API / `ingest_ev_patterns.py`; keeps user/session taxonomy distinct |
| **OpenStreetMap Chennai Data** | `30,501` elements and `1,062` Chennai road segments (`delivery_routes`) | OpenStreetMap Contributors (`ODbL 1.0`) | Acquired via OSM v0.6 REST fallback (`IN-TN-CHN` region) |
| **TNERC Tariff Template** | LT-VII / HT-V Time-of-Day periods and unit rates (`INR`) | Tamil Nadu Electricity Regulatory Commission | Stored as importable template flagged unverified (`2 Unverified Excluded` until admin approval) |

### Data Integrity Tags

- `REAL_HISTORICAL_DATA`: Original public/government dataset records with historical timestamps intact (`2021-09` to `2022-09` for IEEE sessions).
- `RECONSTRUCTED_DATA`: Hourly power (`kW`) and cost calculations mathematically derived from source energy/duration and tariff windows.
- `SIMULATED_DEMO_DATA`: Controlled demonstration depot limits (`650 kW` / `2,500 kW`) or digital-twin disruption runs.
- `LIVE_CONNECTED`: Hardware OCPP or live vehicle telematics feeds (inactive until physical integrations are added).
- `DATA_UNAVAILABLE`: Missing fields withheld rather than hallucinated (e.g., live GPS coordinates, unexecuted solver runs, unapproved tariffs).

---

## Installation and Setup

### Prerequisites

- **Git**
- **Docker Desktop** with Docker Compose
- **Python 3.11 – 3.13**
- **Node.js 20 LTS+** and **npm**

### 1. Clone the Repository

```bash
git clone https://github.com/meera0718/Voltops-Intelligence.git
cd Voltops-Intelligence
```

### 2. Configure Environment Variables

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

**macOS / Linux:**

```bash
cp .env.example .env
```

Update `POSTGRES_PASSWORD`, `JWT_SECRET_KEY`, and any optional credentials in `.env`. Never commit `.env` or real secrets to Git.

<details>
<summary>Optional Authentication Credentials (.env keys for Google OAuth &amp; SMTP)</summary>

- **Google OIDC (`Continue with Google`):** Set `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI=http://localhost:5173/login`, and `GOOGLE_ALLOW_AUTO_REGISTER=true`.
- **SMTP Email Delivery (Verification &amp; Password Reset):** Set `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`, `SMTP_USE_TLS=true`, `FRONTEND_BASE_URL=http://localhost:5173`, and optionally `AUTH_REQUIRE_EMAIL_VERIFICATION=true`.

</details>

### 3. Option A — Local Development Startup (Verified Setup)

```powershell
# 1. Start PostgreSQL (PostGIS) and Redis
docker compose up -d postgres redis

# 2. Create/activate backend venv if not already present, and install dependencies
python -m venv 02-backend\.venv
02-backend\.venv\Scripts\pip.exe install -r 02-backend\requirements.txt

# 3. Apply Alembic migrations (current head: d4b1e720a811)
02-backend\.venv\Scripts\alembic.exe -c 02-backend\alembic.ini upgrade head

# 4. (Optional) Seed an initial organization administrator (supply password via prompt/env)
02-backend\.venv\Scripts\python.exe 10-scripts\utilities\seed_dev_admin.py --email dev-admin@voltops.io --role org_admin

# 5. Start the FastAPI backend (http://localhost:8000)
02-backend\.venv\Scripts\uvicorn.exe app.main:app --app-dir 02-backend --host 0.0.0.0 --port 8000

# 6. Install frontend packages and start Vite dev server (http://localhost:5173)
cd 01-frontend
npm install
npm run dev -- --host 0.0.0.0 --port 5173
```

> **Local Port Note:** `docker-compose.yml` defaults PostgreSQL to `${POSTGRES_PORT:-5432}` and Redis to `${REDIS_PORT:-6379}`. When running alongside another local Postgres/Redis instance, override `POSTGRES_PORT` (e.g., `5433`) and `REDIS_PORT` (e.g., `6380`) consistently in `.env` (`DATABASE_URL` and `REDIS_URL`).

### 4. Option B — Full Docker Compose Stack

```bash
# Validate Compose configuration
docker compose config --quiet

# Build and launch postgres, redis, backend (port 8000), and frontend Nginx (port 3000)
docker compose up --build -d

# Check container health and run migrations
docker compose ps
docker compose exec backend alembic -c 02-backend/alembic.ini upgrade head
```

**Service Endpoints:**

| Service | Local Dev URL | Docker Compose URL |
|---|---|---|
| Frontend SPA | `http://localhost:5173` | `http://localhost:3000` (configurable via `FRONTEND_PORT`) |
| Backend API | `http://localhost:8000/api/v1` | `http://localhost:8000/api/v1` |
| OpenAPI / Swagger UI | `http://localhost:8000/docs` | `http://localhost:8000/docs` |

To stop containers without erasing volumes: `docker compose down`. (Avoid `-v` unless resetting persisted PostgreSQL data intentionally.)

---

## API Documentation

FastAPI serves **86** live routes under `/api/v1` with interactive OpenAPI documentation at `/docs`. Detailed API contracts are cataloged in [09-documentation/api/api-overview.md](09-documentation/api/api-overview.md).

| Domain | Representative Endpoints |
|---|---|
| **System & Health** | `GET /api/v1/health` (PostgreSQL `SELECT 1` probe) |
| **Auth & Account Recovery** | `GET /auth/providers`, `POST /auth/register`, `POST /auth/login`, `POST /auth/google`, `POST /auth/forgot-password`, `POST /auth/reset-password`, `POST /auth/verify-email`, `POST /auth/resend-verification`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me` |
| **Fleet & Dispatch** | `GET/POST /vehicles`, `GET/PATCH /vehicles/{id}`, `GET /vehicles/{id}/{telemetry,battery}`, `GET/POST /orders`, `GET/POST /dispatch/assignments` |
| **Depots & Charging** | `GET /depots`, `GET /depots/{id}/chargers`, `GET /charging/{sessions,schedule,power}` |
| **Energy, Tariffs & Finance** | `GET /energy/consumption{/hourly,/daily}`, `GET/POST /energy/tariffs`, `POST /energy/tariffs/{id}/approve`, `GET /analytics/financial-intelligence` |
| **Optimization & Scenarios** | `POST /optimization/run`, `GET /optimization/runs/{id}/explanations`, `POST /scenarios/execute`, `GET /scenarios/{history,compare}` |
| **Simulation & ML** | `POST /simulation/run`, `POST /ml/predict/{energy,charging-duration,delivery-time}`, `POST /ml/train`, `GET /ml/models` |
| **Dashboards, Admin & WS** | `GET /dashboard/{overview,fleet-operations,depot-energy,optimization-roi}`, `GET/POST /reports/*`, `POST /notifications/read-all`, `WS /api/v1/ws/organizations/{org_id}` |

---

## Testing and Development Status

All automated unit, API, security, engine, and frontend checks listed below were executed after the latest code updates:

| Check Suite | Command | Latest Observed Result |
|---|---|---|
| **Python Full Pytest Suite** (`02-backend`, `03-optimization-engine`, `04-simulation-engine`, `06-ml-engine`, `08-testing`) | `02-backend\.venv\Scripts\python.exe -m pytest 02-backend\tests 03-optimization-engine\tests 04-simulation-engine\tests 06-ml-engine\tests 08-testing\unit 08-testing\api 08-testing\optimization 08-testing\simulation 08-testing\security 08-testing\end_to_end -q` | **25 passed, 0 failed** (`42.41s`, 1 Starlette deprecation warning) |
| **Frontend TypeScript Check** | `npm run typecheck` (`tsc --noEmit` in `01-frontend/`) | **Passed (0 errors)** |
| **Frontend Linter** | `npm run lint` (`eslint .` in `01-frontend/`) | **Passed (0 errors)** |
| **Frontend Component & Auth Tests** | `npm run test` (`vitest run` in `01-frontend/`) | **17 passed, 0 failed** (`app.test.tsx`) |
| **Frontend Production Build** | `npm run build` (`vite build` in `01-frontend/`) | **Passed** |
| **Compose & Live Dev Endpoints** | `docker compose config --quiet`; `GET /api/v1/auth/providers` | `docker compose config` exited `0`; `voltops-postgres` & `voltops-redis` healthy; Uvicorn live on `8000` |

> Full end-to-end containerized runtime of the `backend` and `frontend` Docker images via `docker compose up --build -d` has **not** yet been verified live in a clean container-only environment (application services were verified running directly against containerized PostgreSQL + Redis).

---

## Limitations and Scope

- **Software-Only Scope:** Physical GPS hardware trackers, live OCPP 1.6/2.0.1 charger controllers, and edge IoT meters are outside current implementation scope.
- **Historical vs. Live Data:** IEEE charging sessions (`2021–2022`), LaDe deliveries (`2023`), and Kaggle charging patterns are historical development datasets, not live enterprise fleet telemetry.
- **ML Validation Honesty:** `ev_energy_predictor` failed the $R^2 > 0$ baseline gate (`REJECTED`) and uses an explicit physics fallback until richer vehicle/elevation telemetry is acquired.
- **External Auth & Email Services:** Google OIDC token verification and SMTP email delivery require external credentials (`GOOGLE_CLIENT_ID` / `SMTP_HOST`, etc.) in `.env`; without them, `/login` displays an honest configuration notice rather than simulating login or email delivery.
- **Unverified Tariffs Excluded:** Imported TNERC tariff templates remain quarantined from official financial totals until explicitly reviewed and approved via `/api/v1/energy/tariffs/{id}/approve`.
- **Docker Container Build Pending:** Compose orchestration for `backend` and `frontend` Dockerfiles passes `docker compose config` validation but requires full container runtime verification before production deployment.
- **Unspecified License:** No root `LICENSE` file currently exists in the repository; licensing terms have not yet been formally assigned.

---

## Roadmap

### Implemented and Tested

- [x] PostgreSQL 16 + PostGIS 3.4 canonical schema and Alembic migrations up to `d4b1e720a811`
- [x] Idempotent multi-source data ingestion pipeline (`10-scripts/`) with provenance manifests
- [x] OR-Tools CP-SAT joint dispatch & 15-minute depot charging solver with `kW`/`kVA` separation and baseline comparison
- [x] SimPy discrete-event digital twin, Chaos Mode disruption scenarios, and solver re-optimization loop
- [x] ML training/governance registry (`charging_duration_predictor`, `delivery_time_predictor`, `hourly_demand_forecaster` approved; `ev_energy_predictor` safely quarantined to physics fallback)
- [x] FastAPI modular monolith (`86` `/api/v1` endpoints), 5-role RBAC, tenant isolation, audit logging, and CSV/PDF reporting
- [x] Forest Luxury multi-dashboard React frontend + Neon dark login showcase with 5 selectable 3D `.glb` EV categories
- [x] Automated backend/engine pytest (`25 passed`), Vitest (`17 passed`), TypeScript, ESLint, and Vite production build

### Implemented but Awaiting External Configuration

- [ ] **Google OAuth 2.0 / OIDC Production Sign-In:** Code implemented (`POST /api/v1/auth/google`); awaiting Google Cloud OAuth Client ID/Secret and authorized origins in `.env`
- [ ] **Transactional SMTP Email Delivery:** Code implemented (`smtplib.SMTP`/`SMTP_SSL` HTML mailer); awaiting SMTP host/credentials in `.env`
- [ ] **Supplemental Kaggle Dataset Ingestion:** Scripts ready (`download_datasets.py`); requires Kaggle API credentials (`KAGGLE_USERNAME`, `KAGGLE_KEY`) where absent
- [ ] **Formal TNERC / Utility Tariff Approval:** Document upload and approval endpoint ready; requires authorized admin review before financial production calculations

### Planned or Pending Verification

- [ ] Full `docker compose up -d --build` end-to-end verification of containerized `backend` + `frontend` Nginx images
- [ ] Live map vector tile styling (`VITE_MAP_STYLE_URL` provider integration replacing built-in fallback canvas)
- [ ] Additional Kaggle / telemetry features to replace the physics fallback in `ev_energy_predictor`
- [ ] Formal project license selection (`LICENSE` file) and production observability deployment (Prometheus/Grafana dashboards)

---

## Contribution Guidance

Contributions to VoltOps Intelligence should adhere to the engineering standards documented in [09-documentation/](09-documentation/README.md):

1. **Repository & Environment Setup:** Fork or branch from `main`, copy `.env.example` to `.env`, and start local PostgreSQL/Redis via `docker compose up -d postgres redis`.
2. **Branching & Pull Requests:** Keep PRs focused by domain (`01-frontend`, `02-backend`, `03-optimization-engine`, `04-simulation-engine`, `05-database`, `06-ml-engine`, or documentation). Never introduce nested Git repositories or duplicate top-level folders.
3. **Code Quality Checks:**
   - Frontend (`01-frontend/`): run `npm run typecheck`, `npm run lint`, `npm run test`, and `npm run build` before submitting.
   - Backend & Engines: run `02-backend\.venv\Scripts\python.exe -m pytest 02-backend\tests 03-optimization-engine\tests 04-simulation-engine\tests 06-ml-engine\tests 08-testing\unit 08-testing\api 08-testing\optimization 08-testing\simulation 08-testing\security 08-testing\end_to_end -q`.
4. **Security & Secrets:** Never commit `.env` files, JWT secrets, OAuth client secrets, SMTP passwords, Kaggle API keys, or hardcoded test credentials.
5. **Dataset Licenses & Provenance:** Respect source dataset licenses (`CC BY 4.0`, `Apache-2.0`, `ODbL 1.0`). Do not commit large raw CSV/OSM files (`05-database/data/raw/`). Preserve regional boundaries and `RECONSTRUCTED_DATA` / `DATA_UNAVAILABLE` labels.
6. **Documentation Sync:** Update matching API, architecture, or migration guides in `09-documentation/` when schema or API contracts change.
7. **License Notice:** No `LICENSE` file has been added to the repository yet; contact the repository maintainer regarding usage and licensing terms prior to external distribution.

---

## Closing Product Statement

**VoltOps Intelligence**

*Dispatch smarter. Charge strategically. Optimize every kilowatt.*

> *"The future of electric mobility isn't just about moving vehicles. It's about making every journey, every charge, and every unit of energy work intelligently."*
