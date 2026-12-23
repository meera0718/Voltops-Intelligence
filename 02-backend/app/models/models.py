from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from geoalchemy2 import Geometry
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ==============================================================================
# 1. DATA PROVENANCE
# ==============================================================================


class Dataset(Base):
    __tablename__ = "datasets"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    publisher: Mapped[str] = mapped_column(String(255), nullable=False)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    license: Mapped[str] = mapped_column(String(120), nullable=False)
    publication_period: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    versions: Mapped[list[DatasetVersion]] = relationship(back_populates="dataset")
    runs: Mapped[list[IngestionRun]] = relationship(back_populates="dataset")


class DatasetVersion(Base):
    __tablename__ = "dataset_versions"
    __table_args__ = (UniqueConstraint("dataset_id", "file_checksum_sha256", name="uq_dataset_checksum"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    version_tag: Mapped[str] = mapped_column(String(64), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    source_row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    columns_json: Mapped[list | dict | None] = mapped_column(JSONB)
    downloaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    dataset: Mapped[Dataset] = relationship(back_populates="versions")


class IngestionRun(Base):
    __tablename__ = "ingestion_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    dataset_version_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("dataset_versions.id", ondelete="SET NULL"))
    transformation_version: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    original_row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    accepted_row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rejected_row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_summary: Mapped[str | None] = mapped_column(Text)

    dataset: Mapped[Dataset] = relationship(back_populates="runs")
    errors: Mapped[list[IngestionError]] = relationship(back_populates="ingestion_run")


class IngestionError(Base):
    __tablename__ = "ingestion_errors"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ingestion_run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("ingestion_runs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_row_number: Mapped[int | None] = mapped_column(Integer)
    source_identifier: Mapped[str | None] = mapped_column(String(255))
    error_code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    error_message: Mapped[str] = mapped_column(Text, nullable=False)
    raw_payload_json: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    ingestion_run: Mapped[IngestionRun] = relationship(back_populates="errors")


# ==============================================================================
# 2. ORGANIZATIONS AND DEPOTS
# ==============================================================================


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="INR")
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="Asia/Kolkata")
    is_demo_config: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    settings_json: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Depot(Base):
    __tablename__ = "depots"
    __table_args__ = (UniqueConstraint("organization_id", "code", name="uq_depot_org_code"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    address: Mapped[str] = mapped_column(Text, nullable=False)
    city: Mapped[str] = mapped_column(String(120), nullable=False)
    region: Mapped[str] = mapped_column(String(120), nullable=False)
    country: Mapped[str | None] = mapped_column(String(16))
    region_code: Mapped[str | None] = mapped_column(String(48), index=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[object | None] = mapped_column(Geometry(geometry_type="POINT", srid=4326))
    source_dataset_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("datasets.id", ondelete="SET NULL"))
    source_record_id: Mapped[str | None] = mapped_column(String(255))
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False, default="SIMULATED_DEMO_DATA")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    role: Mapped[str] = mapped_column(String(40), nullable=False, default="analyst")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    email_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    auth_provider: Mapped[str] = mapped_column(String(32), nullable=False, default="local")
    google_sub: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True, index=True)
    terms_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class EmailVerificationToken(Base):
    __tablename__ = "email_verification_tokens"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(120))
    details_json: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    depot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("depots.id", ondelete="SET NULL"), index=True)
    severity: Mapped[str] = mapped_column(String(24), nullable=False, default="info")
    category: Mapped[str] = mapped_column(String(48), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    link_path: Mapped[str | None] = mapped_column(String(255))
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False, default="PRODUCTION_API")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class DepotElectricalConfig(Base):
    __tablename__ = "depot_electrical_configs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    depot_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("depots.id", ondelete="CASCADE"), nullable=False, index=True)
    power_limit_kw: Mapped[float] = mapped_column(Float, nullable=False)
    transformer_capacity_kva: Mapped[float] = mapped_column(Float, nullable=False)
    power_factor: Mapped[float] = mapped_column(Float, nullable=False, default=0.94)
    bess_capacity_kwh: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date)
    is_demo_config: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# ==============================================================================
# 3. FLEET
# ==============================================================================


