from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.v1.analytics_routes import router as analytics_router
from app.api.v1.dashboard_routes import router as dashboard_router
from app.api.v1.datasets_routes import router as datasets_router
from app.api.v1.endpoints import (
    auth,
    depots_charging_energy,
    fleet_orders,
    ml,
    optimization,
    simulation,
    ws_routes,
)
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.logging import configure_logging

configure_logging()
settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.2.0",
    description="Enterprise PostgreSQL + PostGIS + OR-Tools API for VoltOps Intelligence",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/v1/health", tags=["System"])
def health_check() -> dict[str, str]:
    with SessionLocal() as db:
        db.execute(text("SELECT 1"))
    return {"status": "healthy", "database": "connected"}


app.include_router(auth.router, prefix="/api/v1")
app.include_router(fleet_orders.router, prefix="/api/v1")
app.include_router(depots_charging_energy.router, prefix="/api/v1")
app.include_router(optimization.router, prefix="/api/v1")
app.include_router(simulation.router, prefix="/api/v1")
app.include_router(ml.router, prefix="/api/v1")
app.include_router(ws_routes.router, prefix="/api/v1")
app.include_router(dashboard_router, prefix="/api/v1")
app.include_router(analytics_router, prefix="/api/v1")
app.include_router(datasets_router, prefix="/api/v1")
