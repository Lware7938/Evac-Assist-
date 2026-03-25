"""
ECM Recommendation Engine
Automatically generates Energy Conservation Measure recommendations
ranked by ROI, payback period, complexity, and BEPS compliance impact.
Includes utility rebate matching (EmPOWER Maryland, IRA credits).
"""
import uuid
from datetime import datetime
from typing import Optional
import numpy as np
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.ecm import ECMRecommendation, ECMCategory, ImplementationComplexity, ECMStatus
from app.models.building import Building
from app.models.audit import AuditReport, AuditLevel


# ── ECM KNOWLEDGE BASE ─────────────────────────────────────────────────────────
# Pre-loaded ECM templates with typical cost/savings ranges
# Costs in $/sqft or $/unit as noted; savings in % of end-use

ECM_LIBRARY = [
    # ── LIGHTING ────────────────────────────────────────────────────────────────
    {
        "id": "LTG-001",
        "category": ECMCategory.LIGHTING,
        "title": "LED Retrofit — Interior General Areas",
        "description": (
            "Replace fluorescent T8/T12 and incandescent fixtures with LED equivalents. "
            "Typical wattage reduction: 40–60%. Applies to offices, corridors, and common areas."
        ),
        "cost_per_sqft": 1.50,
        "savings_pct_of_lighting": 0.45,
        "lighting_fraction_of_eui": 0.30,
        "complexity": ImplementationComplexity.LOW,
        "duration_weeks": 2,
        "ipmvp_option": "B",
        "ira_eligible": True,
        "ira_credit_pct": 0.30,
        "empower_md_eligible": True,
        "empower_md_rebate_per_lamp": 5.0,
        "applicable_building_types": ["office", "retail", "school", "hotel", "warehouse"],
        "min_gfa_sqft": 5000,
    },
    {
        "id": "LTG-002",
        "category": ECMCategory.LIGHTING,
        "title": "LED Retrofit — Parking & Exterior",
        "description": (
            "Replace HID (HPS/MH) parking and exterior fixtures with LED. "
            "Average 60–70% energy reduction. Adds motion sensing controls."
        ),
        "cost_per_sqft": 0.25,
        "savings_pct_of_lighting": 0.60,
        "lighting_fraction_of_eui": 0.05,
        "complexity": ImplementationComplexity.LOW,
        "duration_weeks": 1,
        "ipmvp_option": "B",
        "ira_eligible": True,
        "ira_credit_pct": 0.30,
        "empower_md_eligible": True,
        "empower_md_rebate_per_lamp": 50.0,
        "applicable_building_types": ["office", "retail", "warehouse", "multifamily", "hotel"],
        "min_gfa_sqft": 5000,
    },
    {
        "id": "LTG-003",
        "category": ECMCategory.CONTROLS_AUTOMATION,
        "title": "Occupancy & Daylight Harvesting Controls",
        "description": (
            "Install occupancy sensors and dimmable LED drivers with daylight harvesting. "
            "Estimated 15–25% reduction in lighting energy beyond LED retrofit."
        ),
        "cost_per_sqft": 0.80,
        "savings_pct_of_lighting": 0.20,
        "lighting_fraction_of_eui": 0.30,
        "complexity": ImplementationComplexity.LOW,
        "duration_weeks": 2,
        "ipmvp_option": "B",
        "ira_eligible": False,
        "empower_md_eligible": True,
        "empower_md_rebate_per_sqft": 0.15,
        "applicable_building_types": ["office", "school", "retail"],
        "min_gfa_sqft": 10000,
    },
    # ── HVAC ─────────────────────────────────────────────────────────────────
    {
        "id": "HVAC-001",
        "category": ECMCategory.HVAC,
        "title": "Variable Frequency Drives on HVAC Fans & Pumps",
        "description": (
            "Install VFDs on air handling unit supply/return fans and hydronic pumps. "
            "Affinity law: 50% speed reduction = 87.5% power reduction. "
            "Average HVAC energy savings: 20–35%."
        ),
        "cost_per_ton_hvac": 400,
        "cost_per_sqft": 0.80,
        "savings_pct_of_hvac": 0.25,
        "hvac_fraction_of_eui": 0.40,
        "complexity": ImplementationComplexity.MEDIUM,
        "duration_weeks": 4,
        "ipmvp_option": "C",
        "ira_eligible": True,
        "ira_credit_pct": 0.30,
        "empower_md_eligible": True,
        "applicable_building_types": ["office", "hotel", "hospital", "retail", "multifamily"],
        "min_gfa_sqft": 20000,
    },
    {
        "id": "HVAC-002",
        "category": ECMCategory.HVAC,
        "title": "HVAC Equipment Replacement — High-Efficiency",
        "description": (
            "Replace end-of-life HVAC equipment (>15 years) with high-efficiency units. "
            "Chillers: ≥0.5 kW/ton. RTUs: ≥18 SEER2. Boilers: ≥95% AFUE."
        ),
        "cost_per_ton_hvac": 800,
        "cost_per_sqft": 3.50,
        "savings_pct_of_hvac": 0.30,
        "hvac_fraction_of_eui": 0.40,
        "complexity": ImplementationComplexity.HIGH,
        "duration_weeks": 12,
        "ipmvp_option": "C",
        "ira_eligible": True,
        "ira_credit_pct": 0.30,
        "empower_md_eligible": True,
        "applicable_building_types": ["office", "hotel", "hospital", "school", "retail"],
        "min_gfa_sqft": 15000,
        "min_equipment_age_years": 15,
    },
    {
        "id": "HVAC-003",
        "category": ECMCategory.CONTROLS_AUTOMATION,
        "title": "Building Automation System (BAS) Upgrade",
        "description": (
            "Upgrade or install modern DDC-based building automation system with "
            "advanced scheduling, demand-controlled ventilation (DCV), and fault detection."
        ),
        "cost_per_sqft": 2.00,
        "savings_pct_of_hvac": 0.15,
        "hvac_fraction_of_eui": 0.40,
        "complexity": ImplementationComplexity.HIGH,
        "duration_weeks": 8,
        "ipmvp_option": "C",
        "ira_eligible": False,
        "empower_md_eligible": True,
        "applicable_building_types": ["office", "hospital", "school", "hotel"],
        "min_gfa_sqft": 25000,
    },
    # ── BUILDING ENVELOPE ────────────────────────────────────────────────────
    {
        "id": "ENV-001",
        "category": ECMCategory.BUILDING_ENVELOPE,
        "title": "Air Sealing & Weatherization",
        "description": (
            "Seal building envelope air leakage points: penetrations, joints, "
            "window perimeters, loading dock doors. Typical heating/cooling savings: 5–15%."
        ),
        "cost_per_sqft": 0.50,
        "savings_pct_of_hvac": 0.08,
        "hvac_fraction_of_eui": 0.40,
        "complexity": ImplementationComplexity.LOW,
        "duration_weeks": 2,
        "ipmvp_option": "B",
        "ira_eligible": True,
        "ira_credit_pct": 0.30,
        "empower_md_eligible": True,
        "applicable_building_types": ["office", "retail", "warehouse", "school", "multifamily"],
        "min_gfa_sqft": 5000,
    },
    {
        "id": "ENV-002",
        "category": ECMCategory.BUILDING_ENVELOPE,
        "title": "Cool Roof / Roof Insulation Upgrade",
        "description": (
            "Install high-reflectance cool roof coating (SRI ≥ 78) or add R-20+ roof insulation. "
            "Cooling energy reduction: 10–25% depending on climate."
        ),
        "cost_per_sqft": 1.20,
        "savings_pct_of_hvac": 0.12,
        "hvac_fraction_of_eui": 0.40,
        "complexity": ImplementationComplexity.MEDIUM,
        "duration_weeks": 3,
        "ipmvp_option": "B",
        "ira_eligible": True,
        "ira_credit_pct": 0.30,
        "empower_md_eligible": False,
        "applicable_building_types": ["office", "retail", "warehouse", "school"],
        "min_gfa_sqft": 10000,
    },
    # ── RENEWABLE ENERGY ─────────────────────────────────────────────────────
    {
        "id": "RE-001",
        "category": ECMCategory.RENEWABLE_ENERGY,
        "title": "Rooftop Solar PV System",
        "description": (
            "Install grid-tied rooftop photovoltaic system. "
            "Typical sizing: 10–15 W/sqft of available roof area. "
            "Maryland: ≈4.3 peak sun hours/day. "
            "30% federal ITC + Maryland state incentives available."
        ),
        "cost_per_watt_dc": 2.80,
        "cost_per_sqft": 5.00,
        "savings_pct_of_electricity": 0.30,
        "complexity": ImplementationComplexity.HIGH,
        "duration_weeks": 10,
        "ipmvp_option": "B",
        "ira_eligible": True,
        "ira_credit_pct": 0.30,
        "empower_md_eligible": True,
        "empower_md_rebate_per_watt": 0.10,
        "applicable_building_types": ["office", "retail", "warehouse", "school", "multifamily"],
        "min_gfa_sqft": 10000,
    },
    # ── PLUG LOADS ───────────────────────────────────────────────────────────
    {
        "id": "PL-001",
        "category": ECMCategory.PLUG_LOADS,
        "title": "Plug Load Management & Smart Power Strips",
        "description": (
            "Deploy smart power strips and plug load management software to eliminate "
            "vampire loads and schedule non-critical equipment shutdown. "
            "Typical savings: 3–8% of total electricity."
        ),
        "cost_per_sqft": 0.15,
        "savings_pct_of_electricity": 0.05,
        "complexity": ImplementationComplexity.LOW,
        "duration_weeks": 1,
        "ipmvp_option": "B",
        "ira_eligible": False,
        "empower_md_eligible": False,
        "applicable_building_types": ["office", "school", "hotel"],
        "min_gfa_sqft": 5000,
    },
]

