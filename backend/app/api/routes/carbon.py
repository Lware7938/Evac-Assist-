"""Scope 1 & 2 Carbon Accounting API routes."""
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel

from app.database import get_db
from app.models.carbon import CarbonRecord
from app.services.carbon_accounting import CarbonAccountingService

router = APIRouter()


class CarbonCalculationRequest(BaseModel):
    building_id: uuid.UUID
    year: int
    natural_gas_therms: float = 0.0
    fuel_oil_gallons: float = 0.0
    diesel_gallons: float = 0.0
    electricity_kwh: float = 0.0
    purchased_steam_mlbs: float = 0.0
    purchased_chilled_water_tonhrs: float = 0.0
    rec_percentage: float = 0.0


@router.post("/calculate")
async def calculate_carbon_footprint(
    data: CarbonCalculationRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Calculate Scope 1 + 2 carbon footprint and persist CarbonRecord.
    Uses EPA eGRID subregional emission factors and GHG Protocol methodology.
    """
    svc = CarbonAccountingService(db)
    record = await svc.calculate_full_footprint(
        building_id=data.building_id,
        year=data.year,
        natural_gas_therms=data.natural_gas_therms,
        fuel_oil_gallons=data.fuel_oil_gallons,
        diesel_gallons=data.diesel_gallons,
        electricity_kwh=data.electricity_kwh,
        purchased_steam_mlbs=data.purchased_steam_mlbs,
        purchased_chilled_water_tonhrs=data.purchased_chilled_water_tonhrs,
        rec_percentage=data.rec_percentage,
    )
    report_data = svc.generate_carbon_report_data(record)
    return {
        "carbon_record_id": str(record.id),
        "building_id": str(data.building_id),
        "year": data.year,
        "total_scope1_mtco2e": record.total_scope1_co2e_mtco2,
        "total_scope2_location_mtco2e": record.total_scope2_location_co2e_mtco2,
        "total_scope2_market_mtco2e": record.total_scope2_market_co2e_mtco2,
        "total_co2e_location": record.total_co2e_mtco2_location,
        "total_co2e_market": record.total_co2e_mtco2_market,
        "carbon_intensity_kgco2e_sqft": record.carbon_intensity_kgco2e_sqft,
        "egrid_subregion": record.egrid_subregion,
        "egrid_ef_lb_per_mwh": record.egrid_ef_lb_per_mwh,
        "methodology": record.methodology,
        "gri_report_data": report_data,
    }


@router.get("/building/{building_id}")
async def get_carbon_records(
    building_id: uuid.UUID,
    year: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
):
    """List carbon records for a building."""
    query = select(CarbonRecord).where(CarbonRecord.building_id == building_id)
    if year:
        query = query.where(CarbonRecord.period_year == year)
    result = await db.execute(query.order_by(CarbonRecord.period_year.desc()))
    records = result.scalars().all()
    return [
        {
            "id": str(r.id),
            "year": r.period_year,
            "scope1_mtco2e": r.total_scope1_co2e_mtco2,
            "scope2_location_mtco2e": r.total_scope2_location_co2e_mtco2,
            "total_co2e_location": r.total_co2e_mtco2_location,
            "carbon_intensity_kgco2e_sqft": r.carbon_intensity_kgco2e_sqft,
            "egrid_subregion": r.egrid_subregion,
        }
        for r in records
    ]


@router.get("/egrid-factors")
async def list_egrid_factors(db: AsyncSession = Depends(get_db)):
    """List available EPA eGRID subregion emission factors."""
    from app.services.carbon_accounting import EGRID_2022_DEFAULTS
    return {
        "source": "EPA eGRID 2022",
        "unit": "lb CO2e/MWh",
        "subregions": EGRID_2022_DEFAULTS,
    }


@router.get("/scope1-factors")
async def get_scope1_emission_factors():
    """Return Scope 1 combustion emission factors (GHG Protocol)."""
    from app.services.carbon_accounting import COMBUSTION_FACTORS
    return {
        "source": "EPA GHG Emission Factors Hub 2023",
        "methodology": "GHG Protocol Corporate Standard",
        "factors": COMBUSTION_FACTORS,
    }
