"""
Grant Tracker Service
Manages funding sources, grant applications, and near-term action items
for EcoGuard buildings pursuing BEPS compliance and resilience upgrades.
"""
import uuid
from datetime import datetime, date
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.building import Building
from app.models.ecm import ECMRecommendation


# ── FUNDING SOURCE REGISTRY ──────────────────────────────────────────────────
# All known funding programs available to Maryland commercial buildings

FUNDING_SOURCES = [
    {
        "id": "MEA-CI-FY27",
        "name": "MEA C&I FY27 — Commercial Energy Efficiency Grant",
        "agency": "Maryland Energy Administration",
        "type": "state_grant",
        "max_award_usd": 75000,
        "match_pct": 25,
        "eligible_categories": [
            "lighting", "hvac", "building_envelope", "controls_automation",
            "renewable_energy", "water_heating",
        ],
        "application_open": "2026-10-01",
        "application_close": "2027-03-31",
        "fiscal_year": "FY2027",
        "stackable": True,
        "stackable_with": ["EmPOWER Maryland", "IRA 48C/179D", "BGE Smart Energy Savers"],
        "requirements": [
            "Completed ASHRAE Level 2 energy audit",
            "Building enrolled in BEPS pilot program",
            "Approved ECM implementation plan",
            "Minimum 15% projected EUI reduction",
        ],
        "notes": (
            "Downstream funding source for BEPS pilot buildings. "
            "Prioritizes projects that demonstrate compliance pathway with verified savings."
        ),
        "status": "upcoming",
        "url": "https://energy.maryland.gov/business/Pages/incentives/CommercialIndustrial.aspx",
    },
    {
        "id": "MCGB-TA",
        "name": "MCGB Technical Assistance Program",
        "agency": "Maryland Commission on Government Buildings",
        "type": "technical_assistance",
        "max_award_usd": 50000,
        "match_pct": 100,
        "eligible_categories": [
            "lighting", "hvac", "building_envelope", "controls_automation",
        ],
        "application_open": "2026-07-01",
        "application_close": "2026-12-31",
        "fiscal_year": "FY2027",
        "stackable": True,
        "stackable_with": ["MEA C&I FY27", "EmPOWER Maryland"],
        "requirements": [
            "Government-owned or publicly-funded building",
            "Located in Maryland",
            "Building BEPS compliance deadline within 3 years",
            "Willingness to share anonymized performance data",
        ],
        "notes": (
            "Free technical assistance including energy audits, ECM engineering analysis, "
            "and implementation support. Covers consultant costs for BEPS compliance planning."
        ),
        "status": "open",
        "url": "https://dbm.maryland.gov/Pages/MCGB.aspx",
    },
    {
        "id": "FEMA-STORM-RLF",
        "name": "FEMA STORM Act / Resilient Maryland RLF",
        "agency": "FEMA / Maryland Emergency Management Agency",
        "type": "revolving_loan",
        "max_award_usd": 500000,
        "loan_apr_pct": 2.0,
        "max_term_years": 20,
        "eligible_categories": [
            "renewable_energy", "building_envelope", "hvac",
        ],
        "application_open": "2026-01-01",
        "application_close": "2028-09-30",
        "fiscal_year": "FY2026-FY2028",
        "stackable": True,
        "stackable_with": ["MEA C&I FY27", "IRA 48C/179D"],
        "requirements": [
            "FEMA-approved hazard mitigation plan",
            "Located in Maryland",
            "Building resilience assessment completed",
            "Project improves grid independence or disaster resilience",
        ],
        "notes": (
            "Low-interest revolving loan for building resilience upgrades. "
            "Covers backup generation, envelope hardening, flood mitigation, "
            "and grid independence improvements. Administered by MEMA."
        ),
        "status": "open",
        "url": "https://www.fema.gov/grants/mitigation/safeguarding-tomorrow",
    },
]


# ── ACTION ITEMS ──────────────────────────────────────────────────────────────
# Near-term action items for grant applications and compliance