# ── IRA SECTION 179D DEDUCTION THRESHOLDS ─────────────────────────────────────
IRA_179D_MAX_DEDUCTION_PER_SQFT = 5.00   # $/sqft for full deduction (2023+)
DISCOUNT_RATE = 0.05   # 5% real discount rate for NPV calculations


class ECMRecommendationEngine:
    """
    ECM Recommendation Engine
    Analyzes audit data and generates prioritized ECM recommendations
    with full financial analysis and rebate matching.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    def screen_applicable_ecms(
        self,
        building_type: str,
        gross_floor_area_sqft: float,
        hvac_equipment_age_years: Optional[int] = None,
        state: str = "MD",
    ) -> list[dict]:
        """Filter ECM library to applicable measures for this building."""
        applicable = []
        for ecm in ECM_LIBRARY:
            # Building type filter
            if building_type.lower() not in ecm.get("applicable_building_types", []):
                continue
            # Minimum floor area
            if gross_floor_area_sqft < ecm.get("min_gfa_sqft", 0):
                continue
            # Equipment age requirement
            min_age = ecm.get("min_equipment_age_years")
            if min_age and hvac_equipment_age_years and hvac_equipment_age_years < min_age:
                continue
            applicable.append(ecm)
        return applicable

    def estimate_ecm_savings(
        self,
        ecm_template: dict,
        annual_electricity_kwh: float,
        annual_natural_gas_therms: float,
        gross_floor_area_sqft: float,
        electricity_rate_per_kwh: float = 0.12,
        gas_rate_per_therm: float = 1.50,
    ) -> dict:
        """
        Estimate annual energy and cost savings for an ECM.
        Uses simplified engineering estimates based on end-use fractions.
        """
        cat = ecm_template["category"]
        elec_savings_kwh = 0.0
        gas_savings_therms = 0.0

        # Lighting savings (electricity only)
        if cat in [ECMCategory.LIGHTING]:
            frac = ecm_template.get("lighting_fraction_of_eui", 0.3)
            savings_pct = ecm_template.get("savings_pct_of_lighting", 0.4)
            elec_savings_kwh = annual_electricity_kwh * frac * savings_pct

        # HVAC savings (split electricity/gas proportionally)
        elif cat in [ECMCategory.HVAC, ECMCategory.CONTROLS_AUTOMATION]:
            hvac_frac = ecm_template.get("hvac_fraction_of_eui", 0.4)
            savings_pct = ecm_template.get("savings_pct_of_hvac", 0.2)
            # Assume 60% of HVAC is electricity (cooling/fans), 40% gas (heating)
            elec_savings_kwh = annual_electricity_kwh * hvac_frac * 0.60 * savings_pct
            gas_savings_therms = annual_natural_gas_therms * hvac_frac * 0.40 * savings_pct

        # Envelope savings
        elif cat == ECMCategory.BUILDING_ENVELOPE:
            hvac_frac = ecm_template.get("hvac_fraction_of_eui", 0.4)
            savings_pct = ecm_template.get("savings_pct_of_hvac", 0.08)
            elec_savings_kwh = annual_electricity_kwh * hvac_frac * 0.60 * savings_pct
            gas_savings_therms = annual_natural_gas_therms * hvac_frac * 0.40 * savings_pct

        # Renewable energy (generation offset)
        elif cat == ECMCategory.RENEWABLE_ENERGY:
            savings_pct = ecm_template.get("savings_pct_of_electricity", 0.30)
            elec_savings_kwh = annual_electricity_kwh * savings_pct

        # Plug loads
        elif cat == ECMCategory.PLUG_LOADS:
            savings_pct = ecm_template.get("savings_pct_of_electricity", 0.05)
            elec_savings_kwh = annual_electricity_kwh * savings_pct

        annual_cost_savings = (
            elec_savings_kwh * electricity_rate_per_kwh +
            gas_savings_therms * gas_rate_per_therm
        )

        # CO2e savings (use US average factor 0.854 lb/kWh → 0.000387 mtCO2e/kWh)
        co2e_savings_mtco2 = elec_savings_kwh * 0.000387 + gas_savings_therms * 0.005307

        return {
            "annual_electricity_savings_kwh": elec_savings_kwh,
            "annual_gas_savings_therms": gas_savings_therms,
            "annual_cost_savings_usd": annual_cost_savings,
            "annual_co2e_savings_mtco2": co2e_savings_mtco2,
        }

    def calculate_financials(
        self,
        install_cost: float,
        annual_savings: float,
        analysis_period_years: int = 20,
        discount_rate: float = DISCOUNT_RATE,
        rebate_amount: float = 0.0,
        ira_credit: float = 0.0,
    ) -> dict:
        """Calculate payback, NPV, and IRR for an ECM."""
        net_cost = install_cost - rebate_amount - ira_credit
        simple_payback = net_cost / annual_savings if annual_savings > 0 else float("inf")

        # NPV: PV of savings stream minus net cost
        pv_savings = sum(
            annual_savings / ((1 + discount_rate) ** year)
            for year in range(1, analysis_period_years + 1)
        )
        npv = pv_savings - net_cost

        # IRR via Newton-Raphson approximation
        irr = self._estimate_irr(net_cost, annual_savings, analysis_period_years)

        return {
            "net_cost_usd": net_cost,
            "simple_payback_years": simple_payback,
            "net_present_value_usd": npv,
            "internal_rate_of_return_pct": irr,
            "discount_rate_pct": discount_rate * 100,
            "analysis_period_years": analysis_period_years,
        }

    def _estimate_irr(
        self, initial_cost: float, annual_savings: float, years: int
    ) -> Optional[float]:
        """Estimate IRR using bisection method."""
        if annual_savings <= 0 or initial_cost <= 0:
            return None
        try:
            # Cash flows: -cost at t=0, +savings each year
            cash_flows = [-initial_cost] + [annual_savings] * years

            def npv_at_rate(r):
                return sum(cf / (1 + r) ** t for t, cf in enumerate(cash_flows))

            lo, hi = 0.0, 5.0
            for _ in range(100):
                mid = (lo + hi) / 2
                if npv_at_rate(mid) > 0:
                    lo = mid
                else:
                    hi = mid
                if abs(hi - lo) < 1e-6:
                    break
            irr = (lo + hi) / 2 * 100
            return round(irr, 1) if 0 < irr < 500 else None
        except Exception:
            return None

    def match_rebates(
        self,
        ecm_template: dict,
        state: str,
        install_cost_usd: float,
        gross_floor_area_sqft: float,
    ) -> list[dict]:
        """
        Match available utility rebates and incentive programs to an ECM.
        Currently covers EmPOWER Maryland and IRA federal credits.
        """
        rebates = []

        # ── IRA SECTION 48C / 179D ─────────────────────────────────────────
        if ecm_template.get("ira_eligible"):
            ira_pct = ecm_template.get("ira_credit_pct", 0.30)
            ira_amount = install_cost_usd * ira_pct
            rebates.append({
                "program": "IRA Investment Tax Credit (Section 48C/179D)",
                "type": "federal_tax_credit",
                "amount_usd": ira_amount,
                "percentage": ira_pct * 100,
                "source": "Inflation Reduction Act (2022)",
                "expiry": "2032-12-31",
                "notes": "25% bonus for projects in energy communities",
            })

        # ── EMPOWER MARYLAND ──────────────────────────────────────────────
        if ecm_template.get("empower_md_eligible") and state == "MD":
            rebate_per_sqft = ecm_template.get("empower_md_rebate_per_sqft", 0)
            rebate_per_lamp = ecm_template.get("empower_md_rebate_per_lamp", 0)
            rebate_per_watt = ecm_template.get("empower_md_rebate_per_watt", 0)

            amount = 0.0
            if rebate_per_sqft:
                amount = rebate_per_sqft * gross_floor_area_sqft
            elif rebate_per_watt:
                # Estimate watt capacity: assume 10W/sqft for solar
                amount = rebate_per_watt * gross_floor_area_sqft * 10

            if amount > 0:
                rebates.append({
                    "program": "EmPOWER Maryland — Commercial Energy Efficiency",
                    "type": "utility_rebate",
                    "amount_usd": min(amount, 0.50 * install_cost_usd),  # Cap at 50% of cost
                    "source": "Maryland Energy Administration / BGE/Pepco/Delmarva/SMECO",
                    "expiry": "2025-12-31",
                    "notes": "Subject to utility territory and available program funds",
                })

        # ── BGE SMART ENERGY SAVERS PROGRAM ──────────────────────────────
        if state == "MD" and ecm_template["category"] == ECMCategory.HVAC:
            rebates.append({
                "program": "BGE Smart Energy Savers — HVAC",
                "type": "utility_rebate",
                "amount_usd": min(2000.0, install_cost_usd * 0.10),
                "source": "BGE Smart Energy Savers Program",
                "notes": "Requires BGE territory; pre-approval recommended",
            })

        # ── MEA C&I FY27 (Maryland Energy Administration Commercial & Industrial) ──
        # Downstream funding source for BEPS pilot buildings.
        # FY2027 cycle targets commercial buildings pursuing BEPS compliance.
        if state == "MD" and ecm_template.get("ira_eligible"):
            mea_amount = min(install_cost_usd * 0.25, 75000.0)  # 25% up to $75K cap
            rebates.append({
                "program": "MEA C&I FY27 — Commercial Energy Efficiency Grant",
                "type": "state_grant",
                "amount_usd": mea_amount,
                "percentage": 25.0,
                "source": "Maryland Energy Administration — Commercial & Industrial Program",
                "expiry": "2027-06-30",
                "notes": (
                    "FY2027 downstream funding for BEPS pilot buildings. "
                    "Prioritizes buildings with completed Level 2 audits and approved ECM plans. "
                    "Stackable with EmPOWER Maryland and IRA credits. "
                    "Application window: Oct 2026 – Mar 2027."
                ),
                "pilot_building_eligible": True,
            })

        # ── FEMA STORM Act / Resilient Maryland RLF ─────────────────────────
        # Revolving Loan Fund for resilience upgrades under the STORM Act
        # (Safeguarding Tomorrow through Ongoing Risk Mitigation).
        if state == "MD" and ecm_template["category"] in [
            ECMCategory.RENEWABLE_ENERGY,
            ECMCategory.BUILDING_ENVELOPE,
            ECMCategory.HVAC,
        ]:
            fema_loan_amount = min(install_cost_usd * 0.75, 500000.0)
            rebates.append({
                "program": "FEMA STORM Act / Resilient Maryland RLF",
                "type": "revolving_loan",
                "amount_usd": fema_loan_amount,
                "source": "FEMA Safeguarding Tomorrow RLF — Maryland MEMA Subgrant",
                "expiry": "2028-09-30",
                "notes": (
                    "Low-interest revolving loan (1–3% APR) for building resilience upgrades. "
                    "Covers backup generation, envelope hardening, flood mitigation, and grid independence. "
                    "Requires FEMA-approved hazard mitigation plan. "
                    "Administered by Maryland Emergency Management Agency (MEMA)."
                ),
                "loan_apr_pct": 2.0,
                "max_term_years": 20,
            })

        return rebates

    async def generate_recommendations(
        self,
        building_id: uuid.UUID,
        audit_id: Optional[uuid.UUID],
        annual_electricity_kwh: float,
        annual_natural_gas_therms: float,
        annual_energy_cost_usd: float,
        hvac_equipment_age_years: Optional[int] = None,
        electricity_rate_per_kwh: float = 0.12,
        gas_rate_per_therm: float = 1.50,
        target_payback_years: float = 10.0,
    ) -> list[ECMRecommendation]:
        """
        Main entry point: generate and persist all applicable ECM recommendations.
        Filters, scores, and ranks ECMs by ROI.
        """
        result = await self.db.execute(select(Building).where(Building.id == building_id))
        building = result.scalar_one()

        applicable = self.screen_applicable_ecms(
            building.building_type.value,
            building.gross_floor_area_sqft,
            hvac_equipment_age_years,
            building.state,
        )

        recommendations = []
        for ecm_tpl in applicable:
            savings = self.estimate_ecm_savings(
                ecm_tpl,
                annual_electricity_kwh,
                annual_natural_gas_therms,
                building.gross_floor_area_sqft,
                electricity_rate_per_kwh,
                gas_rate_per_therm,
            )

            # Skip if negligible savings
            if savings["annual_cost_savings_usd"] < 500:
                continue

            install_cost = ecm_tpl.get("cost_per_sqft", 1.0) * building.gross_floor_area_sqft
            rebates = self.match_rebates(ecm_tpl, building.state, install_cost, building.gross_floor_area_sqft)
            total_rebate = sum(r["amount_usd"] for r in rebates)
            ira_credits = sum(r["amount_usd"] for r in rebates if r["type"] == "federal_tax_credit")

            financials = self.calculate_financials(
                install_cost,
                savings["annual_cost_savings_usd"],
                rebate_amount=total_rebate - ira_credits,
                ira_credit=ira_credits,
            )

            # BEPS compliance contribution
            eui_reduction = (
                savings["annual_electricity_savings_kwh"] * 3.412 / building.gross_floor_area_sqft
            ) if building.gross_floor_area_sqft else 0

            beps_contribution = None
            if building.beps_target_eui and building.beps_target_eui > 0:
                # Estimate % of BEPS gap this ECM closes
                beps_contribution = eui_reduction / max(1.0, building.beps_target_eui) * 100

            rec = ECMRecommendation(
                building_id=building_id,
                audit_id=audit_id,
                category=ecm_tpl["category"],
                title=ecm_tpl["title"],
                description=ecm_tpl["description"],
                complexity=ecm_tpl["complexity"],
                status=ECMStatus.RECOMMENDED,
                estimated_install_cost_usd=install_cost,
                cost_range_low_usd=install_cost * 0.80,
                cost_range_high_usd=install_cost * 1.30,
                annual_energy_savings_kwh=savings["annual_electricity_savings_kwh"],
                annual_gas_savings_therms=savings["annual_gas_savings_therms"],
                annual_cost_savings_usd=savings["annual_cost_savings_usd"],
                annual_co2e_savings_mtco2=savings["annual_co2e_savings_mtco2"],
                simple_payback_years=financials["simple_payback_years"],
                net_present_value_usd=financials["net_present_value_usd"],
                internal_rate_of_return_pct=financials["internal_rate_of_return_pct"],
                discount_rate_used_pct=financials["discount_rate_pct"],
                available_rebates=rebates,
                total_rebate_potential_usd=total_rebate,
                net_cost_after_rebates_usd=financials["net_cost_usd"],
                ira_credit_eligible=ecm_tpl.get("ira_eligible", False),
                ira_credit_pct=ecm_tpl.get("ira_credit_pct"),
                ira_credit_amount_usd=ira_credits or None,
                eui_reduction_kbtu_sqft=eui_reduction,
                beps_compliance_contribution_pct=beps_contribution,
                mv_option=ecm_tpl.get("ipmvp_option"),
                estimated_duration_weeks=ecm_tpl.get("duration_weeks"),
            )
            recommendations.append(rec)

        # Sort by NPV descending (highest value first)
        recommendations.sort(key=lambda r: r.net_present_value_usd or 0, reverse=True)

        # Assign priority ranks
        for i, rec in enumerate(recommendations):
            rec.priority_rank = i + 1
            self.db.add(rec)

        await self.db.flush()
        return recommendations
