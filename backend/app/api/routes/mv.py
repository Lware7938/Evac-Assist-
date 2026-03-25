"""Measurement & Verification (IPMVP) API routes."""
import uuid
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database import get_db
from app.models.ecm import MVRecord, ECMRecommendation

router = APIRouter()


class MVRecordCreate(BaseModel):
    ecm_id: uuid.UUID
    building_id: uuid.UUID
    ipmvp_option: str   # A, B, C, D
    reporting_period_start: datetime
    reporting_period_end: datetime
    baseline_period_start: Optional[datetime] = None
    baseline_period_end: Optional[datetime] = None
    baseline_energy_kwh: Optional[float] = None
    actual_energy_kwh: Optional[float] = None
    adjusted_baseline_kwh: Optional[float] = None
    savings_uncertainty_pct: Optional[float] = None
    confidence_level_pct: float = 90.0
    rebate_program: Optional[str] = None


@router.post("/")
async def create_mv_record(data: MVRecordCreate, db: AsyncSession = Depends(get_db)):
    """
    Create an M&V record for an implemented ECM.
    Calculates verified savings per IPMVP methodology.
    """
    # Get ECM
    ecm_result = await db.execute(select(ECMRecommendation).where(ECMRecommendation.id == data.ecm_id))
    ecm = ecm_result.scalar_one_or_none()
    if not ecm:
        raise HTTPException(status_code=404, detail="ECM not found")

    # Calculate verified savings
    verified_kwh = None
    verified_pct = None
    if data.adjusted_baseline_kwh and data.actual_energy_kwh:
        verified_kwh = data.adjusted_baseline_kwh - data.actual_energy_kwh
        verified_pct = verified_kwh / data.adjusted_baseline_kwh * 100 if data.adjusted_baseline_kwh else None
    elif data.baseline_energy_kwh and data.actual_energy_kwh:
        verified_kwh = data.baseline_energy_kwh - data.actual_energy_kwh
        verified_pct = verified_kwh / data.baseline_energy_kwh * 100 if data.baseline_energy_kwh else None

    # Estimate verified cost savings
    verified_cost = verified_kwh * 0.12 if verified_kwh else None  # Default $0.12/kWh

    # Check rebate qualification (savings must be positive for rebate)
    qualifies_rebate = bool(verified_kwh and verified_kwh > 0 and data.rebate_program)

    mv_record = MVRecord(
        ecm_id=data.ecm_id,
        building_id=data.building_id,
        ipmvp_option=data.ipmvp_option.upper(),
        reporting_period_start=data.reporting_period_start,
        reporting_period_end=data.reporting_period_end,
        baseline_period_start=data.baseline_period_start,
        baseline_period_end=data.baseline_period_end,
        baseline_energy_kwh=data.baseline_energy_kwh,
        adjusted_baseline_kwh=data.adjusted_baseline_kwh,
        actual_energy_kwh=data.actual_energy_kwh,
        verified_savings_kwh=verified_kwh,
        verified_savings_pct=verified_pct,
        verified_savings_cost_usd=verified_cost,
        savings_uncertainty_pct=data.savings_uncertainty_pct,
        confidence_level_pct=data.confidence_level_pct,
        qualifies_for_utility_rebate=qualifies_rebate,
        rebate_program=data.rebate_program,
    )
    db.add(mv_record)

    # Update ECM verified savings
    if verified_kwh:
        ecm.verified_savings_kwh = verified_kwh
        ecm.verification_complete = True

    await db.flush()

    return {
        "mv_record_id": str(mv_record.id),
        "ecm_id": str(data.ecm_id),
        "ipmvp_option": data.ipmvp_option.upper(),
        "verified_savings_kwh": verified_kwh,
        "verified_savings_pct": round(verified_pct, 1) if verified_pct else None,
        "verified_savings_cost_usd": verified_cost,
        "qualifies_for_rebate": qualifies_rebate,
        "rebate_program": data.rebate_program,
        "savings_vs_projected": (
            f"{verified_kwh / ecm.annual_energy_savings_kwh * 100:.0f}% of projected"
            if verified_kwh and ecm.annual_energy_savings_kwh else "N/A"
        ),
    }


@router.get("/ecm/{ecm_id}")
async def get_mv_records(ecm_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Get all M&V records for an ECM."""
    result = await db.execute(
        select(MVRecord).where(MVRecord.ecm_id == ecm_id)
        .order_by(MVRecord.reporting_period_start.desc())
    )
    records = result.scalars().all()
    return [
        {
            "id": str(r.id),
            "ipmvp_option": r.ipmvp_option,
            "period": f"{r.reporting_period_start.date()} – {r.reporting_period_end.date()}",
            "verified_savings_kwh": r.verified_savings_kwh,
            "verified_savings_pct": r.verified_savings_pct,
            "verified_savings_cost_usd": r.verified_savings_cost_usd,
            "confidence_level_pct": r.confidence_level_pct,
            "qualifies_for_rebate": r.qualifies_for_utility_rebate,
            "created_at": r.created_at,
        }
        for r in records
    ]


@router.get("/ipmvp-options")
async def get_ipmvp_options():
    """Return IPMVP option descriptions for M&V planning."""
    return {
        "standard": "IPMVP (International Performance Measurement and Verification Protocol) 2022",
        "options": {
            "A": {
                "name": "Retrofit Isolation: Key Parameter Measurement",
                "description": "Savings determined by partial field measurements of energy efficiency parameters.",
                "best_for": "Lighting retrofits, simple equipment replacements",
                "typical_uncertainty": "5–15%",
            },
            "B": {
                "name": "Retrofit Isolation: All Parameter Measurement",
                "description": "Savings determined by full field measurements of energy parameters.",
                "best_for": "HVAC retrofits, VFD installations",
                "typical_uncertainty": "3–10%",
            },
            "C": {
                "name": "Whole Facility",
                "description": "Savings determined by measuring utility consumption at whole facility level.",
                "best_for": "Multiple ECMs, comprehensive retrofits",
                "typical_uncertainty": "3–20%",
                "minimum_data": "12 months pre/post consumption",
            },
            "D": {
                "name": "Calibrated Simulation",
                "description": "Savings determined by simulation of the post-installation conditions.",
                "best_for": "New construction, investment-grade M&V",
                "typical_uncertainty": "3–15%",
            },
        },
        "ecoguard_support": ["B", "C", "D"],
    }
