"""
BEPS Audit Models
ASHRAE Level 1/2/3 audit data structures for EcoGuard.
"""
import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Float, Integer, DateTime, Boolean, Text, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
import enum

from app.database import Base


class AuditLevel(str, enum.Enum):
    LEVEL_1 = "level_1"   # Walk-through analysis
    LEVEL_2 = "level_2"   # Energy survey and analysis
    LEVEL_3 = "level_3"   # Detailed analysis of capital-intensive modifications


class AuditStatus(str, enum.Enum):
    DRAFT = "draft"
    IN_PROGRESS = "in_progress"
    COMPLETE = "complete"
    REPORT_GENERATED = "report_generated"
    SUBMITTED = "submitted"


class AuditReport(Base):
    """ASHRAE Level 1/2/3 Energy Audit Report."""
    __tablename__ = "audit_reports"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    building_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("buildings.id"), nullable=False)
    audit_level: Mapped[AuditLevel] = mapped_column(SAEnum(AuditLevel), nullable=False)
    status: Mapped[AuditStatus] = mapped_column(SAEnum(AuditStatus), default=AuditStatus.DRAFT)

    # Audit identification
    report_number: Mapped[Optional[str]] = mapped_column(String(100))
    auditor_name: Mapped[Optional[str]] = mapped_column(String(255))
    auditor_certification: Mapped[Optional[str]] = mapped_column(String(100))  # e.g. "CEA", "CEM"
    audit_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    report_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Level 1: Walk-through findings
    site_visit_notes: Mapped[Optional[str]] = mapped_column(Text)
    building_condition: Mapped[Optional[str]] = mapped_column(String(50))  # poor/fair/good/excellent
    hvac_description: Mapped[Optional[str]] = mapped_column(Text)
    lighting_description: Mapped[Optional[str]] = mapped_column(Text)
    envelope_description: Mapped[Optional[str]] = mapped_column(Text)

    # Energy baseline
    baseline_eui: Mapped[Optional[float]] = mapped_column(Float)  # kBtu/sqft/year
    benchmark_eui: Mapped[Optional[float]] = mapped_column(Float)  # CBECS median for building type
    energy_star_score_at_audit: Mapped[Optional[int]] = mapped_column(Integer)

    # Level 2: Detailed energy analysis
    annual_electricity_kwh: Mapped[Optional[float]] = mapped_column(Float)
    annual_natural_gas_therms: Mapped[Optional[float]] = mapped_column(Float)
    annual_fuel_oil_gallons: Mapped[Optional[float]] = mapped_column(Float)
    annual_steam_mlbs: Mapped[Optional[float]] = mapped_column(Float)
    annual_chilled_water_tonhrs: Mapped[Optional[float]] = mapped_column(Float)
    total_annual_energy_cost: Mapped[Optional[float]] = mapped_column(Float)

    # BEPS compliance assessment
    beps_compliant: Mapped[Optional[bool]] = mapped_column(Boolean)
    beps_gap_kbtu_sqft: Mapped[Optional[float]] = mapped_column(Float)  # How far above target EUI
    estimated_compliance_cost: Mapped[Optional[float]] = mapped_column(Float)

    # Level 3: Investment-grade analysis
    simulation_software: Mapped[Optional[str]] = mapped_column(String(100))  # eQUEST, EnergyPlus, etc.
    calibrated_model_path: Mapped[Optional[str]] = mapped_column(String(500))

    # AI-generated narrative
    executive_summary: Mapped[Optional[str]] = mapped_column(Text)
    findings_narrative: Mapped[Optional[str]] = mapped_column(Text)
    recommendations_narrative: Mapped[Optional[str]] = mapped_column(Text)

    # Structured audit data (flexible JSON for ASHRAE template fields)
    level_1_data: Mapped[Optional[dict]] = mapped_column(JSONB, default=dict)
    level_2_data: Mapped[Optional[dict]] = mapped_column(JSONB, default=dict)
    level_3_data: Mapped[Optional[dict]] = mapped_column(JSONB, default=dict)

    # Generated report file paths
    pdf_report_path: Mapped[Optional[str]] = mapped_column(String(500))
    docx_report_path: Mapped[Optional[str]] = mapped_column(String(500))

    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    building: Mapped["Building"] = relationship("Building", back_populates="audits")
    ecm_recommendations: Mapped[list["ECMRecommendation"]] = relationship("ECMRecommendation", back_populates="audit", cascade="all, delete-orphan")


class ASHRAETemplate(Base):
    """
    Stores ASHRAE Level 1/2/3 audit template definitions.
    Templates define required fields, checklists, and scoring criteria.
    """
    __tablename__ = "ashrae_templates"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    audit_level: Mapped[AuditLevel] = mapped_column(SAEnum(AuditLevel), nullable=False)
    building_type: Mapped[Optional[str]] = mapped_column(String(50))  # null = applies to all
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    version: Mapped[str] = mapped_column(String(20), default="2019.1")  # ASHRAE standard version

    # Template definition (JSON Schema for form fields, checklists, required data)
    template_schema: Mapped[dict] = mapped_column(JSONB, nullable=False)

    # Required measurements and data points for this level
    required_measurements: Mapped[list] = mapped_column(JSONB, default=list)
    checklist_items: Mapped[list] = mapped_column(JSONB, default=list)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