class Vehicle(Base):
    __tablename__ = "vehicles"
    __table_args__ = (UniqueConstraint("organization_id", "code", name="uq_vehicle_org_code"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    depot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("depots.id", ondelete="SET NULL"), index=True)
    code: Mapped[str] = mapped_column(String(80), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(48), nullable=False)
    battery_capacity_kwh: Mapped[float | None] = mapped_column(Float)
    efficiency_kwh_per_km: Mapped[float | None] = mapped_column(Float)
    payload_capacity_kg: Mapped[float | None] = mapped_column(Float)
    max_charging_power_kw: Mapped[float | None] = mapped_column(Float)
    connector_type: Mapped[str | None] = mapped_column(String(32))
    current_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unavailable")
    source_identifier_type: Mapped[str | None] = mapped_column(String(40))
    source_dataset_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("datasets.id", ondelete="SET NULL"))
    source_record_id: Mapped[str | None] = mapped_column(String(255))
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False, default="SIMULATED_DEMO_DATA")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class VehicleTelemetry(Base):
    __tablename__ = "vehicle_telemetry"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    vehicle_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vehicles.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[object | None] = mapped_column(Geometry(geometry_type="POINT", srid=4326))
    speed_kmh: Mapped[float | None] = mapped_column(Float)
    heading_deg: Mapped[float | None] = mapped_column(Float)
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False)
    source_dataset_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("datasets.id", ondelete="SET NULL"))


class VehicleBatteryReading(Base):
    __tablename__ = "vehicle_battery_readings"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    vehicle_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vehicles.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    soc_percent: Mapped[float | None] = mapped_column(Float)
    battery_health_pct: Mapped[float | None] = mapped_column(Float)
    battery_capacity_kwh: Mapped[float | None] = mapped_column(Float)
    usable_energy_kwh: Mapped[float | None] = mapped_column(Float)
    temperature_c: Mapped[float | None] = mapped_column(Float)
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False)
    source_dataset_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("datasets.id", ondelete="SET NULL"))
    source_record_id: Mapped[str | None] = mapped_column(String(255))


class VehicleStatusHistory(Base):
    __tablename__ = "vehicle_status_history"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    vehicle_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vehicles.id", ondelete="CASCADE"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False)


# ==============================================================================
# 4. ORDERS AND DELIVERY
# ==============================================================================


class DeliveryOrder(Base):
    __tablename__ = "delivery_orders"
    __table_args__ = (
        UniqueConstraint("organization_id", "external_order_id", "source_dataset_id", name="uq_order_source"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    depot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("depots.id", ondelete="SET NULL"), index=True)
    external_order_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    region_code: Mapped[str | None] = mapped_column(String(64))
    city: Mapped[str | None] = mapped_column(String(120))
    country: Mapped[str | None] = mapped_column(String(16))
    pickup_lat: Mapped[float | None] = mapped_column(Float)
    pickup_lng: Mapped[float | None] = mapped_column(Float)
    pickup_geom: Mapped[object | None] = mapped_column(Geometry(geometry_type="POINT", srid=4326))
    delivery_lat: Mapped[float | None] = mapped_column(Float)
    delivery_lng: Mapped[float | None] = mapped_column(Float)
    delivery_geom: Mapped[object | None] = mapped_column(Geometry(geometry_type="POINT", srid=4326))
    window_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    window_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    pickup_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    delivery_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_minutes: Mapped[float | None] = mapped_column(Float)
    distance_km: Mapped[float | None] = mapped_column(Float)
    payload_kg: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="completed", index=True)
    source_dataset_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("datasets.id", ondelete="SET NULL"))
    source_record_id: Mapped[str | None] = mapped_column(String(255))
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False, default="REAL_HISTORICAL_DATA")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DeliveryEvent(Base):
    __tablename__ = "delivery_events"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    order_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("delivery_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(48), nullable=False)
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    geom: Mapped[object | None] = mapped_column(Geometry(geometry_type="POINT", srid=4326))
    source_dataset_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("datasets.id", ondelete="SET NULL"))
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False)


