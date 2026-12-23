from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.v1.analytics.advanced_router import router as advanced_analytics_router
from app.api.v1.analytics.reports_router import router as reports_router
from app.api.v1.analytics_routes import router as analytics_router
from app.api.v1.dashboard_routes import router as dashboard_router
from app.api.v1.datasets_routes import router as datasets_router
from app.api.v1.energy.financial_router import router as financial_router
from app.api.v1.endpoints import (
    auth,
    depots_charging_energy,
    fleet_orders,
    ml,
    optimization,
    simulation,
    ws_routes,
)
from app.api.v1.optimization.scenario_router import router as scenario_router
from app.api.v1.organizations.admin_router import router as admin_router
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.logging import configure_logging
from app.middleware.security import SecurityHeadersMiddleware

configure_logging()
settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.3.0",
    description="Enterprise PostgreSQL + PostGIS + OR-Tools + SimPy + ML API for VoltOps Intelligence",
)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(SQLAlchemyError)
def sqlalchemy_exception_handler(_request: Request, exc: SQLAlchemyError) -> JSONResponse:
    return JSONResponse(
        status_code=503,
        content={
            "detail": "Database service is temporarily unavailable. Verify PostgreSQL is running.",
            "error_type": type(exc).__name__,
        },
    )


@app.get("/api/v1/health", tags=["System"])
def health_check() -> JSONResponse:
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
        return JSONResponse(
            status_code=200,
            content={"status": "healthy", "database": "connected", "version": app.version},
        )
    except SQLAlchemyError:
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "database": "unreachable", "version": app.version},
        )


app.include_router(auth.router, prefix="/api/v1")
app.include_router(fleet_orders.router, prefix="/api/v1")
app.include_router(depots_charging_energy.router, prefix="/api/v1")
app.include_router(optimization.router, prefix="/api/v1")
app.include_router(simulation.router, prefix="/api/v1")
app.include_router(ml.router, prefix="/api/v1")
app.include_router(ws_routes.router, prefix="/api/v1")
app.include_router(dashboard_router, prefix="/api/v1")
app.include_router(analytics_router, prefix="/api/v1")
app.include_router(advanced_analytics_router, prefix="/api/v1")
app.include_router(financial_router, prefix="/api/v1")
app.include_router(scenario_router, prefix="/api/v1")
app.include_router(reports_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")
app.include_router(datasets_router, prefix="/api/v1")
