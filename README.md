 
# ⚡ VoltOps Intelligence

### EV Fleet Dispatch, Depot Energy & Charging Optimization Platform

**VoltOps Intelligence** is an enterprise-grade, software-only optimization platform that brings electric fleet operations, delivery dispatch, depot charging, energy management, predictive intelligence, and financial analytics into one connected system.

It combines mathematical optimization, simulation, machine learning, and operational analytics to help fleet operators make smarter decisions about **which vehicle should serve which delivery, when it should charge, where it should charge, and how much energy it should consume.**

---

## 1. The Problem

Electric commercial fleet operations involve more than replacing conventional vehicles with electric ones. Fleet dispatch, delivery planning, battery management, charging infrastructure, and electricity costs are deeply interconnected.

However, these activities are frequently managed through separate systems, spreadsheets, or manual decisions.

This creates several operational challenges:

- **Uncoordinated dispatch:** Vehicles may be assigned deliveries without considering battery state, payload, or energy requirements.
- **Inefficient charging:** Vehicles may charge at expensive tariff periods or compete for limited charger capacity.
- **Depot power constraints:** Simultaneous charging can exceed the configured electrical power limit.
- **Delivery disruptions:** Vehicle breakdowns, traffic congestion, urgent orders, and charger failures affect operational plans.
- **Rising energy costs:** Lack of tariff-aware scheduling can increase charging expenses and peak demand.
- **Limited visibility:** Fleet managers struggle to understand operational efficiency, energy consumption, and financial performance.
- **Uncertain predictions:** Inaccurate estimates of delivery time, charging duration, and energy demand make planning difficult.

The fundamental problem is that **fleet dispatch and depot energy management cannot be optimized effectively in isolation.**

## 2. The Solution

VoltOps Intelligence introduces a unified optimization and decision-intelligence platform that connects fleet dispatch with depot energy and charging operations.

The platform evaluates operational constraints and generates coordinated decisions using optimization algorithms, predictive models, and simulation.

### Core capabilities

- Joint EV fleet dispatch and charging optimization.
- Battery state-of-charge and trip-energy feasibility assessment.
- Delivery assignment based on vehicle eligibility, payload, and delivery windows.
- Charger allocation and charging schedule optimization.
- Depot-level power-cap enforcement.
- Time-of-day electricity tariff optimization.
- Energy consumption and charging cost analysis.
- Predictive estimates for energy, charging duration, delivery time, and depot demand.
- Digital-twin simulation and disruption testing.
- Explainable optimization decisions and baseline comparisons.

The result is a connected decision-support system that helps operators plan, simulate, evaluate, and improve fleet operations.

## 3. Product Vision

### One intelligence layer for the entire EV fleet ecosystem.

VoltOps aims to become an intelligent operational platform for commercial electric mobility, connecting vehicle operations, delivery logistics, charging infrastructure, and energy economics.

### Product principles

1. **Operational feasibility first:** Every recommendation must respect real operational constraints.
2. **Energy-aware decisions:** Battery and charging requirements must influence dispatch.
3. **Cost-aware optimization:** Electricity tariffs and demand charges must be considered transparently.
4. **Predictive intelligence:** Historical data and validated machine-learning models should improve planning.
5. **Explainable decisions:** Operators should understand why a recommendation was generated.
6. **Simulation before execution:** Operational changes can be evaluated in a digital-twin environment.
7. **Data integrity:** Predictions, simulations, reconstructed measurements, and verified operational data must remain distinguishable.

### Target users

- Fleet managers
- Depot and charging managers
- Logistics operators
- Energy managers
- Operations analysts
- Enterprise administrators

## 4. Features & Dashboards

VoltOps contains ten connected functional modules and three specialized operational dashboards, supported by a general overview dashboard.

### 4.1 Core functional modules

| Module | Capabilities |
|---|---|
| Authentication & User Management | Organization access, roles, permissions, sessions and audit logs |
| EV Fleet Management | Vehicle profiles, battery capacity, SoC, health, availability and fleet status |
| Delivery & Order Management | Order creation, imports, priorities, payloads, deadlines and assignments |
| Depot Management | Depot configuration, bays, chargers, power limits and infrastructure |
| Charging Optimization | Charger allocation, charging schedules, power distribution and tariff awareness |
| Fleet Dispatch Optimization | Vehicle-order assignment, eligibility, route feasibility and delivery planning |
| Energy & Tariff Management | Energy consumption, electricity rates, time-of-day tariffs and cost analysis |
| Decision Intelligence | Optimization explanations, constraint analysis and alternative decisions |
| Digital Twin & Simulation | Operational simulation, disruptions, scenario testing and re-optimization |
| Analytics & Administration | Fleet performance, energy reporting, financial analysis and platform administration |