ACTION_ITEMS = [
    {
        "id": "ACT-001",
        "title": "Submit MCGB TA Program Application",
        "description": (
            "Apply for free technical assistance through the Maryland Commission on "
            "Government Buildings (MCGB) TA Program. Covers energy audit and ECM engineering "
            "analysis costs for BEPS compliance planning."
        ),
        "funding_source_id": "MCGB-TA",
        "priority": "high",
        "category": "near_term",
        "deadline": "2026-12-31",
        "estimated_value_usd": 50000,
        "effort_level": "low",
        "status": "pending",
        "steps": [
            "Gather building portfolio data (GFA, EUI, ENERGY STAR scores)",
            "Confirm building eligibility (government-owned/publicly-funded)",
            "Complete MCGB TA online application form",
            "Attach most recent utility data (12+ months)",
            "Submit signed authorization letter from building owner/operator",
            "Schedule intake meeting with MCGB program coordinator",
        ],
        "dependencies": [],
        "notes": (
            "This is the highest-priority near-term action. Free TA can offset $30K–$50K "
            "in consulting fees and accelerates BEPS compliance timeline by 6–12 months."
        ),
    },
    {
        "id": "ACT-002",
        "title": "Prepare MEA C&I FY27 Grant Application Package",
        "description": (
            "Assemble application materials for MEA Commercial & Industrial FY27 grant. "
            "Requires completed Level 2 audit and approved ECM plan."
        ),
        "funding_source_id": "MEA-CI-FY27",
        "priority": "medium",
        "category": "near_term",
        "deadline": "2027-03-31",
        "estimated_value_usd": 75000,
        "effort_level": "medium",
        "status": "pending",
        "steps": [
            "Complete ASHRAE Level 2 energy audit (or use MCGB TA results)",
            "Finalize ECM implementation plan with contractor bids",
            "Calculate projected EUI reduction (must exceed 15%)",
            "Prepare project budget with matching fund documentation",
            "Compile building BEPS pilot enrollment confirmation",
            "Submit application via MEA online portal",
        ],
        "dependencies": ["ACT-001"],
        "notes": (
            "Application window opens Oct 2026. Use MCGB TA audit results "
            "to strengthen the application. 25% match up to $75K."
        ),
    },
    {
        "id": "ACT-003",
        "title": "Apply for FEMA STORM Act Resilient Maryland RLF",
        "description": (
            "Secure low-interest revolving loan for building resilience upgrades "
            "under the FEMA STORM Act, administered by MEMA."
        ),
        "funding_source_id": "FEMA-STORM-RLF",
        "priority": "medium",
        "category": "near_term",
        "deadline": "2028-09-30",
        "estimated_value_usd": 500000,
        "effort_level": "high",
        "status": "pending",
        "steps": [
            "Complete building resilience assessment via EcoGuard Risk Scoring",
            "Verify county has FEMA-approved hazard mitigation plan",
            "Identify resilience ECMs (backup gen, envelope hardening, solar+storage)",
            "Prepare loan application with project scope and cost estimates",
            "Submit through MEMA Resilient Maryland portal",
            "Schedule FEMA technical review meeting",
        ],
        "dependencies": [],
        "notes": (
            "2% APR, 20-year term. Especially valuable for buildings with high "
            "grid resilience risk scores (>50). Stackable with MEA and IRA credits."
        ),
    },
]


class GrantTrackerService:
    """
    EcoGuard Grant Tracker
    Manages funding source eligibility, action items, and application workflows.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    def get_all_funding_sources(self) -> list[dict]:
        """Return all registered funding sources."""
        return FUNDING_SOURCES

    def get_funding_source(self, source_id: str) -> Optional[dict]:
        """Get a specific funding source by ID."""
        for source in FUNDING_SOURCES:
            if source["id"] == source_id:
                return source
        return None

    def get_eligible_funding(
        self,
        building_type: str,
        state: str,
        ecm_categories: Optional[list[str]] = None,
        is_pilot_building: bool = False,
    ) -> list[dict]:
        """Filter funding sources to those eligible for a building's profile."""
        eligible = []
        for source in FUNDING_SOURCES:
            if state != "MD":
                continue
            if ecm_categories:
                has_overlap = any(
                    cat in source.get("eligible_categories", [])
                    for cat in ecm_categories
                )
                if not has_overlap:
                    continue
            eligible.append(source)
        return eligible

    def get_action_items(
        self,
        status: Optional[str] = None,
        priority: Optional[str] = None,
    ) -> list[dict]:
        """Get action items, optionally filtered by status or priority."""
        items = ACTION_ITEMS
        if status:
            items = [i for i in items if i["status"] == status]
        if priority:
            items = [i for i in items if i["priority"] == priority]
        return items

    def get_action_item(self, action_id: str) -> Optional[dict]:
        """Get a specific action item by ID."""
        for item in ACTION_ITEMS:
            if item["id"] == action_id:
                return item
        return None

    async def get_building_funding_summary(
        self, building_id: uuid.UUID
    ) -> dict:
        """
        Generate a funding summary for a building including
        total available funding, eligible programs, and action items.
        """
        result = await self.db.execute(
            select(Building).where(Building.id == building_id)
        )
        building = result.scalar_one()

        # Get existing ECM recommendations
        ecm_result = await self.db.execute(
            select(ECMRecommendation).where(
                ECMRecommendation.building_id == building_id
            )
        )
        ecms = ecm_result.scalars().all()
        ecm_categories = list(set(e.category.value for e in ecms))

        eligible = self.get_eligible_funding(
            building_type=building.building_type.value,
            state=building.state,
            ecm_categories=ecm_categories,
        )

        total_grant_potential = sum(
            s.get("max_award_usd", 0)
            for s in eligible
            if s["type"] in ("state_grant", "technical_assistance")
        )
        total_loan_potential = sum(
            s.get("max_award_usd", 0)
            for s in eligible
            if s["type"] == "revolving_loan"
        )

        return {
            "building_id": str(building_id),
            "eligible_funding_sources": len(eligible),
            "total_grant_potential_usd": total_grant_potential,
            "total_loan_potential_usd": total_loan_potential,
            "funding_sources": eligible,
            "action_items": self.get_action_items(),
        }
