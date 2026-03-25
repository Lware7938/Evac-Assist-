"""
ESG Reporting Service
Generates GRI-aligned, SASB-compatible ESG reports with AI narrative
generation. Covers GRI 302 (Energy), GRI 305 (Emissions), SASB Real Estate.
"""
import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.models.risk import ESGReport
from app.models.building import Building
from app.models.carbon import CarbonRecord
from app.models.energy import EnergyRecord
from app.config import get_settings

settings = get_settings()


# ── GRI DISCLOSURE TEMPLATES ─────────────────────────────────────────────────

GRI_302_FIELDS = {
    "302-1": "Energy consumption within the organization",
    "302-2": "Energy consumption outside the organization",
    "302-3": "Energy intensity",
    "302-4": "Reduction of energy consumption",
    "302-5": "Reductions in energy requirements of products and services",
}

GRI_305_FIELDS = {
    "305-1": "Direct (Scope 1) GHG emissions",
    "305-2": "Energy indirect (Scope 2) GHG emissions",
    "305-3": "Other indirect (Scope 3) GHG emissions",
    "305-4": "GHG emissions intensity",
    "305-5": "Reduction of GHG emissions",
    "305-6": "Emissions of ozone-depleting substances",
    "305-7": "Nitrogen oxides, sulfur oxides, and other significant air emissions",
}

# SASB Real Estate (RE-010 through RE-320) — key metrics
SASB_REAL_ESTATE_METRICS = {
    "RE-410a.1": "Energy consumption data coverage as % of floor area",
    "RE-410a.2": "Total energy consumed, % grid electricity, % renewable",
    "RE-410a.3": "Like-for-like change in energy consumption",
    "RE-410a.4": "Percentage of eligible portfolio certified to ENERGY STAR",
    "RE-410b.1": "Discussion of long-term strategy for managing energy risks",
    "RE-130a.1": "GHG emissions, Scope 1 and Scope 2",
    "RE-130a.2": "Like-for-like change in GHG emissions",
    "RE-130a.3": "Percentage of eligible portfolio certified to LEED or equivalent",
}