class VehicleAssignment(Base):
    __tablename__ = "vehicle_assignments"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    order_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("delivery_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    vehicle_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vehicles.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False)


class DeliveryRoute(Base):
    __tablename__ = "delivery_routes"
    __table_args__ = (UniqueConstraint("source_dataset_id", "source_record_id", name="uq_route_source_record"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    order_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("delivery_orders.id", ondelete="SET NULL"), index=True)
    route_name: Mapped[str] = mapped_column(String(255), nullable=False)
    road_type: Mapped[str | None] = mapped_column(String(64))
    region_code: Mapped[str | None] = mapped_column(String(48))
    city: Mapped[str | None] = mapped_column(String(120))
    country: Mapped[str | None] = mapped_column(String(16))
    distance_km: Mapped[float | None] = mapped_column(Float)
    route_geom: Mapped[object | None] = mapped_column(Geometry(geometry_type="LINESTRING", srid=4326))
    source_dataset_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("datasets.id", ondelete="SET NULL"))
    source_record_id: Mapped[str | None] = mapped_column(String(255))
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# ==============================================================================
# 5. CHARGING
# ==============================================================================


class Charger(Base):
    __tablename__ = "chargers"
    __table_args__ = (
        UniqueConstraint("organization_id", "external_charger_id", "source_dataset_id", name="uq_charger_source"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    depot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("depots.id", ondelete="SET NULL"), index=True)
    external_charger_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    charger_company: Mapped[str | None] = mapped_column(String(120))
    location_category: Mapped[str | None] = mapped_column(String(120))
    charger_type: Mapped[str | None] = mapped_column(String(120))
    ac_dc_mode: Mapped[str | None] = mapped_column(String(16), index=True)
    max_power_kw: Mapped[float | None] = mapped_column(Float)
    connector_type: Mapped[str | None] = mapped_column(String(48))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="historical")
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    geom: Mapped[object | None] = mapped_column(Geometry(geometry_type="POINT", srid=4326))
    source_dataset_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("datasets.id", ondelete="SET NULL"))
    source_record_id: Mapped[str | None] = mapped_column(String(255))
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False, default="REAL_HISTORICAL_DATA")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ChargingSession(Base):
    __tablename__ = "charging_sessions"
    __table_args__ = (
        UniqueConstraint("source_dataset_id", "external_session_id", name="uq_session_source_ext_id"),
        Index("ix_charging_sessions_start_time", "start_time"),
        Index("ix_charging_sessions_depot_start", "depot_id", "start_time"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    depot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("depots.id", ondelete="SET NULL"), index=True)
    charger_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("chargers.id", ondelete="CASCADE"), nullable=False, index=True)
    vehicle_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("vehicles.id", ondelete="SET NULL"), index=True)
    external_session_id: Mapped[str] = mapped_column(String(128), nullable=False)
    external_user_id: Mapped[str | None] = mapped_column(String(128))
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_minutes: Mapped[float] = mapped_column(Float, nullable=False)
    energy_demand_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    avg_power_kw: Mapped[float | None] = mapped_column(Float)
    charging_type: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="completed")
    start_soc_pct: Mapped[float | None] = mapped_column(Float)
    end_soc_pct: Mapped[float | None] = mapped_column(Float)
    source_dataset_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    source_row_number: Mapped[int | None] = mapped_column(Integer)
    source_record_id: Mapped[str | None] = mapped_column(String(255))
    measurement_category: Mapped[str] = mapped_column(String(32), nullable=False, default="SESSION_REPORTED")
    energy_unit: Mapped[str] = mapped_column(String(16), nullable=False, default="kWh")
    power_unit: Mapped[str] = mapped_column(String(16), nullable=False, default="kW")
    calculation_method: Mapped[str | None] = mapped_column(Text)
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False, default="REAL_HISTORICAL_DATA")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ChargingPowerReading(Base):
    __tablename__ = "charging_power_readings"
    __table_args__ = (
        UniqueConstraint("session_id", "reading_time", name="uq_power_reading_session_time"),
        Index("ix_power_readings_time", "reading_time"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("charging_sessions.id", ondelete="CASCADE"), nullable=False)
    charger_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("chargers.id", ondelete="CASCADE"), nullable=False, index=True)
    reading_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    power_kw: Mapped[float] = mapped_column(Float, nullable=False)
    energy_interval_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    is_reconstructed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    measurement_category: Mapped[str] = mapped_column(String(32), nullable=False, default="RECONSTRUCTED")
    power_unit: Mapped[str] = mapped_column(String(16), nullable=False, default="kW")
    energy_unit: Mapped[str] = mapped_column(String(16), nullable=False, default="kWh")
    calculation_method: Mapped[str | None] = mapped_column(Text)
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False, default="RECONSTRUCTED_DATA")
    source_dataset_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("datasets.id", ondelete="SET NULL"))


