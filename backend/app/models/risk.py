"""
Risk Scoring and ESG Reporting Models
Composite risk scores, GRI/SASB frameworks, and ESG report tracking.
"""
import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Float, Integer, DateTime, Boolean, Text, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
import enum

from app.database import Base


class RiskScore(Base):
    """
    Composite energy/climate risk score for a building.
    Methodology validated through third-party university partnership (UMBC/bwtech).
    """
    __tablename__ = "risk_scores"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    building_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("buildings.id"), nullable=False)
    score_version: Mapped[str] = mapped_column(String(20), default="1.0")  # Methodology version
    scoring_period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    scoring_period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    # ── COMPOSITE RISK SCORE (0–100, lower = better) ────────────────────
    composite_score: Mapped[float] = mapped_column(Float, nullable=False)
    risk_category: Mapped[str] = mapped_column(String(20))  # low/medium/high/critical

    # Sub-scores (each 0–100)
    energy_intensity_score: Mapped[float] = mapped_column(Float)      # EUI vs. benchmark
    carbon_intensity_score: Mapped[float] = mapped_column(Float)      # GHG intensity
    beps_compliance_score: Mapped[float] = mapped_column(Float)       # Distance from BEPS target
    energy_cost_risk_score: Mapped[float] = mapped_column(Float)      # Cost volatility exposure
    resilience_score: Mapped[float] = mapped_column(Float)            # Grid outage vulnerability
    trend_score: Mapped[float] = mapped_column(Float)                 # 12-month EUI trend

    # ── SCORE WEIGHTS (must sum to 1.0) ────────────────────────────────
    weight_energy_intensity: Mapped[float] = mapped_column(Float, default=0.25)
    weight_carbon_intensity: Mapped[float] = mapped_column(Float, default=0.20)
    weight_beps_compliance: Mapped[float] = mapped_column(Float, default=0.25)
    weight_energy_cost: Mapped[float] = mapped_column(Float, default=0.10)
    weight_resilience: Mapped[float] = mapped_column(Float, default=0.10)
    weight_trend: Mapped[float] = mapped_column(Float, default=0.10)

    # ── DATA INPUTS (for reproducibility / audit) ───────────────────────
    eui_actual: Mapped[Optional[float]] = mapped_column(Float)
    eui_benchmark: Mapped[Optional[float]] = mapped_column(Float)
    carbon_intensity_kgco2_sqft: Mapped[Optional[float]] = mapped_column(Float)
    energy_star_score: Mapped[Optional[int]] = mapped_column(Integer)
    beps_target_eui: Mapped[Optional[float]] = mapped_column(Float)
    input_data_freshness: Mapped[Optional[str]] = mapped_column(String(20))
    input_confidence: Mapped[Optional[float]] = mapped_column(Float)

    # ── METHODOLOGY DOCUMENTATION ────────────────────────────────────────
    methodology_reference: Mapped[str] = mapped_column(
        String(500),
        default="EcoGuard Risk Scoring Methodology v1.0 — UMBC Research Partnership"
    )
    peer_review_doi: Mapped[Optional[str]] = mapped_column(String(200))

    # AI narrative
    risk_narrative: Mapped[Optional[str]] = mapped_column(Text)
    key_risk_factors: Mapped[Optional[list]] = mapped_column(JSONB, default=list)
    mitigation_priorities: Mapped[Optional[list]] = mapped_column(JSONB, default=list)

    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    # Relationships
    building: Mapped["Building"] = relationship("Building", back_populates="risk_scores")


class ESGReport(Base):
    """
    ESG Report aligned with GRI Standards, SASB, and GHG Protocol.
    Generated from EcoGuard building data and AI narrative engine.
    """
    __tablename__ = "esg_reports"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    building_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    organization_name: Mapped[str] = mapped_column(String(255), nullable=False)
    reporting_year: Mapped[int] = mapped_column(Integer, nullable=False)
    report_type: Mapped[str] = mapped_column(String(50))   # "GRI", "SASB", "TCFD", "full"

    # GRI Framework alignment
    gri_standards_version: Mapped[str] = mapped_column(String(20), default="GRI 2021")
    gri_302_energy: Mapped[Optional[dict]] = mapped_column(JSONB)      # Energy consumption/intensity
    gri_305_emissions: Mapped[Optional[dict]] = mapped_column(JSONB)   # Emissions
    gri_306_waste: Mapped[Optional[dict]] = mapped_column(JSONB)       # Waste
    gri_disclosure_index: Mapped[Optional[list]] = mapped_column(JSONB, default=list)

    # SASB mapping (Real Estate sector)
    sasb_energy_consumption: Mapped[Optional[dict]] = mapped_column(JSONB)
    sasb_ghg_emissions: Mapped[Optional[dict]] = mapped_column(JSONB)
    sasb_water_usage: Mapped[Optional[dict]] = mapped_column(JSONB)
    sasb_green_certified_pct: Mapped[Optional[float]] = mapped_column(Float)

    # Scope 1 & 2 summary (GHG Protocol)
    total_scope1_mtco2e: Mapped[Optional[float]] = mapped_column(Float)
    total_scope2_location_mtco2e: Mapped[Optional[float]] = mapped_column(Float)
    total_scope2_market_mtco2e: Mapped[Optional[float]] = mapped_column(Float)
    carbon_intensity_kgco2e_sqft: Mapped[Optional[float]] = mapped_column(Float)
    yoy_emissions_change_pct: Mapped[Optional[float]] = mapped_column(Float)

    # Energy summary
    total_energy_kwh: Mapped[Optional[float]] = mapped_column(Float)
    renewable_energy_pct: Mapped[Optional[float]] = mapped_column(Float)
    energy_intensity_kwh_sqft: Mapped[Optional[float]] = mapped_column(Float)
    energy_star_score: Mapped[Optional[int]] = mapped_column(Integer)

    # AI-generated narrative sections
    ceo_message: Mapped[Optional[str]] = mapped_column(Text)
    environmental_narrative: Mapped[Optional[str]] = mapped_column(Text)
    climate_risk_narrative: Mapped[Optional[str]] = mapped_column(Text)
    targets_commitments: Mapped[Optional[str]] = mapped_column(Text)

    # Report files
    pdf_path: Mapped[Optional[str]] = mapped_column(String(500))
    docx_path: Mapped[Optional[str]] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(50), default="draft")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class BMSConnection(Base):
    """
    Building Management System (BMS) connection configuration.
    Supports BACnet/IP, Modbus TCP, LonWorks (read-only).
    """
    __tablename__ = "bms_connections"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    building_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("buildings.id"), nullable=False)

    protocol: Mapped[str] = mapped_column(String(20), nullable=False)   # "bacnet", "modbus", "lonworks"
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    host: Mapped[str] = mapped_column(String(255), nullable=False)
    port: Mapped[int] = mapped_column(Integer, nullable=False)

    # BACnet-specific
    bacnet_device_instance: Mapped[Optional[int]] = mapped_column(Integer)
    bacnet_network_number: Mapped[Optional[int]] = mapped_column(Integer)

    # Modbus-specific
    modbus_unit_id: Mapped[Optional[int]] = mapped_column(Integer, default=1)

    # Connection health
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_successful_poll: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[Optional[str]] = mapped_column(Text)
    poll_interval_seconds: Mapped[int] = mapped_column(Integer, default=300)

    # Data points configured to read (JSON list)
    data_points: Mapped[list] = mapped_column(JSONB, default=list)
    # Each: {object_id, object_type, property_name, unit, display_name, egrid_mapping}

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    # Relationships
    building: Mapped["Building"] = relationship("Building", back_populates="bms_connections")
