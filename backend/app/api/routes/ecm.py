"""ECM Recommendation Engine API routes."""
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database import get_db
from app.models.ecm import ECMRecommendation, ECMStatus
from app.services.ecm_engine import ECMRecommendationEngine

router = APIRouter()


class GenerateECMRequest(BaseModel):
    building_id: uuid.UUID
    audit_id: Optional[uuid.UUID] = None
    annual_electricity_kwh: float
    annual_natural_gas_therms: float
    annual_energy_cost_usd: float
    hvac_equipment_age_years: Optional[int] = None
    electricity_rate_per_kwh: float = 0.12
    gas_rate_per_therm: float = 1.50


class ECMStatusUpdate(BaseModel):
    status: ECMStatus


@router.post("/generate")
async def generate_ecm_recommendations(
    data: GenerateECMRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Generate ECM recommendations for a building post-audit.
    Returns prioritized list with ROI, payback, and rebate analysis.
    """
    engine = ECMRecommendationEngine(db)
    recs = await engine.generate_recommendations(
        building_id=data.building_id,
        audit_id=data.audit_id,
        annual_electricity_kwh=data.annual_electricity_kwh,
        annual_natural_gas_therms=data.annual_natural_gas_therms,
        annual_energy_cost_usd=data.annual_energy_cost_usd,
        hvac_equipment_age_years=data.hvac_equipment_age_years,
        electricity_rate_per_kwh=data.electricity_rate_per_kwh,
        gas_rate_per_therm=data.gas_rate_per_therm,
    )
    return {
        "building_id": str(data.building_id),
        "recommendations_count": len(recs),
        "total_annual_savings_usd": sum(r.annual_cost_savings_usd for r in recs),
        "total_npv_usd": sum(r.net_present_value_usd or 0 for r in recs),
        "total_co2e_savings_mtco2": sum(r.annual_co2e_savings_mtco2 or 0 for r in recs),
        "total_rebate_potential_usd": sum(r.total_rebate_potential_usd or 0 for r in recs),
        "recommendations": [
            {
                "id": str(r.id),
                "priority": r.priority_rank,
                "category": r.category.value,
                "title": r.title,
                "description": r.description[:200],
                "install_cost_usd": r.estimated_install_cost_usd,
                "annual_savings_usd": r.annual_cost_savings_usd,
                "simple_payback_years": round(r.simple_payback_years, 1),
                "npv_usd": r.net_present_value_usd,
                "irr_pct": r.internal_rate_of_return_pct,
                "complexity": r.complexity.value,
                "rebate_potential_usd": r.total_rebate_potential_usd,
                "ira_eligible": r.ira_credit_eligible,
                "beps_contribution_pct": r.beps_compliance_contribution_pct,
                "co2e_savings_mtco2": r.annual_co2e_savings_mtco2,
            }
            for r in recs
        ],
    }


@router.get("/building/{building_id}")
async def get_building_ecms(building_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Get all ECM recommendations for a building."""
    result = await db.execute(
        select(ECMRecommendation).where(ECMRecommendation.building_id == building_id)
        .order_by(ECMRecommendation.priority_rank)
    )
    recs = result.scalars().all()
    return [
        {
            "id": str(r.id),
            "priority": r.priority_rank,
            "category": r.category.value,
            "title": r.title,
            "status": r.status.value,
            "install_cost_usd": r.estimated_install_cost_usd,
            "annual_savings_usd": r.annual_cost_savings_usd,
            "simple_payback_years": r.simple_payback_years,
            "npv_usd": r.net_present_value_usd,
            "rebates": r.available_rebates,
            "complexity": r.complexity.value,
        }
        for r in recs
    ]


@router.get("/{ecm_id}")
async def get_ecm_detail(ecm_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Get full ECM recommendation detail including rebates and M&V plan."""
    result = await db.execute(select(ECMRecommendation).where(ECMRecommendation.id == ecm_id))
    rec = result.scalar_one_or_none()
    if not rec:
        raise HTTPException(status_code=404, detail="ECM not found")
    return {
        "id": str(rec.id),
        "category": rec.category.value,
        "title": rec.title,
        "description": rec.description,
        "technical_specification": rec.technical_specification,
        "priority_rank": rec.priority_rank,
        "complexity": rec.complexity.value,
        "status": rec.status.value,
        "financials": {
            "install_cost_usd": rec.estimated_install_cost_usd,
            "cost_range": [rec.cost_range_low_usd, rec.cost_range_high_usd],
            "annual_savings_usd": rec.annual_cost_savings_usd,
            "annual_elec_savings_kwh": rec.annual_energy_savings_kwh,
            "annual_gas_savings_therms": rec.annual_gas_savings_therms,
            "simple_payback_years": rec.simple_payback_years,
            "npv_usd": rec.net_present_value_usd,
            "irr_pct": rec.internal_rate_of_return_pct,
            "discount_rate_pct": rec.discount_rate_used_pct,
            "analysis_period_years": rec.analysis_period_years,
        },
        "rebates": {
            "available": rec.available_rebates,
            "total_potential_usd": rec.total_rebate_potential_usd,
            "net_cost_after_rebates": rec.net_cost_after_rebates_usd,
            "ira_eligible": rec.ira_credit_eligible,
            "ira_credit_amount": rec.ira_credit_amount_usd,
        },
        "beps_impact": {
            "eui_reduction_kbtu_sqft": rec.eui_reduction_kbtu_sqft,
            "compliance_contribution_pct": rec.beps_compliance_contribution_pct,
        },
        "carbon": {"annual_co2e_savings_mtco2": rec.annual_co2e_savings_mtco2},
        "mv_plan": {"ipmvp_option": rec.mv_option},
        "implementation": {
            "duration_weeks": rec.estimated_duration_weeks,
            "steps": rec.implementation_steps,
        },
    }


@router.patch("/{ecm_id}/status")
async def update_ecm_status(
    ecm_id: uuid.UUID,
    data: ECMStatusUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(ECMRecommendation).where(ECMRecommendation.id == ecm_id))
    rec = result.scalar_one_or_none()
    if not rec:
        raise HTTPException(status_code=404, detail="ECM not found")
    rec.status = data.status
    await db.flush()
    return {"status": "updated", "new_status": data.status.value}