### 4.2 Specialized operational dashboards

#### A. Live Fleet Operations Dashboard

Provides operational visibility across the electric vehicle fleet.

- Fleet status and vehicle availability.
- Vehicle state of charge.
- Vehicle locations and route visualization.
- Delivery assignments and estimated arrival information.
- Vehicle energy feasibility.
- Fleet alerts and operational status.
- Vehicle-level operational details.

#### B. Depot Energy & Charging Dashboard

Provides a consolidated view of charging infrastructure and depot energy operations.

- Real-time or simulated depot power monitoring.
- Configured depot power limits.
- Active and scheduled charging sessions.
- Charger availability and occupancy.
- Vehicle charging requirements.
- Charging schedules and power allocation.
- Energy consumption and charging costs.
- Tariff-aware charging analysis.

#### C. Optimization & ROI Dashboard

Measures and explains the impact of optimization decisions.

- Baseline versus optimized performance.
- Energy consumption comparisons.
- Charging cost analysis.
- Cost per delivery.
- Peak depot demand.
- Fleet and charger utilization.
- Delivery completion metrics.
- Optimization run history.
- Decision explanations and feasibility results.

### 4.3 General Overview Dashboard

The central application overview brings together fleet KPIs, delivery performance, depot energy, charger status, energy costs, alerts, and recent optimization activity.

### 4.4 Predictive Intelligence

Machine-learning capabilities support:

- EV energy consumption estimation.
- Charging duration prediction.
- Delivery time prediction.
- Hourly depot demand forecasting.

Models are evaluated against baselines. Models that do not meet validation criteria are not treated as approved predictive models.

### 4.5 Digital Twin & Chaos Simulation

The simulation environment supports scenarios such as:

- Vehicle breakdown.
- Charger failure.
- Sudden increase in delivery orders.
- Depot power-cap reduction.
- Traffic congestion.
- Electricity tariff changes.

The simulation engine can trigger re-optimization and evaluate the resulting operational impact.

## 5. Technology Stack

VoltOps uses a modular full-stack architecture.

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| UI & Styling | Tailwind CSS, shadcn/ui |
| Routing | React Router |
| Server State | TanStack Query |
| Client State | Zustand |
| Forms & Validation | React Hook Form, Zod |
| API Communication | Axios |
| Maps | MapLibre GL JS |
| Analytics & Charts | Apache ECharts |
| Backend | Python, FastAPI |
| API Validation | Pydantic |
| Database | PostgreSQL, PostGIS |
| Database Migrations | Alembic |
| Optimization | Google OR-Tools, CP-SAT |
| Simulation | SimPy |
| Machine Learning | Scikit-learn, XGBoost |
| Model Persistence | Joblib |
| Caching & Messaging | Redis |
| Real-Time Communication | WebSockets |
| Infrastructure | Docker, Docker Compose |
| Testing | Pytest, frontend test tooling |
| Monitoring | Prometheus |

## 6. System Architecture

VoltOps follows a modular architecture in which the frontend, backend services, optimization engine, simulation engine, machine-learning engine, and database work together through defined interfaces.

### High-level architecture

```mermaid
flowchart TB
    U["Fleet Managers / Depot Managers / Analysts"]
    FE["React + TypeScript Frontend"]
    API["FastAPI Backend"]
    AUTH["Authentication & Organization Services"]
    OPS["Fleet, Orders & Depot Services"]
    OPT["OR-Tools Optimization Engine"]
    SIM["SimPy Digital Twin"]
    ML["Machine Learning Engine"]
    AN["Analytics & Financial Intelligence"]
    DB[("PostgreSQL + PostGIS")]
    REDIS[("Redis")]
    WS["WebSocket Events"]

    U --> FE
    FE --> API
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
    API <--> REDIS
    API --> WS
    WS --> FE
```

### Architecture responsibilities

**Frontend:** Provides operational dashboards, data visualization, fleet management, charging schedules, optimization results, and simulation interfaces.

**Backend:** Manages authentication, business logic, API requests, validation, persistence, and service orchestration.