class ChargerStatusHistory(Base):
    __tablename__ = "charger_status_history"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    charger_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("chargers.id", ondelete="CASCADE"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False)


# ==============================================================================
# 6. ENERGY & TARIFFS
# ==============================================================================


class EnergyMeterReading(Base):
    __tablename__ = "energy_meter_readings"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    depot_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("depots.id", ondelete="CASCADE"), nullable=False, index=True)
    reading_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    active_power_kw: Mapped[float] = mapped_column(Float, nullable=False)
    apparent_power_kva: Mapped[float | None] = mapped_column(Float)
    energy_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    is_reconstructed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    measurement_category: Mapped[str] = mapped_column(String(32), nullable=False, default="RECONSTRUCTED")
    calculation_method: Mapped[str | None] = mapped_column(Text)
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False)
    source_dataset_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("datasets.id", ondelete="SET NULL"))


class EnergyTariff(Base):
    __tablename__ = "energy_tariffs"
    __table_args__ = (UniqueConstraint("organization_id", "code", "effective_from", name="uq_tariff_code_eff"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    depot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("depots.id", ondelete="SET NULL"), index=True)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    consumer_category: Mapped[str] = mapped_column(String(120), nullable=False)
    regulator: Mapped[str] = mapped_column(String(120), nullable=False)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="INR")
    unit: Mapped[str] = mapped_column(String(16), nullable=False, default="kWh")
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date)
    tax_rate_pct: Mapped[Decimal] = mapped_column(Numeric(6, 3), nullable=False, default=Decimal("0.000"))
    fixed_charge_monthly: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    approval_status: Mapped[str] = mapped_column(String(32), nullable=False, default="IMPORTED_UNVERIFIED", index=True)
    verified_by_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rejection_reason: Mapped[str | None] = mapped_column(Text)
    document_filename: Mapped[str | None] = mapped_column(String(255))
    document_checksum_sha256: Mapped[str | None] = mapped_column(String(128))
    verification_notes: Mapped[str | None] = mapped_column(Text)
    source_dataset_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("datasets.id", ondelete="SET NULL"))
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False, default="REAL_HISTORICAL_DATA")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    periods: Mapped[list[TariffPeriod]] = relationship(back_populates="tariff", cascade="all, delete-orphan")


class TariffPeriod(Base):
    __tablename__ = "tariff_periods"
    __table_args__ = (UniqueConstraint("tariff_id", "name", "start_hour", "end_hour", name="uq_tariff_period_slot"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tariff_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("energy_tariffs.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(48), nullable=False)
    start_hour: Mapped[int] = mapped_column(Integer, nullable=False)
    end_hour: Mapped[int] = mapped_column(Integer, nullable=False)
    energy_rate_per_kwh: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    demand_charge_per_kw: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False, default=Decimal("0.0000"))
    demand_charge_per_kva: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False, default=Decimal("0.0000"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    tariff: Mapped[EnergyTariff] = relationship(back_populates="periods")


class EnergyCostRecord(Base):
    __tablename__ = "energy_cost_records"
    __table_args__ = (UniqueConstraint("session_id", "billing_hour", "tariff_id", name="uq_cost_session_hour_tariff"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    depot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("depots.id", ondelete="SET NULL"), index=True)
    session_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("charging_sessions.id", ondelete="CASCADE"), index=True)
    tariff_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("energy_tariffs.id", ondelete="CASCADE"), nullable=False)
    tariff_period_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("tariff_periods.id", ondelete="SET NULL"))
    billing_hour: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    energy_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    energy_cost_amount: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    demand_cost_amount: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False, default=Decimal("0.0000"))
    total_cost_amount: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="INR")
    is_reconstructed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False, default="RECONSTRUCTED_DATA")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# ==============================================================================
# 7. OPTIMIZATION
# ==============================================================================


