"""ESG Reporting API routes."""
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database import get_db
from app.models.risk import ESGReport
from app.services.esg_reporting import ESGReportingService

router = APIRouter()


class ESGReportRequest(BaseModel):
    building_id: uuid.UUID
    organization_name: str
    year: int
    report_type: str = "full"
    include_ai_narrative: bool = True


@router.post("/generate")
async def generate_esg_report(data: ESGReportRequest, db: AsyncSession = Depends(get_db)):
    """Generate a GRI/SASB-aligned ESG report for a building."""
    svc = ESGReportingService(db)
    report = await svc.generate_esg_report(
        building_id=data.building_id,
        organization_name=data.organization_name,
        year=data.year,
        report_type=data.report_type,
        include_ai_narrative=data.include_ai_narrative,
    )
    return {
        "report_id": str(report.id),
        "organization": data.organization_name,
        "year": data.year,
        "status": report.status,
        "scope1_mtco2e": report.total_scope1_mtco2e,
        "scope2_location_mtco2e": report.total_scope2_location_mtco2e,
        "total_energy_kwh": report.total_energy_kwh,
        "energy_star_score": report.energy_star_score,
        "gri_disclosure_index": report.gri_disclosure_index,
    }


@router.get("/{report_id}")
async def get_esg_report(report_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Get full ESG report data."""
    result = await db.execute(select(ESGReport).where(ESGReport.id == report_id))
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="ESG report not found")
    return {
        "id": str(report.id),
        "organization": report.organization_name,
        "year": report.reporting_year,
        "report_type": report.report_type,
        "gri_302_energy": report.gri_302_energy,
        "gri_305_emissions": report.gri_305_emissions,
        "sasb_energy": report.sasb_energy_consumption,
        "sasb_ghg": report.sasb_ghg_emissions,
        "scope1_mtco2e": report.total_scope1_mtco2e,
        "scope2_location_mtco2e": report.total_scope2_location_mtco2e,
        "scope2_market_mtco2e": report.total_scope2_market_mtco2e,
        "carbon_intensity_kgco2e_sqft": report.carbon_intensity_kgco2e_sqft,
        "total_energy_kwh": report.total_energy_kwh,
        "renewable_pct": report.renewable_energy_pct,
        "energy_star_score": report.energy_star_score,
        "environmental_narrative": report.environmental_narrative,
        "gri_disclosure_index": report.gri_disclosure_index,
        "status": report.status,
    }


@router.get("/frameworks/gri")
async def get_gri_framework_info():
    """Return GRI Standards framework information and required disclosures."""
    from app.services.esg_reporting import GRI_302_FIELDS, GRI_305_FIELDS
    return {
        "framework": "GRI Standards 2021",
        "url": "https://www.globalreporting.org/standards/",
        "energy_disclosures": GRI_302_FIELDS,
        "emissions_disclosures": GRI_305_FIELDS,
        "units": {
            "energy": "GJ (gigajoules)",
            "emissions": "metric tons CO2 equivalent (mtCO2e)",
            "intensity": "per square meter gross floor area",
        },
    }


@router.get("/frameworks/sasb")
async def get_sasb_framework_info():
    """Return SASB Real Estate sector metrics."""
    from app.services.esg_reporting import SASB_REAL_ESTATE_METRICS
    return {
        "framework": "SASB Real Estate Sector Standard (2018)",
        "url": "https://sasb.org/standards/",
        "metrics": SASB_REAL_ESTATE_METRICS,
    }