**Optimization Engine:** Solves constrained fleet dispatch and charging problems using mathematical optimization.

**Simulation Engine:** Models vehicle, delivery, charging, and depot operations and evaluates disruption scenarios.

**ML Engine:** Trains, evaluates, registers, and serves predictive models.

**Database:** Stores operational entities, energy records, tariffs, optimization runs, simulation events, and model metadata.

**Redis and WebSockets:** Support caching and event-driven communication.

### Optimization workflow

```mermaid
flowchart TD
    A["Fleet, Orders, Depot & Tariff Data"] --> B["Input Validation"]
    B --> C["Vehicle Eligibility & Energy Feasibility"]
    C --> D["Joint Dispatch and Charging Optimization"]
    D --> E["Solution Validation"]
    E --> F{"Feasible Solution?"}
    F -->|Yes| G["Decision Explanation"]
    F -->|No| H["Report Infeasibility"]
    G --> I["Baseline Comparison"]
    I --> J["Optimization Results"]
    J --> K["Fleet & Depot Dashboards"]
    J --> L["ROI & Analytics"]
    J --> M["Simulation / What-if Analysis"]
```

## 7. Repository Structure

```text
VoltOps-Intelligence/
│
├── .github/
│
├── 01-frontend/
│   └── React application
│
├── 02-backend/
│   └── FastAPI application
│
├── 03-optimization-engine/
│   └── OR-Tools optimization engine
│
├── 04-simulation-engine/
│   └── SimPy digital twin
│
├── 05-database/
│   └── Database schemas, migrations and datasets
│
├── 06-ml-engine/
│   └── ML training, prediction and model registry
│
├── 07-infrastructure/
│   └── Docker, monitoring and infrastructure
│
├── 08-testing/
│   └── Automated and integration tests
│
├── 09-documentation/
│   └── Technical and product documentation
│
├── 10-scripts/
│   └── Setup, data and utility scripts
│
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

## 8. How to Start

### Prerequisites

Install the following before running the platform:

- Git
- Docker Desktop with Docker Compose
- Python 3.11 or the version specified by the backend configuration
- Node.js and npm versions compatible with the frontend configuration

### Step 1: Clone the repository

```bash
git clone https://github.com/meera0718/Voltops-Intelligence.git
cd Voltops-Intelligence
```

### Step 2: Configure environment variables

Create your local environment file from the example:

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

**macOS / Linux**

```bash
cp .env.example .env
```

Update the required configuration values in `.env`. Never commit real credentials or secrets.

### Step 3: Start infrastructure and services

From the repository root:

```bash
docker compose up --build
```

Run the containers in the background:

```bash
docker compose up --build -d
```

### Step 4: Verify running containers

```bash
docker compose ps
```

### Step 5: Run database migrations

If migrations are not automatically executed by the configured startup process, run:

```bash
docker compose exec backend alembic upgrade head
```

### Step 6: Access the application

Use the ports configured in `docker-compose.yml` and the frontend/backend environment settings.

Typical development endpoints, if configured:

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| API Documentation | http://localhost:8000/docs |

### Step 7: Stop the platform

```bash
docker compose down
```

To remove containers and associated volumes:

```bash
docker compose down -v
```

**Warning:** The `-v` option deletes persisted Docker volumes, including database data. Use it only when you intentionally want to reset the environment.

> Note: These instructions assume the corresponding Compose services and ports are configured in the repository. Follow the actual service names, environment variables, and scripts in the project if they differ.

## 9. Datasets & Data Sources

VoltOps uses multiple datasets to support fleet analytics, energy analysis, optimization experiments, and machine-learning development.

| Dataset | Purpose | Source / License |
|---|---|---|
| IEEE EV Charging Records | Charging-session and energy analysis | IEEE dataset, CC BY 4.0 |
| Delivery Logistics Dataset | Delivery and logistics analysis | Apache-2.0 licensed source |
| EV Charging Patterns | Charging behavior and feature development | MIT-licensed mirror; verify original source terms |
| OpenStreetMap Chennai Data | Road-network and geographic analysis | Open Database License (ODbL 1.0) |
| TNERC Tariff Template | Electricity tariff configuration and analysis | Government tariff-order source; imported values require verification |

### Data integrity and provenance

VoltOps distinguishes between:

- `SESSION_REPORTED`: Energy values reported by a source charging session.
- `RECONSTRUCTED`: Values derived through documented reconstruction.
- `DATA_UNAVAILABLE`: Measurements that are not available.

The platform uses provenance metadata to prevent reconstructed measurements from being incorrectly presented as directly measured values.

**Tariff integrity:** Imported tariff templates are not automatically treated as verified operational tariffs. Tariff values must be checked against applicable official orders and approved before production optimization.

### Dataset handling

Large raw datasets and generated model binaries may be excluded from ordinary Git commits. Their manifests, source references, license information, validation reports, and reproducible preparation instructions should remain documented.

The datasets described here are project development sources, not live operational fleet telemetry.

## 10. Current Development Status

VoltOps has implemented substantial foundations across its backend, frontend, optimization, simulation, and machine-learning components.

| Component | Reported implementation |
|---|---|
| Frontend | React dashboards and operational interfaces |
| Backend | FastAPI services and REST APIs |
| Database | PostgreSQL/PostGIS schema and migrations |
| Optimization | OR-Tools CP-SAT dispatch and charging optimization |
| Simulation | SimPy digital twin and disruption scenarios |
| Machine Learning | Four predictive model pipelines with validation |
| Real-Time Layer | WebSocket event infrastructure |
| Infrastructure | Docker Compose and monitoring configuration |
| Testing | 22 pytest suites (unit, auth, integration, security, E2E) + 14 Vitest specs |

## 10.1 Verified Local Development Startup

```powershell
# 1. Start PostgreSQL (PostGIS) & Redis
docker compose up -d postgres redis