class OptimizationRun(Base):
    __tablename__ = "optimization_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    depot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("depots.id", ondelete="SET NULL"), index=True)
    run_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    objective: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    validation_status: Mapped[str] = mapped_column(String(40), nullable=False)
    feasible: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    depot_power_cap_kw: Mapped[float] = mapped_column(Float, nullable=False)
    planning_horizon_hours: Mapped[int] = mapped_column(Integer, nullable=False)
    solve_time_seconds: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False, default="OPTIMIZATION_OUTPUT")
    solver_status: Mapped[str] = mapped_column(String(32), nullable=False, default="UNKNOWN")
    solver_version: Mapped[str | None] = mapped_column(String(64))
    tariff_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("energy_tariffs.id", ondelete="SET NULL"))
    input_snapshot_json: Mapped[dict | None] = mapped_column(JSONB)
    constraints_json: Mapped[dict | None] = mapped_column(JSONB)
    error_message: Mapped[str | None] = mapped_column(Text)
    baseline_cost: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    optimized_cost: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class OptimizationAssignment(Base):
    __tablename__ = "optimization_assignments"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    optimization_run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("optimization_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    order_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("delivery_orders.id", ondelete="CASCADE"), nullable=False)
    vehicle_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("vehicles.id", ondelete="SET NULL"))
    estimated_departure: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    estimated_arrival: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    energy_required_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    feasible: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class OptimizationChargingSchedule(Base):
    __tablename__ = "optimization_charging_schedules"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    optimization_run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("optimization_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    vehicle_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("vehicles.id", ondelete="SET NULL"))
    charger_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("chargers.id", ondelete="SET NULL"))
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    allocated_power_kw: Mapped[float] = mapped_column(Float, nullable=False)
    target_soc_pct: Mapped[float] = mapped_column(Float, nullable=False)
    tariff_category: Mapped[str] = mapped_column(String(48), nullable=False)
    schedule_status: Mapped[str] = mapped_column(String(32), nullable=False, default="proposed")


class OptimizationMetric(Base):
    __tablename__ = "optimization_metrics"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    optimization_run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("optimization_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    scenario_type: Mapped[str] = mapped_column(String(32), nullable=False)
    operating_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    energy_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    peak_demand_kw: Mapped[float] = mapped_column(Float, nullable=False)
    total_energy_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    cost_per_delivery: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    fleet_utilization_pct: Mapped[float] = mapped_column(Float, nullable=False)
    delivery_completion_pct: Mapped[float] = mapped_column(Float, nullable=False)
    charger_utilization_pct: Mapped[float] = mapped_column(Float, nullable=False)
    workload_order_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class OptimizationExplanation(Base):
    __tablename__ = "optimization_explanations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    optimization_run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("optimization_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    entity_ref: Mapped[str] = mapped_column(String(120), nullable=False)
    metrics_detail: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(24), nullable=False)


# ==============================================================================
# 8. ANALYTICS AGGREGATES
# ==============================================================================


class HourlyEnergyAggregate(Base):
    __tablename__ = "hourly_energy_aggregates"
    __table_args__ = (
        UniqueConstraint("organization_id", "depot_id", "hour_timestamp", "data_origin", name="uq_hourly_agg"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    depot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("depots.id", ondelete="SET NULL"), index=True)
    hour_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    hour_of_day: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    session_count: Mapped[int] = mapped_column(Integer, nullable=False)
    total_energy_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    avg_power_kw: Mapped[float] = mapped_column(Float, nullable=False)
    peak_power_kw: Mapped[float] = mapped_column(Float, nullable=False)
    total_cost_amount: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False, default=Decimal("0.0000"))
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="INR")
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False)
    refreshed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DailyEnergyAggregate(Base):
    __tablename__ = "daily_energy_aggregates"
    __table_args__ = (
        UniqueConstraint("organization_id", "depot_id", "aggregate_date", "data_origin", name="uq_daily_agg"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    depot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("depots.id", ondelete="SET NULL"), index=True)
    aggregate_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    session_count: Mapped[int] = mapped_column(Integer, nullable=False)
    total_energy_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    peak_power_kw: Mapped[float] = mapped_column(Float, nullable=False)
    total_cost_amount: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False, default=Decimal("0.0000"))
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="INR")
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False)
    refreshed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class FleetPerformanceAggregate(Base):
    __tablename__ = "fleet_performance_aggregates"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    depot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("depots.id", ondelete="SET NULL"))
    aggregate_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    total_vehicles: Mapped[int] = mapped_column(Integer, nullable=False)
    active_vehicles: Mapped[int] = mapped_column(Integer, nullable=False)
    available_vehicles: Mapped[int] = mapped_column(Integer, nullable=False)
    charging_vehicles: Mapped[int] = mapped_column(Integer, nullable=False)
    in_transit_vehicles: Mapped[int] = mapped_column(Integer, nullable=False)
    maintenance_vehicles: Mapped[int] = mapped_column(Integer, nullable=False)
    completed_deliveries: Mapped[int] = mapped_column(Integer, nullable=False)
    pending_deliveries: Mapped[int] = mapped_column(Integer, nullable=False)
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False)
    refreshed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DepotPerformanceAggregate(Base):
    __tablename__ = "depot_performance_aggregates"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    depot_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("depots.id", ondelete="CASCADE"), nullable=False, index=True)
    aggregate_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    active_chargers: Mapped[int] = mapped_column(Integer, nullable=False)
    faulted_chargers: Mapped[int] = mapped_column(Integer, nullable=False)
    total_sessions: Mapped[int] = mapped_column(Integer, nullable=False)
    avg_duration_minutes: Mapped[float] = mapped_column(Float, nullable=False)
    total_energy_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    peak_demand_kw: Mapped[float] = mapped_column(Float, nullable=False)
    power_limit_kw: Mapped[float] = mapped_column(Float, nullable=False)
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False)
    refreshed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# ==============================================================================
