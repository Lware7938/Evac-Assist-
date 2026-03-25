"""BEPS Audit API routes — ASHRAE Level 1/2/3."""
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database import get_db
from app.models.audit import AuditReport, AuditLevel, AuditStatus
from app.services.beps_audit import BEPSAuditService

router = APIRouter()


class AuditCreate(BaseModel):
    building_id: uuid.UUID
    audit_level: AuditLevel
    auditor_name: Optional[str] = None
    auditor_certification: Optional[str] = None


class AuditUpdate(BaseModel):
    status: Optional[AuditStatus] = None
    annual_electricity_kwh: Optional[float] = None
    annual_natural_gas_therms: Optional[float] = None
    annual_fuel_oil_gallons: Optional[float] = None
    total_annual_energy_cost: Optional[float] = None
    site_visit_notes: Optional[str] = None
    hvac_description: Optional[str] = None
    lighting_description: Optional[str] = None
    level_1_data: Optional[dict] = None
    level_2_data: Optional[dict] = None


class ChecklistUpdate(BaseModel):
    checklist_item_id: str
    completed: bool
    notes: Optional[str] = None


@router.get("/templates/{audit_level}")
async def get_audit_template(audit_level: AuditLevel):
    """Return ASHRAE audit template for a given level."""
    svc = BEPSAuditService(None)
    return svc.get_template(audit_level)


@router.post("/")
async def create_audit(data: AuditCreate, db: AsyncSession = Depends(get_db)):
    """Initialize a new ASHRAE Level 1/2/3 audit."""
    svc = BEPSAuditService(db)
    audit = await svc.create_audit(
        data.building_id, data.audit_level,
        data.auditor_name, data.auditor_certification
    )
    return {"id": str(audit.id), "report_number": audit.report_number}


@router.get("/building/{building_id}")
async def list_audits(building_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """List all audits for a building."""
    result = await db.execute(
        select(AuditReport).where(AuditReport.building_id == building_id)
        .order_by(AuditReport.created_at.desc())
    )
    audits = result.scalars().all()
    return [
        {
            "id": str(a.id),
            "report_number": a.report_number,
            "audit_level": a.audit_level.value,
            "status": a.status.value,
            "audit_date": a.audit_date,
            "baseline_eui": a.baseline_eui,
            "beps_compliant": a.beps_compliant,
        }
        for a in audits
    ]


@router.get("/{audit_id}")
async def get_audit(audit_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Get full audit details."""
    result = await db.execute(select(AuditReport).where(AuditReport.id == audit_id))
    audit = result.scalar_one_or_none()
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")
    svc = BEPSAuditService(db)
    return await svc.generate_audit_summary(audit_id)


@router.patch("/{audit_id}")
async def update_audit(audit_id: uuid.UUID, data: AuditUpdate, db: AsyncSession = Depends(get_db)):
    """Update audit data fields."""
    result = await db.execute(select(AuditReport).where(AuditReport.id == audit_id))
    audit = result.scalar_one_or_none()
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(audit, field, value)
    await db.flush()
    return {"status": "updated"}


@router.post("/{audit_id}/checklist")
async def update_checklist_item(
    audit_id: uuid.UUID,
    data: ChecklistUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Mark a checklist item as completed/incomplete."""
    result = await db.execute(select(AuditReport).where(AuditReport.id == audit_id))
    audit = result.scalar_one_or_none()
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")

    checklist = (audit.level_1_data or {}).get("checklist", {})
    checklist[data.checklist_item_id] = data.completed
    completed_count = sum(1 for v in checklist.values() if v)
    total_count = len(checklist)

    audit.level_1_data = {
        **(audit.level_1_data or {}),
        "checklist": checklist,
        "completed_items": completed_count,
        "total_items": total_count,
    }
    await db.flush()
    return {
        "item_id": data.checklist_item_id,
        "completed": data.completed,
        "progress": f"{completed_count}/{total_count}",
        "completion_pct": completed_count / total_count * 100 if total_count else 0,
    }


@router.post("/{audit_id}/green-button-csv")
async def upload_green_button_csv(
    audit_id: uuid.UUID,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Parse and ingest a Green Button CSV file for an audit."""
    result = await db.execute(select(AuditReport).where(AuditReport.id == audit_id))
    audit = result.scalar_one_or_none()
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")

    content = (await file.read()).decode("utf-8-sig", errors="replace")
    svc = BEPSAuditService(db)
    records = await svc.parse_green_button_csv(audit.building_id, content, file.filename)
    for r in records:
        db.add(r)
    await db.flush()
    return {"records_ingested": len(records), "file": file.filename}


@router.post("/{audit_id}/beps-assessment")
async def run_beps_assessment(
    audit_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Run BEPS compliance assessment for an audit."""
    result = await db.execute(select(AuditReport).where(AuditReport.id == audit_id))
    audit = result.scalar_one_or_none()
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")

    from app.models.building import Building
    b_result = await db.execute(select(Building).where(Building.id == audit.building_id))
    building = b_result.scalar_one()

    svc = BEPSAuditService(db)

    if not all([audit.annual_electricity_kwh, audit.annual_natural_gas_therms]):
        raise HTTPException(status_code=400, detail="Energy data required before BEPS assessment")

    eui = svc.calculate_eui(
        audit.annual_electricity_kwh,
        audit.annual_natural_gas_therms,
        building.gross_floor_area_sqft,
        audit.annual_fuel_oil_gallons or 0,
    )

    if not building.beps_target_eui:
        raise HTTPException(status_code=400, detail="Building BEPS target EUI not set")

    assessment = svc.assess_beps_compliance(
        eui, building.beps_target_eui, building.gross_floor_area_sqft
    )

    audit.baseline_eui = eui
    audit.beps_compliant = assessment["is_compliant"]
    audit.beps_gap_kbtu_sqft = assessment["gap_kbtu_sqft"]
    audit.estimated_compliance_cost = assessment["estimated_remediation_cost_usd"]
    await db.flush()

    return assessment