# 2. Apply Alembic migrations (head: c3a9d812e4f0)
02-backend\.venv\Scripts\alembic.exe -c 02-backend\alembic.ini upgrade head

# 3. Seed an initial development administrator (supply credentials via env or CLI)
02-backend\.venv\Scripts\python.exe 10-scripts\utilities\seed_dev_admin.py --email dev-admin@voltops.io --role org_admin

# 4. Run Backend (http://localhost:8000) & Frontend (http://localhost:5173)
02-backend\.venv\Scripts\uvicorn.exe app.main:app --app-dir 02-backend --host 0.0.0.0 --port 8000
cd 01-frontend; npm run dev -- --host 0.0.0.0 --port 5173
```

### Predictive model validation

| Model | Validation outcome |
|---|---|
| EV energy prediction | Rejected; physics-based fallback used |
| Charging duration | Approved |
| Delivery time | Approved |
| Hourly demand forecast | Approved |

These outcomes reflect reported development-stage validation, not a guarantee of production performance.

### Important scope boundaries

- VoltOps is currently designed as a software-only platform.
- Physical GPS devices, OCPP charger integrations, and hardware telemetry are outside the current scope.
- Simulated and demo data must be labeled clearly.
- Live production deployment and full-stack runtime verification must be completed before claiming production readiness.
- Energy savings and ROI must be calculated from comparable workloads and validated operational inputs, not assumed.

## 11. Product Flow: From Data to Decisions

```mermaid
flowchart TD
    A["Import Fleet, Orders, Tariffs & Depot Data"]
    B["Validate Data & Provenance"]
    C["Build Operational State"]
    D["Predict Energy, Time & Demand"]
    E["Optimize Vehicle Dispatch"]
    F["Optimize Charging Schedule"]
    G["Validate Operational Constraints"]
    H["Simulate Operational Scenarios"]
    I["Explain Decisions & Compare Baseline"]
    J["Present Fleet, Energy & ROI Dashboards"]
    K["Review and Approve Operational Plan"]

    A --> B --> C --> D --> E --> F --> G
    G --> H --> I --> J --> K
    H -->|Disruption detected| E
```

## 12. Future Direction

The next stages of VoltOps development focus on:

- Full-stack stabilization and deployment verification.
- Advanced fleet and depot analytics.
- Predictive energy and demand intelligence.
- Financial intelligence and transparent ROI analysis.
- Explainable recommendations.
- Advanced what-if scenario planning.
- Improved optimization performance and reliability.
- Enterprise security, tenant isolation, and auditability.

The long-term vision is to make VoltOps a reliable intelligence layer for commercial EV fleet and depot energy operations.

---

## Built for Smarter Electric Mobility

**VoltOps Intelligence**

*Dispatch smarter. Charge strategically. Optimize every kilowatt.*

> "The future of electric mobility isn't just about moving vehicles. It's about making every journey, every charge, and every unit of energy work intelligently."
