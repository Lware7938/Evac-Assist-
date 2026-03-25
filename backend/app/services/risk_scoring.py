"""
Composite Risk Scoring Service
EcoGuard's building energy and climate risk scoring methodology.
Designed for third-party validation and eventual peer-reviewed publication
(UMBC/bwtech research partnership).
"""
import uuid
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.models.risk import RiskScore
from app.models.building import Building
from app.models.energy import EnergyRecord
from app.models.carbon import CarbonRecord


# ── SCORE NORMALIZATION TABLES ─────────────────────────────────────────────────
# Each table maps a metric value to a 0–100 risk score (0=best, 100=worst)

# EUI Percentile → Risk score (relative to CBECS median for building type)
EUI_RATIO_TO_SCORE = [
    (0.50, 5),    # 50% below benchmark: very low risk
    (0.75, 15),
    (0.90, 25),
    (1.00, 35),   # At benchmark: moderate
    (1.10, 45),
    (1.25, 60),
    (1.50, 75),
    (2.00, 90),
    (float("inf"), 100),
]

# ENERGY STAR Score → Risk score (75+ = certified, 50= median)
ENERGY_STAR_TO_RISK = [
    (75, 10),    # 75+ = certified = low risk
    (65, 20),
    (50, 40),
    (35, 60),
    (25, 75),
    (10, 90),
    (0, 100),
]

# Carbon intensity (kg CO2e/sqft) → Risk score
CARBON_INTENSITY_TO_SCORE = [
    (2.0, 10),
    (5.0, 25),
    (10.0, 45),
    (15.0, 60),
    (20.0, 75),
    (30.0, 90),
    (float("inf"), 100),
]

# BEPS gap (% above target) → Risk score
BEPS_GAP_TO_SCORE = [
    (0.0, 5),     # Compliant
    (5.0, 20),
    (10.0, 40),
    (20.0, 60),
    (35.0, 80),
    (float("inf"), 100),
]

# EUI trend (% change over 12 months, positive = getting worse) → Risk score
TREND_TO_SCORE = [
    (-10.0, 5),   # 10% improvement
    (-5.0, 15),
    (0.0, 30),    # Flat
    (5.0, 50),
    (10.0, 70),
    (20.0, 90),
    (float("inf"), 100),
]


def interpolate_score(value: float, lookup_table: list[tuple]) -> float:
    """
    Linearly interpolate a risk score from a lookup table.
    Table format: [(threshold, score), ...] sorted ascending by threshold.
    """
    for i, (threshold, score) in enumerate(lookup_table):
        if value <= threshold:
            if i == 0:
                return float(score)
            prev_thresh, prev_score = lookup_table[i - 1]
            # Linear interpolation between previous and current breakpoint
            if threshold == prev_thresh:
                return float(score)
            ratio = (value - prev_thresh) / (threshold - prev_thresh)
            return prev_score + ratio * (score - prev_score)
    return float(lookup_table[-1][1])


