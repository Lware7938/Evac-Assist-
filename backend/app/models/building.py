"""
Building and Facility Models
Core entities for EcoGuard's building energy management platform.
"""
import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Float, Integer, DateTime, Boolean, Text, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
import enum

from app.database import Base


class BuildingType(str, enum.Enum):
    OFFICE = "office"
    RETAIL = "retail"
    MULTIFAMILY = "multifamily"
    HOTEL = "hotel"
    WAREHOUSE = "warehouse"
    DATA_CENTER = "data_center"
    HOSPITAL = "hospital"
    SCHOOL = "school"
    MIXED_USE = "mixed_use"
    OTHER = "other"


class Building(Base):
    """Primary building entity with all physical and operational metadata."""
    __tablename__ = "buildings"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("tenants.id"), index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    address: Mapped[str] = mapped_column(String(500), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str] = mapped_column(String(2), nullable=False)
    zip_code: Mapped[str] = mapped_column(String(10), nullable=False)
    country: Mapped[str] = mapped_column(String(3), default="USA")

    # Physical attributes
    building_type: Mapped[BuildingType] = mapped_column(SAEnum(BuildingType), nullable=False)
    gross_floor_area_sqft: Mapped[float] = mapped_column(Float, nullable=False)
    year_built: Mapped[Optional[int]] = mapped_column(Integer)
    floors_above_grade: Mapped[Optional[int]] = mapped_column(Integer)
    floors_below_grade: Mapped[Optional[int]] = mapped_column(Integer, default=0)

    # Location for EPA eGRID subregion lookup
    latitude: Mapped[Optional[float]] = mapped_column(Float)
    longitude: Mapped[Optional[float]] = mapped_column(Float)
    egrid_subregion: Mapped[Optional[str]] = mapped_column(String(10))  # e.g. "RFCE"

    # ENERGY STAR Portfolio Manager
    energy_star_property_id: Mapped[Optional[str]] = mapped_column(String(50))
    energy_star_score: Mapped[Optional[int]] = mapped_column(Integer)
    energy_star_score_updated: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # BEPS / Compliance
    jurisdiction_beps_program: Mapped[Optional[str]] = mapped_column(String(100))
    beps_compliance_deadline: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    beps_target_eui: Mapped[Optional[float]] = mapped_column(Float)  # kBtu/sqft/year

    # Occupancy
    typical_weekly_hours: Mapped[Optional[float]] = mapped_column(Float)
    number_of_workers: Mapped[Optional[int]] = mapped_column(Integer)
    occupancy_rate: Mapped[Optional[float]] = mapped_column(Float)

    # Metadata
    owner_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    organization: Mapped[Optional[str]] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Extended attributes (flexible JSON for custom fields)
    attributes: Mapped[Optional[dict]] = mapped_column(JSONB, default=dict)

    # Relationships
    audits: Mapped[list["AuditReport"]] = relationship("AuditReport", back_populates="building", cascade="all, delete-orphan")
    energy_records: Mapped[list["EnergyRecord"]] = relationship("EnergyRecord", back_populates="building", cascade="all, delete-orphan")
    risk_scores: Mapped[list["RiskScore"]] = relationship("RiskScore", back_populates="building", cascade="all, delete-orphan")
    carbon_records: Mapped[list["CarbonRecord"]] = relationship("CarbonRecord", back_populates="building", cascade="all, delete-orphan")
    ecm_recommendations: Mapped[list["ECMRecommendation"]] = relationship("ECMRecommendation", back_populates="building", cascade="all, delete-orphan")
    bms_connections: Mapped[list["BMSConnection"]] = relationship("BMSConnection", back_populates="building", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Building {self.name} ({self.id})>"
