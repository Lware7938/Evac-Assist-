"""Professional Report Generator API routes."""
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database import get_db
from app.models.audit import AuditReport
from app.models.ecm import ECMRecommendation
from app.models.building import Building
from app.services.report_generator import ReportGenerator
from app.services.beps_audit import BEPSAuditService

router = APIRouter()


class GenerateAuditReportRequest(BaseModel):
    audit_id: uuid.UUID
    format: str = "pdf"   # "pdf" or "docx"
    company_name: Optional[str] = "EcoGuard Analytics"
    include_ecms: bool = True


class GenerateESGReportRequest(BaseModel):
    building_id: uuid.UUID
    year: int
    organization_name: str
    format: str = "pdf"


@router.post("/audit")
async def generate_audit_report(
    data: GenerateAuditReportRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Auto-generate a branded PDF or DOCX audit report.
    Includes executive summary, energy scorecard, ECM table, and AI narrative.
    """
    svc = BEPSAuditService(db)
    audit_summary = await svc.generate_audit_summary(data.audit_id)

    # Get building info
    result = await db.execute(select(AuditReport).where(AuditReport.id == data.audit_id))
    audit = result.scalar_one_or_none()
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")

    b_result = await db.execute(select(Building).where(Building.id == audit.building_id))
    building = b_result.scalar_one()

    # Get ECMs
    ecm_data = []
    if data.include_ecms:
        ecm_result = await db.execute(
            select(ECMRecommendation).where(
                ECMRecommendation.audit_id == data.audit_id
            ).order_by(ECMRecommendation.priority_rank)
        )
        ecm_recs = ecm_result.scalars().all()
        ecm_data = [
            {
                "title": r.title,
                "category": r.category.value,
                "simple_payback_years": r.simple_payback_years,
                "annual_cost_savings_usd": r.annual_cost_savings_usd,
                "net_present_value_usd": r.net_present_value_usd,
                "complexity": r.complexity.value,
            }
            for r in ecm_recs
        ]

    building_data = {
        "name": building.name,
        "address": building.address,
        "city": building.city,
        "state": building.state,
        "type": building.building_type.value,
        "gfa_sqft": building.gross_floor_area_sqft,
    }

    generator = ReportGenerator()
    if data.format == "pdf":
        path = generator.generate_audit_pdf(
            audit_data={**audit_summary, "audit_date": audit.audit_date.strftime("%B %d, %Y") if audit.audit_date else ""},
            building_data=building_data,
            ecm_recommendations=ecm_data,
            company_name=data.company_name,
        )
        audit.pdf_report_path = path
        await db.flush()
        return FileResponse(path, media_type="application/pdf",
                            filename=f"audit_{audit.report_number}.pdf")
    else:
        path = generator.generate_audit_docx(
            audit_data=audit_summary,
            building_data=building_data,
            ecm_recommendations=ecm_data,
            company_name=data.company_name,
        )
        audit.docx_report_path = path
        await db.flush()
        return FileResponse(
            path,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            filename=f"audit_{audit.report_number}.docx"
        )


@router.post("/esg")
async def generate_esg_report(
    data: GenerateESGReportRequest,
    db: AsyncSession = Depends(get_db),
):
    """Generate a branded ESG report PDF (GRI/SASB aligned)."""
    from app.services.esg_reporting import ESGReportingService
    from app.models.risk import ESGReport

    esg_svc = ESGReportingService(db)
    esg_report = await esg_svc.generate_esg_report(
        building_id=data.building_id,
        organization_name=data.organization_name,
        year=data.year,
        include_ai_narrative=True,
    )

    b_result = await db.execute(select(Building).where(Building.id == data.building_id))
    building = b_result.scalar_one()

    generator = ReportGenerator()
    esg_data = {
        "reporting_year": data.year,
        "total_scope1_mtco2e": esg_report.total_scope1_mtco2e or 0,
        "total_scope2_location_mtco2e": esg_report.total_scope2_location_mtco2e or 0,
        "total_energy_kwh": esg_report.total_energy_kwh or 0,
        "energy_star_score": esg_report.energy_star_score,
        "environmental_narrative": esg_report.environmental_narrative,
        "gri_disclosure_index": esg_report.gri_disclosure_index or [],
    }
    building_data = {"name": building.name, "type": building.building_type.value}

    path = generator.generate_esg_report_pdf(esg_data, building_data, data.organization_name)
    esg_report.pdf_path = path
    await db.flush()

    return FileResponse(path, media_type="application/pdf",
                        filename=f"esg_report_{data.year}_{building.name.replace(' ', '_')}.pdf")