class RiskScoringService:
    """
    EcoGuard Composite Risk Scoring Engine

    Scoring Methodology (v1.0):
    ─────────────────────────────────────────────────────────────────────────────
    The composite score is a weighted sum of six sub-scores, each normalized
    to a 0–100 scale where 0 = no risk and 100 = maximum risk.

    Sub-score weights (must sum to 1.0):
      Energy Intensity    25%  — EUI vs. CBECS/ENERGY STAR benchmark
      BEPS Compliance     25%  — Distance from BEPS target EUI
      Carbon Intensity    20%  — kg CO2e/sqft vs. peer group median
      Trend               10%  — 12-month EUI change direction
      Energy Cost Risk    10%  — Energy spend as % of operating budget exposure
      Grid Resilience     10%  — Building vulnerability to grid outages

    Validation: Methodology submitted for peer review through UMBC/bwtech
    research partnership. DOI will be updated upon publication.
    ─────────────────────────────────────────────────────────────────────────────
    """

    WEIGHTS = {
        "energy_intensity": 0.25,
        "beps_compliance": 0.25,
        "carbon_intensity": 0.20,
        "trend": 0.10,
        "energy_cost_risk": 0.10,
        "resilience": 0.10,
    }

    def __init__(self, db: AsyncSession):
        self.db = db

    def _score_energy_intensity(
        self, actual_eui: float, benchmark_eui: float
    ) -> float:
        """Score energy intensity relative to building type benchmark."""
        if not benchmark_eui or benchmark_eui == 0:
            return 50.0
        ratio = actual_eui / benchmark_eui
        return interpolate_score(ratio, EUI_RATIO_TO_SCORE)

    def _score_carbon_intensity(self, carbon_intensity_kgco2_sqft: Optional[float]) -> float:
        """Score carbon intensity per square foot."""
        if not carbon_intensity_kgco2_sqft:
            return 50.0
        return interpolate_score(carbon_intensity_kgco2_sqft, CARBON_INTENSITY_TO_SCORE)

    def _score_beps_compliance(
        self, actual_eui: float, target_eui: float
    ) -> float:
        """Score BEPS compliance gap."""
        if not target_eui or target_eui == 0:
            return 35.0  # Unknown target = moderate risk
        gap_pct = max(0.0, (actual_eui - target_eui) / target_eui * 100)
        return interpolate_score(gap_pct, BEPS_GAP_TO_SCORE)

    def _score_energy_trend(self, eui_trend_pct: Optional[float]) -> float:
        """Score the 12-month EUI trend direction."""
        if eui_trend_pct is None:
            return 35.0
        return interpolate_score(eui_trend_pct, TREND_TO_SCORE)

    def _score_energy_cost_risk(
        self, annual_energy_cost: float, estimated_operating_budget: float
    ) -> float:
        """Score energy cost as % of operating budget (proxy: $20/sqft typical)."""
        if not estimated_operating_budget or estimated_operating_budget == 0:
            return 40.0
        cost_pct = annual_energy_cost / estimated_operating_budget * 100
        # >30% of operating budget on energy = high risk
        breakpoints = [(5.0, 10), (10.0, 25), (15.0, 40), (20.0, 60), (30.0, 80), (float("inf"), 100)]
        return interpolate_score(cost_pct, breakpoints)

    def _score_resilience(
        self,
        has_backup_generation: bool = False,
        has_battery_storage: bool = False,
        is_critical_facility: bool = False,
        has_fema_storm_act_funding: bool = False,
        has_hazard_mitigation_plan: bool = False,
        flood_zone: Optional[str] = None,
    ) -> float:
        """
        Score grid resilience and outage vulnerability.
        Integrates FEMA STORM Act / Resilient Maryland RLF factors.
        Buildings with approved STORM Act funding or hazard mitigation plans
        receive improved resilience scores.
        """
        base_score = 60.0
        if has_backup_generation:
            base_score -= 20.0
        if has_battery_storage:
            base_score -= 15.0
        if is_critical_facility:
            base_score += 20.0  # Higher stakes for hospitals, data centers

        # FEMA STORM Act / Resilient Maryland RLF factors
        if has_fema_storm_act_funding:
            base_score -= 10.0  # Active resilience investment reduces risk
        if has_hazard_mitigation_plan:
            base_score -= 5.0   # Approved plan demonstrates preparedness

        # Flood zone exposure increases resilience risk
        if flood_zone:
            flood_risk = {
                "A": 15.0,   # High-risk zone
                "AE": 15.0,
                "V": 20.0,   # Coastal high-risk
                "VE": 20.0,
                "X500": 5.0, # Moderate risk (500-yr floodplain)
                "X": 0.0,    # Minimal risk
            }
            base_score += flood_risk.get(flood_zone.upper(), 5.0)

        return max(0.0, min(100.0, base_score))

    def _categorize_risk(self, composite_score: float) -> str:
        if composite_score <= 25:
            return "low"
        elif composite_score <= 50:
            return "medium"
        elif composite_score <= 75:
            return "high"
        else:
            return "critical"

    async def calculate_eui_trend(
        self, building_id: uuid.UUID, months: int = 12
    ) -> Optional[float]:
        """Calculate % change in EUI over the past N months vs. prior period."""
        now = datetime.utcnow()
        recent_start = now - timedelta(days=months * 30)
        prior_start = recent_start - timedelta(days=months * 30)

        def period_query(start, end):
            return select(EnergyRecord).where(
                and_(
                    EnergyRecord.building_id == building_id,
                    EnergyRecord.interval_start >= start,
                    EnergyRecord.interval_start < end,
                )
            )

        recent_res = await self.db.execute(period_query(recent_start, now))
        prior_res = await self.db.execute(period_query(prior_start, recent_start))

        recent_records = recent_res.scalars().all()
        prior_records = prior_res.scalars().all()

        if not recent_records or not prior_records:
            return None

        recent_kwh = sum(r.electricity_kwh or 0 for r in recent_records)
        prior_kwh = sum(r.electricity_kwh or 0 for r in prior_records)

        if prior_kwh == 0:
            return None
        return (recent_kwh - prior_kwh) / prior_kwh * 100

    async def score_building(
        self,
        building_id: uuid.UUID,
        actual_eui: float,
        benchmark_eui: float,
        carbon_intensity_kgco2_sqft: Optional[float] = None,
        annual_energy_cost_usd: float = 0.0,
        energy_star_score: Optional[int] = None,
        has_backup_generation: bool = False,
        has_battery_storage: bool = False,
        is_critical_facility: bool = False,
        has_fema_storm_act_funding: bool = False,
        has_hazard_mitigation_plan: bool = False,
        flood_zone: Optional[str] = None,
    ) -> RiskScore:
        """
        Calculate and persist a composite risk score for a building.
        """
        result = await self.db.execute(select(Building).where(Building.id == building_id))
        building = result.scalar_one()

        target_eui = building.beps_target_eui or benchmark_eui
        eui_trend_pct = await self.calculate_eui_trend(building_id)
        estimated_op_budget = building.gross_floor_area_sqft * 20.0  # $20/sqft proxy

        # Calculate all sub-scores
        energy_intensity_score = self._score_energy_intensity(actual_eui, benchmark_eui)
        carbon_score = self._score_carbon_intensity(carbon_intensity_kgco2_sqft)
        beps_score = self._score_beps_compliance(actual_eui, target_eui)
        trend_score = self._score_energy_trend(eui_trend_pct)
        cost_score = self._score_energy_cost_risk(annual_energy_cost_usd, estimated_op_budget)
        resilience_score = self._score_resilience(
            has_backup_generation, has_battery_storage, is_critical_facility,
            has_fema_storm_act_funding, has_hazard_mitigation_plan, flood_zone,
        )

        # Weighted composite
        composite = (
            energy_intensity_score * self.WEIGHTS["energy_intensity"] +
            carbon_score * self.WEIGHTS["carbon_intensity"] +
            beps_score * self.WEIGHTS["beps_compliance"] +
            trend_score * self.WEIGHTS["trend"] +
            cost_score * self.WEIGHTS["energy_cost_risk"] +
            resilience_score * self.WEIGHTS["resilience"]
        )

        risk_record = RiskScore(
            building_id=building_id,
            score_version="1.0",
            scoring_period_start=datetime.utcnow() - timedelta(days=365),
            scoring_period_end=datetime.utcnow(),
            composite_score=round(composite, 1),
            risk_category=self._categorize_risk(composite),
            energy_intensity_score=round(energy_intensity_score, 1),
            carbon_intensity_score=round(carbon_score, 1),
            beps_compliance_score=round(beps_score, 1),
            energy_cost_risk_score=round(cost_score, 1),
            resilience_score=round(resilience_score, 1),
            trend_score=round(trend_score, 1),
            eui_actual=actual_eui,
            eui_benchmark=benchmark_eui,
            carbon_intensity_kgco2_sqft=carbon_intensity_kgco2_sqft,
            energy_star_score=energy_star_score,
            beps_target_eui=target_eui,
            weight_energy_intensity=self.WEIGHTS["energy_intensity"],
            weight_carbon_intensity=self.WEIGHTS["carbon_intensity"],
            weight_beps_compliance=self.WEIGHTS["beps_compliance"],
            weight_energy_cost=self.WEIGHTS["energy_cost_risk"],
            weight_resilience=self.WEIGHTS["resilience"],
            weight_trend=self.WEIGHTS["trend"],
            key_risk_factors=self._identify_key_risks(
                energy_intensity_score, carbon_score, beps_score,
                trend_score, cost_score, resilience_score
            ),
        )

        self.db.add(risk_record)
        await self.db.flush()
        return risk_record

    def _identify_key_risks(
        self,
        energy_intensity_score: float,
        carbon_score: float,
        beps_score: float,
        trend_score: float,
        cost_score: float,
        resilience_score: float,
    ) -> list[dict]:
        """Identify the highest-scoring (worst) risk factors."""
        factors = [
            {"factor": "Energy Intensity vs. Benchmark", "score": energy_intensity_score, "weight": "25%"},
            {"factor": "BEPS Compliance Gap", "score": beps_score, "weight": "25%"},
            {"factor": "Carbon Intensity", "score": carbon_score, "weight": "20%"},
            {"factor": "Energy Trend (12-month)", "score": trend_score, "weight": "10%"},
            {"factor": "Energy Cost Exposure", "score": cost_score, "weight": "10%"},
            {"factor": "Grid Resilience", "score": resilience_score, "weight": "10%"},
        ]
        factors.sort(key=lambda x: x["score"], reverse=True)
        return [f for f in factors if f["score"] >= 50]
