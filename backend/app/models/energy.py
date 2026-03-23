"""
Energy Data Models
Green Button, utility bill, and metering data with full provenance tracking.
"""
import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Float, Integer, DateTime, Boolean, Text, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
import enum

from app.database import Base


class DataSource(str, enum.Enum):
    GREEN_BUTTON_CONNECT = "green_button_connect"
    GREEN_BUTTON_CSV = "green_button_csv"
    AI_BILL_EXTRACTION = "ai_bill_extraction"
    MANUAL_ENTRY = "manual_entry"
    BMS_BACNET = "bms_bacnet"
    BMS_MODBUS = "bms_modbus"
    ENERGY_STAR_API = "energy_star_api"
    BYOD_UPLOAD = "byod_upload"
    UTILITY_API = "utility_api"


class DataFreshnessCategory(str, enum.Enum):
    LIVE = "live"        # < 5 minutes old
    CACHED = "cached"    # 5 min – 24 hours old
    ESTIMATED = "est"    # > 24 hours old or interpolated


class EnergyRecord(Base):
    """
    Single energy consumption record from any source.
    Implements full audit-grade data lineage per EcoGuard data freshness spec.
    """
    __tablename__ = "energy_records"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    building_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("buildings.id"), nullable=False)

    # Time interval
    interval_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    interval_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    interval_duration_minutes: Mapped[int] = mapped_column(Integer, default=60)

    # Measurements
    electricity_kwh: Mapped[Optional[float]] = mapped_column(Float)
    natural_gas_therms: Mapped[Optional[float]] = mapped_column(Float)
    fuel_oil_gallons: Mapped[Optional[float]] = mapped_column(Float)
    steam_mlbs: Mapped[Optional[float]] = mapped_column(Float)
    chilled_water_tonhrs: Mapped[Optional[float]] = mapped_column(Float)
    demand_kw: Mapped[Optional[float]] = mapped_column(Float)       # Peak demand
    solar_kwh: Mapped[Optional[float]] = mapped_column(Float)       # On-site generation

    # Cost
    electricity_cost_usd: Mapped[Optional[float]] = mapped_column(Float)
    natural_gas_cost_usd: Mapped[Optional[float]] = mapped_column(Float)
    total_cost_usd: Mapped[Optional[float]] = mapped_column(Float)

    # ── DATA LINEAGE (Audit-grade provenance) ──────────────────────────────
    data_source: Mapped[DataSource] = mapped_column(SAEnum(DataSource), nullable=False)
    source_api_name: Mapped[Optional[str]] = mapped_column(String(100))       # "Green Button Connect v1.6"
    source_api_endpoint: Mapped[Optional[str]] = mapped_column(String(500))   # Full URL called
    source_file_name: Mapped[Optional[str]] = mapped_column(String(255))      # Original upload filename
    source_file_hash: Mapped[Optional[str]] = mapped_column(String(64))       # SHA-256 of source file
    fetched_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))  # When data was pulled
    transformation_log: Mapped[Optional[list]] = mapped_column(JSONB, default=list)  # List of transforms applied
    raw_data_snapshot: Mapped[Optional[dict]] = mapped_column(JSONB)           # Original raw record

    # ── DATA FRESHNESS & QUALITY ───────────────────────────────────────────
    freshness_category: Mapped[DataFreshnessCategory] = mapped_column(
        SAEnum(DataFreshnessCategory), default=DataFreshnessCategory.CACHED
    )
    confidence_score: Mapped[float] = mapped_column(Float, default=1.0)       # 0.0 – 1.0
    quality_flags: Mapped[Optional[list]] = mapped_column(JSONB, default=list) # ["estimated", "gap_filled", ...]
    data_quality_score: Mapped[Optional[float]] = mapped_column(Float)         # 0–100 audit-grade score
    is_estimated: Mapped[bool] = mapped_column(Boolean, default=False)         # Interpolated/estimated?
    estimation_method: Mapped[Optional[str]] = mapped_column(String(100))      # How estimated

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    # Relationships
    building: Mapped["Building"] = relationship("Building", back_populates="energy_records")


class DataProvenanceLog(Base):
    """
    Immutable audit trail for data operations.
    Required for enterprise ESG buyers and regulators.
    """
    __tablename__ = "data_provenance_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    building_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    entity_type: Mapped[str] = mapped_column(String(100))       # "EnergyRecord", "CarbonRecord", etc.
    entity_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    operation: Mapped[str] = mapped_column(String(50))           # "fetch", "transform", "estimate", "export"
    actor: Mapped[str] = mapped_column(String(255))              # API name, user ID, or "system"
    source_details: Mapped[dict] = mapped_column(JSONB, nullable=False)
    result_summary: Mapped[Optional[dict]] = mapped_column(JSONB)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    session_id: Mapped[Optional[str]] = mapped_column(String(100))


class UtilityBillUpload(Base):
    """Tracks BYOD utility bill uploads and their processing status."""
    __tablename__ = "utility_bill_uploads"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    building_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("buildings.id"), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[str] = mapped_column(String(50))   # "pdf", "csv", "image"
    file_path: Mapped[str] = mapped_column(String(500))
    file_hash: Mapped[str] = mapped_column(String(64))
    file_size_bytes: Mapped[int] = mapped_column(Integer)

    # Processing state
    processing_status: Mapped[str] = mapped_column(String(50), default="pending")
    # pending → processing → success / failed
    processing_progress: Mapped[int] = mapped_column(Integer, default=0)  # 0-100%
    processing_log: Mapped[Optional[list]] = mapped_column(JSONB, default=list)
    error_message: Mapped[Optional[str]] = mapped_column(Text)

    # Extracted data
    extracted_data: Mapped[Optional[dict]] = mapped_column(JSONB)
    extraction_confidence: Mapped[Optional[float]] = mapped_column(Float)
    validation_errors: Mapped[Optional[list]] = mapped_column(JSONB, default=list)
    auto_mapped_fields: Mapped[Optional[dict]] = mapped_column(JSONB)  # Auto-detected field mappings

    # Coverage
    bill_period_start: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    bill_period_end: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    uploaded_by: Mapped[Optional[str]] = mapped_column(String(255))
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    processed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
