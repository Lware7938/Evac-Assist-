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
    OCR_METER_READING = "ocr_meter_reading"
    IOT_SMART_METER = "iot_smart_meter"
    IOT_BMS_FEED = "iot_bms_feed"
    DISTRICT_ENERGY = "district_energy"
    BULK_TENANT_UPLOAD = "bulk_tenant_upload"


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


class DataVersionRecord(Base):
    """
    Data versioning for every ingested record.
    Maintains an immutable version history — every update creates a new version,
    preserving the complete audit trail for ESG compliance and regulatory review.
    """
    __tablename__ = "data_version_records"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    entity_type: Mapped[str] = mapped_column(String(100), nullable=False)  # "EnergyRecord", "UtilityBillUpload"
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    # Snapshot of the record at this version
    data_snapshot: Mapped[dict] = mapped_column(JSONB, nullable=False)
    change_summary: Mapped[Optional[str]] = mapped_column(Text)
    change_type: Mapped[str] = mapped_column(String(50), nullable=False)  # "create", "update", "reprocess", "correction"

    # Who/what made the change
    actor: Mapped[str] = mapped_column(String(255), nullable=False)  # user ID, "system", "ocr_engine", "bulk_ingest"
    source_operation: Mapped[str] = mapped_column(String(100))  # "byod_upload", "ocr_ingest", "api_pull", "manual_edit"

    # Confidence delta (track how confidence changes across versions)
    confidence_score: Mapped[Optional[float]] = mapped_column(Float)
    previous_confidence: Mapped[Optional[float]] = mapped_column(Float)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class OCRMeterReading(Base):
    """
    OCR-extracted meter reading from handwritten or photographed meter images.
    Stores the raw OCR output, parsed values, and per-field confidence scores
    so auditors know exactly what to verify.
    """
    __tablename__ = "ocr_meter_readings"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    building_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("buildings.id"), nullable=False)
    upload_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))

    # Source image
    image_file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    image_file_hash: Mapped[str] = mapped_column(String(64))
    image_format: Mapped[str] = mapped_column(String(20))  # "jpg", "png", "heic", "pdf"

    # OCR results
    raw_ocr_text: Mapped[Optional[str]] = mapped_column(Text)  # Full OCR output
    ocr_engine: Mapped[str] = mapped_column(String(50), default="tesseract")  # "tesseract", "google_vision", "claude_vision"

    # Parsed fields with per-field confidence
    parsed_fields: Mapped[dict] = mapped_column(JSONB, default=dict)
    # Structure: {
    #   "meter_id": {"value": "M-12345", "confidence": 0.95, "needs_review": false},
    #   "reading_value": {"value": 45230.5, "confidence": 0.82, "needs_review": true},
    #   "reading_date": {"value": "2026-02-15", "confidence": 0.91, "needs_review": false},
    #   "reading_unit": {"value": "kWh", "confidence": 0.97, "needs_review": false},
    #   "meter_type": {"value": "electric", "confidence": 0.88, "needs_review": false},
    # }

    # Extracted values (post-parsing)
    meter_id: Mapped[Optional[str]] = mapped_column(String(100))
    reading_value: Mapped[Optional[float]] = mapped_column(Float)
    reading_unit: Mapped[Optional[str]] = mapped_column(String(50))  # "kWh", "therms", "gallons", "mlbs"
    reading_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    meter_type: Mapped[Optional[str]] = mapped_column(String(50))  # "electric", "gas", "water", "steam"

    # Confidence & review
    overall_confidence: Mapped[float] = mapped_column(Float, default=0.0)  # 0.0–1.0
    fields_needing_review: Mapped[Optional[list]] = mapped_column(JSONB, default=list)
    # ["reading_value", "reading_date"] — fields below confidence threshold
    review_status: Mapped[str] = mapped_column(String(50), default="pending")
    # "pending", "auto_accepted", "auditor_verified", "auditor_corrected", "rejected"
    reviewer_notes: Mapped[Optional[str]] = mapped_column(Text)
    verified_by: Mapped[Optional[str]] = mapped_column(String(255))
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Link to created EnergyRecord (after acceptance)
    energy_record_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    # Relationships
    building: Mapped["Building"] = relationship("Building")


class BulkUploadJob(Base):
    """
    Tracks bulk upload jobs for 100+ tenant files simultaneously.
    Manages parallel processing, per-file status, and aggregate results.
    """
    __tablename__ = "bulk_upload_jobs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    building_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("buildings.id"), nullable=False)

    # Job metadata
    job_name: Mapped[Optional[str]] = mapped_column(String(255))
    total_files: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    processed_files: Mapped[int] = mapped_column(Integer, default=0)
    successful_files: Mapped[int] = mapped_column(Integer, default=0)
    failed_files: Mapped[int] = mapped_column(Integer, default=0)

    # Per-file status tracking
    file_statuses: Mapped[list] = mapped_column(JSONB, default=list)
    # [{filename, status, rows_ingested, errors, confidence, tenant_id}, ...]

    # Aggregate results
    total_rows_ingested: Mapped[int] = mapped_column(Integer, default=0)
    total_energy_records_created: Mapped[int] = mapped_column(Integer, default=0)
    aggregate_confidence: Mapped[Optional[float]] = mapped_column(Float)
    date_range_start: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    date_range_end: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Job state
    status: Mapped[str] = mapped_column(String(50), default="pending")
    # "pending", "processing", "completed", "completed_with_errors", "failed"
    progress_pct: Mapped[int] = mapped_column(Integer, default=0)
    error_summary: Mapped[Optional[str]] = mapped_column(Text)

    initiated_by: Mapped[Optional[str]] = mapped_column(String(255))
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    # Relationships
    building: Mapped["Building"] = relationship("Building")


class IoTSensorFeed(Base):
    """
    IoT sensor data feed configuration.
    Supports smart meters, sub-meters, and BMS data streams.
    """
    __tablename__ = "iot_sensor_feeds"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    building_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("buildings.id"), nullable=False)

    # Feed identification
    feed_name: Mapped[str] = mapped_column(String(255), nullable=False)
    feed_type: Mapped[str] = mapped_column(String(50), nullable=False)
    # "smart_meter", "sub_meter", "bms_stream", "ct_sensor", "pulse_counter"
    protocol: Mapped[str] = mapped_column(String(50), nullable=False)
    # "mqtt", "http_push", "modbus_tcp", "bacnet_cov", "rest_poll"

    # Connection config
    endpoint_url: Mapped[Optional[str]] = mapped_column(String(500))
    mqtt_topic: Mapped[Optional[str]] = mapped_column(String(255))
    api_key: Mapped[Optional[str]] = mapped_column(String(255))  # Encrypted in production
    poll_interval_seconds: Mapped[int] = mapped_column(Integer, default=300)

    # Data mapping
    meter_type: Mapped[str] = mapped_column(String(50))  # "electric", "gas", "water", "steam", "chilled_water"
    unit: Mapped[str] = mapped_column(String(50))  # "kWh", "therms", "gallons", "mlbs", "ton_hrs"
    scale_factor: Mapped[float] = mapped_column(Float, default=1.0)
    cumulative: Mapped[bool] = mapped_column(Boolean, default=True)  # Cumulative vs. interval readings

    # Health
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_reading_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    last_reading_value: Mapped[Optional[float]] = mapped_column(Float)
    last_error: Mapped[Optional[str]] = mapped_column(Text)
    readings_today: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    # Relationships
    building: Mapped["Building"] = relationship("Building")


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