class ESGReportingService:
    """
    ESG Reporting Service
    Compiles GRI/SASB-aligned ESG data packages and generates AI narratives.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def compile_gri_302_energy(
        self,
        building_id: uuid.UUID,
        year: int,
    ) -> dict:
        """
        Compile GRI 302 (Energy) disclosure data.
        """
        records_result = await self.db.execute(
            select(EnergyRecord).where(
                and_(
                    EnergyRecord.building_id == building_id,
                    EnergyRecord.interval_start >= datetime(year, 1, 1),
                    EnergyRecord.interval_end <= datetime(year + 1, 1, 1),
                )
            )
        )
        records = records_result.scalars().all()

        building_result = await self.db.execute(select(Building).where(Building.id == building_id))
        building = building_result.scalar_one()

        total_elec_kwh = sum(r.electricity_kwh or 0 for r in records)
        total_gas_therms = sum(r.natural_gas_therms or 0 for r in records)
        total_elec_gj = total_elec_kwh * 0.0036   # kWh → GJ
        total_gas_gj = total_gas_therms * 0.10551  # therms → GJ
        total_energy_gj = total_elec_gj + total_gas_gj

        intensity_gj_per_sqm = (
            total_energy_gj / (building.gross_floor_area_sqft * 0.0929)
            if building.gross_floor_area_sqft else None
        )  # GJ per m² (GRI standard unit)

        return {
            "disclosure": "GRI 302: Energy 2016",
            "reporting_year": year,
            "organization": building.organization or building.name,
            "302-1_energy_consumption_gj": {
                "total_gj": round(total_energy_gj, 2),
                "electricity_gj": round(total_elec_gj, 2),
                "natural_gas_gj": round(total_gas_gj, 2),
                "renewable_electricity_gj": 0.0,  # TODO: integrate REC tracking
                "non_renewable_gj": round(total_energy_gj, 2),
                "methodology": "Sum of utility bills and meter data for reporting period",
                "source": "EcoGuard energy data platform",
            },
            "302-3_energy_intensity": {
                "intensity_gj_per_sqm": round(intensity_gj_per_sqm, 4) if intensity_gj_per_sqm else None,
                "denominator": "square meter gross floor area",
                "types_of_energy": ["electricity", "natural_gas"],
            },
            "data_quality": {
                "coverage_pct": 100.0 if records else 0.0,
                "estimation_pct": sum(1 for r in records if r.is_estimated) / max(len(records), 1) * 100,
                "primary_data_pct": sum(1 for r in records if r.data_source.value in
                    ["green_button_connect", "bms_bacnet", "bms_modbus"]) / max(len(records), 1) * 100,
            },
        }

    async def compile_gri_305_emissions(
        self,
        building_id: uuid.UUID,
        year: int,
    ) -> dict:
        """
        Compile GRI 305 (Emissions) disclosure data from CarbonRecord.
        """
        carbon_result = await self.db.execute(
            select(CarbonRecord).where(
                and_(
                    CarbonRecord.building_id == building_id,
                    CarbonRecord.period_year == year,
                    CarbonRecord.period_month.is_(None),  # Annual records only
                )
            )
        )
        carbon_record = carbon_result.scalar_one_or_none()

        if not carbon_record:
            return {
                "disclosure": "GRI 305: Emissions 2016",
                "status": "No carbon record found for this period",
                "reporting_year": year,
            }

        building_result = await self.db.execute(select(Building).where(Building.id == building_id))
        building = building_result.scalar_one()
        sqm = building.gross_floor_area_sqft * 0.0929

        return {
            "disclosure": "GRI 305: Emissions 2016",
            "reporting_year": year,
            "ghg_protocol_alignment": "GHG Protocol Corporate Standard (2015)",
            "305-1_scope1": {
                "total_mtco2e": carbon_record.total_scope1_co2e_mtco2,
                "gases_included": ["CO2", "CH4", "N2O"],
                "biogenic_co2": 0.0,
                "methodology": "EPA GHG Emission Factors Hub 2023, stationary combustion",
                "breakdown": {
                    "natural_gas_mtco2e": carbon_record.natural_gas_co2e_mtco2,
                    "fuel_oil_mtco2e": carbon_record.fuel_oil_co2e_mtco2,
                    "diesel_generators_mtco2e": carbon_record.diesel_co2e_mtco2,
                },
            },
            "305-2_scope2": {
                "location_based_mtco2e": carbon_record.total_scope2_location_co2e_mtco2,
                "market_based_mtco2e": carbon_record.total_scope2_market_co2e_mtco2,
                "emission_factor_source": f"EPA eGRID {carbon_record.egrid_year} — {carbon_record.egrid_subregion}",
                "ef_lb_per_mwh": carbon_record.egrid_ef_lb_per_mwh,
                "recs_applied": carbon_record.has_renewable_energy_credits,
                "rec_percentage": carbon_record.rec_percentage,
            },
            "305-4_intensity": {
                "location_based_mtco2e_per_sqm": (
                    carbon_record.total_co2e_mtco2_location / sqm if sqm else None
                ),
                "denominator": "square meter gross floor area",
            },
            "305-5_reduction": {
                "reduction_mtco2e": None,  # Requires prior year comparison
                "initiatives": "See ECM Recommendation Report",
            },
        }

    async def compile_sasb_real_estate(
        self,
        building_id: uuid.UUID,
        year: int,
    ) -> dict:
        """
        Compile SASB Real Estate (RE-410) metrics.
        """
        gri_energy = await self.compile_gri_302_energy(building_id, year)
        gri_emissions = await self.compile_gri_305_emissions(building_id, year)
        building_result = await self.db.execute(select(Building).where(Building.id == building_id))
        building = building_result.scalar_one()

        energy_data = gri_energy.get("302-1_energy_consumption_gj", {})
        total_gj = energy_data.get("total_gj", 0)
        elec_gj = energy_data.get("electricity_gj", 0)
        elec_pct = elec_gj / total_gj * 100 if total_gj else 0

        return {
            "framework": "SASB Real Estate Sector Standard (2018)",
            "reporting_year": year,
            "RE-410a.1_energy_coverage": {
                "coverage_pct": gri_energy["data_quality"]["coverage_pct"],
                "covered_sqft": building.gross_floor_area_sqft,
            },
            "RE-410a.2_energy_consumption": {
                "total_energy_gj": total_gj,
                "grid_electricity_pct": round(elec_pct, 1),
                "renewable_pct": 0.0,  # TODO: integrate REC/PPA tracking
            },
            "RE-130a.1_ghg_emissions": {
                "scope1_mtco2e": gri_emissions.get("305-1_scope1", {}).get("total_mtco2e"),
                "scope2_location_mtco2e": gri_emissions.get("305-2_scope2", {}).get("location_based_mtco2e"),
                "scope2_market_mtco2e": gri_emissions.get("305-2_scope2", {}).get("market_based_mtco2e"),
            },
            "RE-410a.4_energy_star_pct": (
                100.0 if building.energy_star_score and building.energy_star_score >= 75 else 0.0
            ),
        }

    async def generate_esg_report(
        self,
        building_id: uuid.UUID,
        organization_name: str,
        year: int,
        report_type: str = "full",
        include_ai_narrative: bool = True,
    ) -> ESGReport:
        """
        Generate a full ESG report and persist to database.
        """
        gri_energy = await self.compile_gri_302_energy(building_id, year)
        gri_emissions = await self.compile_gri_305_emissions(building_id, year)
        sasb = await self.compile_sasb_real_estate(building_id, year)

        building_result = await self.db.execute(select(Building).where(Building.id == building_id))
        building = building_result.scalar_one()

        scope1 = gri_emissions.get("305-1_scope1", {}).get("total_mtco2e", 0)
        scope2_loc = gri_emissions.get("305-2_scope2", {}).get("location_based_mtco2e", 0)
        scope2_mkt = gri_emissions.get("305-2_scope2", {}).get("market_based_mtco2e", 0)

        # Generate AI narrative if configured
        environmental_narrative = None
        if include_ai_narrative and settings.ANTHROPIC_API_KEY:
            environmental_narrative = await self._generate_ai_narrative(
                building, year, scope1, scope2_loc, gri_energy
            )

        report = ESGReport(
            building_id=building_id,
            organization_name=organization_name,
            reporting_year=year,
            report_type=report_type,
            gri_standards_version="GRI Standards 2021",
            gri_302_energy=gri_energy,
            gri_305_emissions=gri_emissions,
            gri_disclosure_index=self._build_disclosure_index(gri_energy, gri_emissions),
            sasb_energy_consumption=sasb.get("RE-410a.2_energy_consumption"),
            sasb_ghg_emissions=sasb.get("RE-130a.1_ghg_emissions"),
            sasb_green_certified_pct=sasb.get("RE-410a.4_energy_star_pct"),
            total_scope1_mtco2e=scope1,
            total_scope2_location_mtco2e=scope2_loc,
            total_scope2_market_mtco2e=scope2_mkt,
            total_energy_kwh=gri_energy.get("302-1_energy_consumption_gj", {}).get("total_gj", 0) / 0.0036,
            energy_star_score=building.energy_star_score,
            environmental_narrative=environmental_narrative,
            status="draft",
        )

        self.db.add(report)
        await self.db.flush()
        return report

    def _build_disclosure_index(self, gri_energy: dict, gri_emissions: dict) -> list[dict]:
        """Build GRI Content Index table."""
        return [
            {
                "disclosure": "302-1",
                "title": GRI_302_FIELDS["302-1"],
                "status": "reported" if gri_energy.get("302-1_energy_consumption_gj") else "omitted",
                "page_reference": "Section 3 — Energy",
            },
            {
                "disclosure": "302-3",
                "title": GRI_302_FIELDS["302-3"],
                "status": "reported" if gri_energy.get("302-3_energy_intensity") else "omitted",
                "page_reference": "Section 3 — Energy",
            },
            {
                "disclosure": "305-1",
                "title": GRI_305_FIELDS["305-1"],
                "status": "reported" if gri_emissions.get("305-1_scope1") else "omitted",
                "page_reference": "Section 4 — Emissions",
            },
            {
                "disclosure": "305-2",
                "title": GRI_305_FIELDS["305-2"],
                "status": "reported" if gri_emissions.get("305-2_scope2") else "omitted",
                "page_reference": "Section 4 — Emissions",
            },
            {
                "disclosure": "305-4",
                "title": GRI_305_FIELDS["305-4"],
                "status": "reported" if gri_emissions.get("305-4_intensity") else "omitted",
                "page_reference": "Section 4 — Emissions",
            },
        ]

    async def _generate_ai_narrative(
        self,
        building: Building,
        year: int,
        scope1_mtco2e: float,
        scope2_mtco2e: float,
        energy_data: dict,
    ) -> str:
        """
        Generate ESG environmental narrative using Claude AI.
        """
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
            total_gj = energy_data.get("302-1_energy_consumption_gj", {}).get("total_gj", 0)
            prompt = (
                f"Write a professional 3-paragraph environmental performance narrative for a {year} ESG report. "
                f"Building: {building.name}, Type: {building.building_type.value}, "
                f"Location: {building.city}, {building.state}. "
                f"Total energy: {total_gj:.0f} GJ. Scope 1 emissions: {scope1_mtco2e:.1f} mtCO2e. "
                f"Scope 2 emissions: {scope2_mtco2e:.1f} mtCO2e. "
                f"Follow GRI Standards 2021 narrative style. Be specific, factual, and forward-looking. "
                f"Do not use filler phrases. Include reference to GHG Protocol methodology."
            )
            response = client.messages.create(
                model=settings.AI_MODEL,
                max_tokens=600,
                messages=[{"role": "user", "content": prompt}],
            )
            return response.content[0].text
        except Exception:
            return (
                f"During {year}, {building.name} consumed {total_gj:.0f} GJ of energy, "
                f"resulting in {scope1_mtco2e:.1f} metric tons CO2e of Scope 1 emissions and "
                f"{scope2_mtco2e:.1f} metric tons CO2e of Scope 2 (location-based) emissions. "
                f"All emissions are calculated in accordance with the GHG Protocol Corporate Standard."
            )
