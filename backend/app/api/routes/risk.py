"""Composite Risk Scoring API routes."""
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database import get_db
from app.models.risk import RiskScore
from app.services.risk_scoring import RiskScoringService

router = APIRouter()


class RiskScoreRequest(BaseModel):
    building_id: uuid.UUID
    actual_eui: float
    benchmark_eui: float
    carbon_intensity_kgco2_sqft: Optional[float] = None
    annual_energy_cost_usd: float = 0.0
    energy_star_score: Optional[int] = None
    has_backup_generation: bool = False
    has_battery_storage: bool = False
    is_critical_facility: bool = False
    has_fema_storm_act_funding: bool = False
    has_hazard_mitigation_plan: bool = False
    flood_zone: Optional[str] = None


@router.post("/calculate")
async def calculate_risk_score(
    data: RiskScoreRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Calculate composite energy risk score for a building.
    Methodology: EcoGuard Risk Scoring v1.0 (UMBC/bwtech research partnership).
    """
    svc = RiskScoringService(db)
    score = await svc.score_building(
        building_id=data.building_id,
        actual_eui=data.actual_eui,
        benchmark_eui=data.benchmark_eui,
        carbon_intensity_kgco2_sqft=data.carbon_intensity_kgco2_sqft,
        annual_energy_cost_usd=data.annual_energy_cost_usd,
        energy_star_score=data.energy_star_score,
        has_backup_generation=data.has_backup_generation,
        has_battery_storage=data.has_battery_storage,
        is_critical_facility=data.is_critical_facility,
        has_fema_storm_act_funding=data.has_fema_storm_act_funding,
        has_hazard_mitigation_plan=data.has_hazard_mitigation_plan,
        flood_zone=data.flood_zone,
    )
    return {
        "risk_score_id": str(score.id),
        "building_id": str(data.building_id),
        "composite_score": score.composite_score,
        "risk_category": score.risk_category,
        "sub_scores": {
            "energy_intensity": score.energy_intensity_score,
            "carbon_intensity": score.carbon_intensity_score,
            "beps_compliance": score.beps_compliance_score,
            "energy_cost_risk": score.energy_cost_risk_score,
            "resilience": score.resilience_score,
            "trend": score.trend_score,
        },
        "weights": {
            "energy_intensity": score.weight_energy_intensity,
            "carbon_intensity": score.weight_carbon_intensity,
            "beps_compliance": score.weight_beps_compliance,
            "energy_cost": score.weight_energy_cost,
            "resilience": score.weight_resilience,
            "trend": score.weight_trend,
        },
        "key_risk_factors": score.key_risk_factors,
        "methodology_reference": score.methodology_reference,
        "calculated_at": score.calculated_at,
    }


@router.get("/building/{building_id}/history")
async def get_risk_history(building_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Get historical risk scores for a building."""
    result = await db.execute(
        select(RiskScore).where(RiskScore.building_id == building_id)
        .order_by(RiskScore.calculated_at.desc()).limit(12)
    )
    scores = result.scalars().all()
    return [
        {
            "id": str(s.id),
            "composite_score": s.composite_score,
            "risk_category": s.risk_category,
            "energy_intensity_score": s.energy_intensity_score,
            "beps_compliance_score": s.beps_compliance_score,
            "carbon_intensity_score": s.carbon_intensity_score,
            "calculated_at": s.calculated_at,
        }
        for s in scores
    ]


@router.get("/methodology")
async def get_scoring_methodology():
    """Return the full risk scoring methodology documentation."""
    return {
        "name": "EcoGuard Composite Energy Risk Scoring Methodology",
        "version": "1.0",
        "validation_status": "Submitted for peer review — UMBC/bwtech Research Partnership",
        "composite_formula": "Weighted sum of 6 normalized sub-scores (0–100 each)",
        "sub_scores": [
            {"name": "Energy Intensity vs. Benchmark", "weight": "25%",
             "description": "EUI ratio vs. CBECS median for building type"},
            {"name": "BEPS Compliance Gap", "weight": "25%",
             "description": "Distance from jurisdiction BEPS target EUI"},
            {"name": "Carbon Intensity", "weight": "20%",
             "description": "kg CO2e/sqft vs. peer group"},
            {"name": "Energy Trend", "weight": "10%",
             "description": "12-month EUI direction of change"},
            {"name": "Energy Cost Exposure", "weight": "10%",
             "description": "Annual energy cost as % of operating budget"},
            {"name": "Grid Resilience", "weight": "10%",
             "description": "Vulnerability to grid outages (backup generation, storage)"},
        ],
        "risk_categories": {
            "low": "Score 0–25: Strong energy performance, minimal regulatory risk",
            "medium": "Score 26–50: Moderate risk, ECMs recommended",
            "high": "Score 51–75: Significant risk, BEPS compliance action required",
            "critical": "Score 76–100: Immediate action required, regulatory penalties likely",
        },
    }
