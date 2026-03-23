"""
Carbon Accounting Models
Scope 1 & 2 emissions per GHG Protocol with EPA eGRID factors.
"""
import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Float, Integer, DateTime, Boolean, Text, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
import enum

from app.database import Base


class EmissionScope(str, enum.Enum):
    SCOPE_1 = "scope_1"    # Direct emissions (on-site combustion)
    SCOPE_2_LOCATION = "scope_2_location"    # Indirect – location-based
    SCOPE_2_MARKET = "scope_2_market"        # Indirect – market-based


class CombustionSource(str, enum.Enum):
    NATURAL_GAS_BOILER = "natural_gas_boiler"
    NATURAL_GAS_GENERATOR = "natural_gas_generator"
    DIESEL_GENERATOR = "diesel_generator"
    FUEL_OIL_BOILER = "fuel_oil_boiler"
    PROPANE = "propane"
    FLEET_VEHICLES = "fleet_vehicles"


class CarbonRecord(Base):
    """
    Scope 1 & 2 carbon emissions record.
    Uses EPA eGRID subregional emission factors and GHG Protocol methodology.
    """
    __tablename__ = "carbon_records"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    building_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("buildings.id"), nullable=False)

    # Reporting period
    period_year: Mapped[int] = mapped_column(Integer, nullable=False)
    period_month: Mapped[Optional[int]] = mapped_column(Integer)  # null = annual record

    # ── SCOPE 1: Direct Emissions ──────────────────────────────────────────
    # Natural gas
    natural_gas_therms: Mapped[Optional[float]] = mapped_column(Float, default=0.0)
    natural_gas_co2e_mtco2: Mapped[Optional[float]] = mapped_column(Float, default=0.0)
    natural_gas_ef_used: Mapped[Optional[float]] = mapped_column(Float)   # kg CO2e/therm

    # Fuel oil
    fuel_oil_gallons: Mapped[Optional[float]] = mapped_column(Float, default=0.0)
    fuel_oil_co2e_mtco2: Mapped[Optional[float]] = mapped_column(Float, default=0.0)
    fuel_oil_ef_used: Mapped[Optional[float]] = mapped_column(Float)

    # Emergency generators (diesel)
    diesel_gallons: Mapped[Optional[float]] = mapped_column(Float, default=0.0)
    diesel_co2e_mtco2: Mapped[Optional[float]] = mapped_column(Float, default=0.0)

    # Other Scope 1 sources (refrigerants, fleet)
    other_scope1_co2e_mtco2: Mapped[Optional[float]] = mapped_column(Float, default=0.0)
    other_scope1_description: Mapped[Optional[str]] = mapped_column(Text)

    total_scope1_co2e_mtco2: Mapped[Optional[float]] = mapped_column(Float, default=0.0)

    # ── SCOPE 2: Purchased Electricity ────────────────────────────────────
    electricity_kwh: Mapped[Optional[float]] = mapped_column(Float, default=0.0)

    # Location-based (eGRID subregion average)
    egrid_subregion: Mapped[Optional[str]] = mapped_column(String(10))
    egrid_ef_lb_per_mwh: Mapped[Optional[float]] = mapped_column(Float)    # eGRID CO2e factor
    egrid_year: Mapped[Optional[int]] = mapped_column(Integer)             # Which eGRID year used
    scope2_location_co2e_mtco2: Mapped[Optional[float]] = mapped_column(Float, default=0.0)

    # Market-based (RECs, supplier-specific)
    has_renewable_energy_credits: Mapped[bool] = mapped_column(Boolean, default=False)
    rec_percentage: Mapped[Optional[float]] = mapped_column(Float, default=0.0)
    scope2_market_co2e_mtco2: Mapped[Optional[float]] = mapped_column(Float, default=0.0)

    # Purchased steam/chilled water
    purchased_steam_mlbs: Mapped[Optional[float]] = mapped_column(Float, default=0.0)
    purchased_steam_co2e_mtco2: Mapped[Optional[float]] = mapped_column(Float, default=0.0)
    purchased_chilled_water_tonhrs: Mapped[Optional[float]] = mapped_column(Float, default=0.0)
    purchased_chilled_water_co2e_mtco2: Mapped[Optional[float]] = mapped_column(Float, default=0.0)

    total_scope2_location_co2e_mtco2: Mapped[Optional[float]] = mapped_column(Float, default=0.0)
    total_scope2_market_co2e_mtco2: Mapped[Optional[float]] = mapped_column(Float, default=0.0)

    # ── TOTALS ─────────────────────────────────────────────────────────────
    total_co2e_mtco2_location: Mapped[Optional[float]] = mapped_column(Float)
    total_co2e_mtco2_market: Mapped[Optional[float]] = mapped_column(Float)
    carbon_intensity_kgco2e_sqft: Mapped[Optional[float]] = mapped_column(Float)

    # Methodology documentation
    methodology: Mapped[str] = mapped_column(String(100), default="GHG Protocol Corporate Standard")
    calculation_notes: Mapped[Optional[str]] = mapped_column(Text)
    data_quality_tier: Mapped[str] = mapped_column(String(20), default="Tier 2")  # GHG Protocol Tier

    # Provenance
    energy_record_ids: Mapped[Optional[list]] = mapped_column(JSONB, default=list)  # Source energy records
    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    calculated_by: Mapped[str] = mapped_column(String(100), default="EcoGuard Engine v1.0")

    # Relationships
    building: Mapped["Building"] = relationship("Building", back_populates="carbon_records")


class EGridSubregion(Base):
    """
    EPA eGRID subregion emission factors lookup table.
    Updated annually from EPA eGRID dataset.
    """
    __tablename__ = "egrid_subregions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    subregion_code: Mapped[str] = mapped_column(String(10), nullable=False)   # e.g., "RFCE"
    subregion_name: Mapped[str] = mapped_column(String(255), nullable=False)
    egrid_year: Mapped[int] = mapped_column(Integer, nullable=False)

    # Emission factors (lb/MWh unless noted)
    co2_lb_per_mwh: Mapped[float] = mapped_column(Float, nullable=False)
    ch4_lb_per_mwh: Mapped[float] = mapped_column(Float, nullable=False)
    n2o_lb_per_mwh: Mapped[float] = mapped_column(Float, nullable=False)
    co2e_lb_per_mwh: Mapped[float] = mapped_column(Float, nullable=False)   # 100-year GWP

    # Non-baseload (for market-based)
    co2e_nonbaseload_lb_per_mwh: Mapped[Optional[float]] = mapped_column(Float)

    # State memberships (JSON list of state abbreviations)
    states: Mapped[Optional[list]] = mapped_column(JSONB, default=list)

    # Renewable share
    renewable_pct: Mapped[Optional[float]] = mapped_column(Float)
    fossil_pct: Mapped[Optional[float]] = mapped_column(Float)

    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