# 9. SIMULATION ENGINE (SIMPY DIGITAL TWIN & CHAOS MODE)
# ==============================================================================


class SimulationRun(Base):
    __tablename__ = "simulation_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    depot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("depots.id", ondelete="SET NULL"), index=True)
    optimization_run_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("optimization_runs.id", ondelete="SET NULL"))
    run_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    scenario_name: Mapped[str] = mapped_column(String(160), nullable=False)
    scenario_type: Mapped[str] = mapped_column(String(48), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="COMPLETED")
    speed_multiplier: Mapped[float] = mapped_column(Float, nullable=False, default=10.0)
    duration_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=12)
    interval_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    random_seed: Mapped[int] = mapped_column(Integer, nullable=False, default=42)
    depot_power_cap_kw: Mapped[float] = mapped_column(Float, nullable=False, default=650.0)
    config_json: Mapped[dict | None] = mapped_column(JSONB)
    metrics_json: Mapped[dict | None] = mapped_column(JSONB)
    reoptimization_triggered: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    reoptimized_run_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    data_origin: Mapped[str] = mapped_column(String(40), nullable=False, default="SIMULATED_DEMO_DATA")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class SimulationEvent(Base):
    __tablename__ = "simulation_events"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    simulation_run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("simulation_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    sim_minute: Mapped[float] = mapped_column(Float, nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(24), nullable=False, default="info")
    entity_ref: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    impact_json: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# ==============================================================================
# 10. MACHINE LEARNING ENGINE REGISTRY & INFERENCE LOGS
# ==============================================================================


class MlModel(Base):
    __tablename__ = "ml_models"
    __table_args__ = (UniqueConstraint("model_name", "version", name="uq_ml_model_name_ver"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("organizations.id", ondelete="SET NULL"), index=True)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    version: Mapped[str] = mapped_column(String(48), nullable=False)
    algorithm: Mapped[str] = mapped_column(String(80), nullable=False)
    training_dataset: Mapped[str] = mapped_column(String(120), nullable=False)
    dataset_version: Mapped[str | None] = mapped_column(String(64))
    target_variable: Mapped[str] = mapped_column(String(80), nullable=False)
    features_json: Mapped[list | None] = mapped_column(JSONB)
    metrics_json: Mapped[dict | None] = mapped_column(JSONB)
    artifact_path: Mapped[str] = mapped_column(Text, nullable=False)
    approval_status: Mapped[str] = mapped_column(String(32), nullable=False, default="EVALUATED", index=True)
    train_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    eval_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    trained_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MlPrediction(Base):
    __tablename__ = "ml_predictions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("organizations.id", ondelete="SET NULL"), index=True)
    ml_model_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("ml_models.id", ondelete="SET NULL"))
    prediction_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False)
    is_fallback: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    fallback_reason: Mapped[str | None] = mapped_column(Text)
    input_json: Mapped[dict | None] = mapped_column(JSONB)
    predicted_value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    confidence_interval_json: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# ==============================================================================
# 11. REPORTING HISTORY (PHASE 8)
# ==============================================================================


class ReportHistory(Base):
    __tablename__ = "report_history"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    report_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    report_format: Mapped[str] = mapped_column(String(16), nullable=False, default="csv")
    filters_json: Mapped[dict | None] = mapped_column(JSONB)
    row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="GENERATED")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
