"""
Scope 1 & 2 Carbon Accounting Service
GHG Protocol-aligned emissions calculation using EPA eGRID subregional
emission factors. Covers all stationary combustion and purchased electricity.
"""
import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.carbon import CarbonRecord, EGridSubregion
from app.models.energy import EnergyRecord
from app.models.building import Building


# ── EPA eGRID 2022 EMISSION FACTORS (lb CO2e/MWh) ─────────────────────────────
# Source: EPA eGRID 2022, Table 9 — SRSO, RFCE, MROW, etc.
# Updated annually. Load from database in production.
EGRID_2022_DEFAULTS: dict[str, float] = {
    "RFCE": 600.1,    # RFC East (Mid-Atlantic, incl. Maryland)
    "RFCM": 890.5,    # RFC Michigan
    "RFCW": 847.2,    # RFC West
    "SRSO": 729.4,    # SERC South
    "MROW": 858.6,    # MRO West
    "MROE": 781.4,    # MRO East
    "SRMW": 1082.9,   # SERC Midwest
    "NWPP": 442.3,    # Northwest Power Pool
    "CAMX": 441.0,    # California
    "ERCT": 866.2,    # ERCOT (Texas)
    "NYCW": 525.8,    # New York City
    "NYUP": 186.6,    # Upstate NY
    "ISNE": 462.3,    # New England
    "US_AVG": 854.3,  # US average (fallback)
}

# ── GHG PROTOCOL COMBUSTION EMISSION FACTORS ──────────────────────────────────
# Source: EPA GHG Emission Factors Hub (2023), kg CO2e per unit
COMBUSTION_FACTORS = {
    "natural_gas": {
        "unit": "therm",
        "co2_kg": 5.302,
        "ch4_kg": 0.00026,
        "n2o_kg": 0.00005,
        "co2e_kg": 5.307,   # 100-yr GWP (AR5)
        "source": "EPA GHG Emission Factors Hub 2023",
    },
    "natural_gas_mcf": {
        "unit": "Mcf",
        "co2e_kg": 53.07,
    },
    "fuel_oil_no2": {
        "unit": "gallon",
        "co2_kg": 10.210,
        "ch4_kg": 0.00017,
        "n2o_kg": 0.00016,
        "co2e_kg": 10.227,
        "source": "EPA GHG Emission Factors Hub 2023",
    },
    "propane": {
        "unit": "gallon",
        "co2_kg": 5.734,
        "co2e_kg": 5.749,
        "source": "EPA GHG Emission Factors Hub 2023",
    },
    "diesel": {
        "unit": "gallon",
        "co2_kg": 10.180,
        "co2e_kg": 10.210,
        "source": "EPA GHG Emission Factors Hub 2023",
    },
}

# ── PURCHASED STEAM & CHILLED WATER ───────────────────────────────────────────
# Source: EPA GHG Reporting Program, 40 CFR Part 98
STEAM_CO2E_KG_PER_MLBS = 66.33    # National average, district steam
CHILLED_WATER_CO2E_KG_PER_TONHOUR = 0.1575  # Approximate, based on COP assumptions

# Conversion constant
LB_TO_KG = 0.453592
MT_PER_KG = 0.001


class CarbonAccountingService:
    """
    Scope 1 & 2 Carbon Accounting Service
    Calculates GHG emissions per GHG Protocol Corporate Standard.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_egrid_factor(self, subregion: str, year: int = 2022) -> float:
        """
        Retrieve eGRID emission factor for a subregion from database.
        Falls back to hardcoded 2022 defaults if database record not found.
        """
        result = await self.db.execute(
            select(EGridSubregion).where(
                EGridSubregion.subregion_code == subregion,
                EGridSubregion.egrid_year == year,
            )
        )
        record = result.scalar_one_or_none()
        if record:
            return record.co2e_lb_per_mwh

        # Fallback to hardcoded defaults
        return EGRID_2022_DEFAULTS.get(subregion, EGRID_2022_DEFAULTS["US_AVG"])

    def calculate_scope1(
        self,
        natural_gas_therms: float = 0.0,
        fuel_oil_gallons: float = 0.0,
        diesel_gallons: float = 0.0,
        propane_gallons: float = 0.0,
    ) -> dict:
        """
        Calculate Scope 1 direct emissions from stationary combustion.
        Returns breakdown by fuel type and total in metric tons CO2e.
        """
        factors = COMBUSTION_FACTORS

        # Natural gas
        ng_co2e_mtco2 = natural_gas_therms * factors["natural_gas"]["co2e_kg"] * MT_PER_KG

        # Fuel oil
        fo_co2e_mtco2 = fuel_oil_gallons * factors["fuel_oil_no2"]["co2e_kg"] * MT_PER_KG

        # Diesel (emergency generators)
        diesel_co2e_mtco2 = diesel_gallons * factors["diesel"]["co2e_kg"] * MT_PER_KG

        # Propane
        propane_co2e_mtco2 = propane_gallons * factors["propane"]["co2e_kg"] * MT_PER_KG

        total = ng_co2e_mtco2 + fo_co2e_mtco2 + diesel_co2e_mtco2 + propane_co2e_mtco2

        return {
            "natural_gas_mtco2e": ng_co2e_mtco2,
            "fuel_oil_mtco2e": fo_co2e_mtco2,
            "diesel_mtco2e": diesel_co2e_mtco2,
            "propane_mtco2e": propane_co2e_mtco2,
            "total_scope1_mtco2e": total,
            "methodology": "GHG Protocol Corporate Standard, Scope 1",
            "emission_factor_source": "EPA GHG Emission Factors Hub 2023",
            "inputs": {
                "natural_gas_therms": natural_gas_therms,
                "fuel_oil_gallons": fuel_oil_gallons,
                "diesel_gallons": diesel_gallons,
                "propane_gallons": propane_gallons,
            },
        }

    async def calculate_scope2_location(
        self,
        electricity_kwh: float,
        egrid_subregion: str,
        egrid_year: int = 2022,
        purchased_steam_mlbs: float = 0.0,
        purchased_chilled_water_tonhrs: float = 0.0,
    ) -> dict:
        """
        Calculate Scope 2 (location-based) emissions from purchased energy.
        Location-based = uses average grid emissions for the eGRID subregion.
        """
        ef_lb_per_mwh = await self.get_egrid_factor(egrid_subregion, egrid_year)
        ef_kg_per_kwh = ef_lb_per_mwh * LB_TO_KG / 1000.0   # lb/MWh → kg/kWh

        electricity_co2e_mtco2 = electricity_kwh * ef_kg_per_kwh * MT_PER_KG
        steam_co2e_mtco2 = purchased_steam_mlbs * STEAM_CO2E_KG_PER_MLBS * MT_PER_KG
        chilled_water_co2e_mtco2 = purchased_chilled_water_tonhrs * CHILLED_WATER_CO2E_KG_PER_TONHOUR * MT_PER_KG

        total = electricity_co2e_mtco2 + steam_co2e_mtco2 + chilled_water_co2e_mtco2

        return {
            "electricity_kwh": electricity_kwh,
            "electricity_co2e_mtco2": electricity_co2e_mtco2,
            "steam_mlbs": purchased_steam_mlbs,
            "steam_co2e_mtco2": steam_co2e_mtco2,
            "chilled_water_tonhrs": purchased_chilled_water_tonhrs,
            "chilled_water_co2e_mtco2": chilled_water_co2e_mtco2,
            "total_scope2_location_mtco2e": total,
            "egrid_subregion": egrid_subregion,
            "egrid_year": egrid_year,
            "egrid_ef_lb_per_mwh": ef_lb_per_mwh,
            "methodology": "GHG Protocol Corporate Standard, Scope 2 Location-Based",
            "ef_source": f"EPA eGRID {egrid_year} — Subregion {egrid_subregion}",
        }

    def calculate_scope2_market(
        self,
        electricity_kwh: float,
        rec_percentage: float = 0.0,
        supplier_ef_kg_per_kwh: Optional[float] = None,
        residual_mix_ef_kg_per_kwh: float = 0.00038,
    ) -> dict:
        """
        Calculate Scope 2 (market-based) emissions.
        Uses renewable energy certificates (RECs) and supplier-specific factors.
        """
        rec_kwh = electricity_kwh * (rec_percentage / 100.0)
        non_rec_kwh = electricity_kwh - rec_kwh

        # RECs = zero emissions for the covered portion
        ef = supplier_ef_kg_per_kwh or residual_mix_ef_kg_per_kwh
        market_co2e_mtco2 = non_rec_kwh * ef * MT_PER_KG

        return {
            "electricity_kwh": electricity_kwh,
            "rec_percentage": rec_percentage,
            "rec_kwh_covered": rec_kwh,
            "non_rec_kwh": non_rec_kwh,
            "supplier_ef_kg_per_kwh": ef,
            "total_scope2_market_mtco2e": market_co2e_mtco2,
            "methodology": "GHG Protocol Corporate Standard, Scope 2 Market-Based",
        }

    async def calculate_full_footprint(
        self,
        building_id: uuid.UUID,
        year: int,
        natural_gas_therms: float = 0.0,
        fuel_oil_gallons: float = 0.0,
        diesel_gallons: float = 0.0,
        electricity_kwh: float = 0.0,
        purchased_steam_mlbs: float = 0.0,
        purchased_chilled_water_tonhrs: float = 0.0,
        rec_percentage: float = 0.0,
    ) -> CarbonRecord:
        """
        Calculate full Scope 1 + 2 footprint and persist as CarbonRecord.
        """
        # Fetch building for eGRID subregion and floor area
        result = await self.db.execute(select(Building).where(Building.id == building_id))
        building = result.scalar_one()
        egrid_subregion = building.egrid_subregion or "US_AVG"

        # Calculate scopes
        scope1 = self.calculate_scope1(
            natural_gas_therms=natural_gas_therms,
            fuel_oil_gallons=fuel_oil_gallons,
            diesel_gallons=diesel_gallons,
        )
        scope2_loc = await self.calculate_scope2_location(
            electricity_kwh=electricity_kwh,
            egrid_subregion=egrid_subregion,
            purchased_steam_mlbs=purchased_steam_mlbs,
            purchased_chilled_water_tonhrs=purchased_chilled_water_tonhrs,
        )
        scope2_mkt = self.calculate_scope2_market(
            electricity_kwh=electricity_kwh,
            rec_percentage=rec_percentage,
        )

        total_location = scope1["total_scope1_mtco2e"] + scope2_loc["total_scope2_location_mtco2e"]
        total_market = scope1["total_scope1_mtco2e"] + scope2_mkt["total_scope2_market_mtco2e"]
        intensity = total_location / building.gross_floor_area_sqft * 1000 if building.gross_floor_area_sqft else None

        record = CarbonRecord(
            building_id=building_id,
            period_year=year,
            natural_gas_therms=natural_gas_therms,
            natural_gas_co2e_mtco2=scope1["natural_gas_mtco2e"],
            natural_gas_ef_used=COMBUSTION_FACTORS["natural_gas"]["co2e_kg"],
            fuel_oil_gallons=fuel_oil_gallons,
            fuel_oil_co2e_mtco2=scope1["fuel_oil_mtco2e"],
            diesel_gallons=diesel_gallons,
            diesel_co2e_mtco2=scope1["diesel_mtco2e"],
            total_scope1_co2e_mtco2=scope1["total_scope1_mtco2e"],
            electricity_kwh=electricity_kwh,
            egrid_subregion=egrid_subregion,
            egrid_ef_lb_per_mwh=scope2_loc["egrid_ef_lb_per_mwh"],
            egrid_year=2022,
            scope2_location_co2e_mtco2=scope2_loc["electricity_co2e_mtco2"],
            has_renewable_energy_credits=rec_percentage > 0,
            rec_percentage=rec_percentage,
            scope2_market_co2e_mtco2=scope2_mkt["total_scope2_market_mtco2e"],
            purchased_steam_mlbs=purchased_steam_mlbs,
            purchased_steam_co2e_mtco2=scope2_loc["steam_co2e_mtco2"],
            purchased_chilled_water_tonhrs=purchased_chilled_water_tonhrs,
            purchased_chilled_water_co2e_mtco2=scope2_loc["chilled_water_co2e_mtco2"],
            total_scope2_location_co2e_mtco2=scope2_loc["total_scope2_location_mtco2e"],
            total_scope2_market_co2e_mtco2=scope2_mkt["total_scope2_market_mtco2e"],
            total_co2e_mtco2_location=total_location,
            total_co2e_mtco2_market=total_market,
            carbon_intensity_kgco2e_sqft=intensity,
            methodology="GHG Protocol Corporate Standard (2015), Scopes 1 & 2",
            data_quality_tier="Tier 2",
            calculated_by="EcoGuard Carbon Engine v1.0",
        )

        self.db.add(record)
        await self.db.flush()
        return record

    def generate_carbon_report_data(self, record: CarbonRecord) -> dict:
        """
        Format a CarbonRecord for ESG report output (GRI 305 disclosure).
        """
        return {
            "gri_305_1_scope1": {
                "total_mtco2e": record.total_scope1_co2e_mtco2,
                "breakdown": {
                    "natural_gas_mtco2e": record.natural_gas_co2e_mtco2,
                    "fuel_oil_mtco2e": record.fuel_oil_co2e_mtco2,
                    "diesel_mtco2e": record.diesel_co2e_mtco2,
                },
                "biogenic_co2_mtco2": 0.0,
                "methodology": record.methodology,
            },
            "gri_305_2_scope2": {
                "location_based_mtco2e": record.total_scope2_location_co2e_mtco2,
                "market_based_mtco2e": record.total_scope2_market_co2e_mtco2,
                "purchased_electricity_kwh": record.electricity_kwh,
                "egrid_subregion": record.egrid_subregion,
                "egrid_emission_factor_lb_mwh": record.egrid_ef_lb_per_mwh,
            },
            "gri_305_4_intensity": {
                "ratio_kgco2e_per_sqft": record.carbon_intensity_kgco2e_sqft,
                "denominator": "square feet gross floor area",
            },
            "totals": {
                "scope1_plus_scope2_location_mtco2e": record.total_co2e_mtco2_location,
                "scope1_plus_scope2_market_mtco2e": record.total_co2e_mtco2_market,
            },
            "data_quality_tier": record.data_quality_tier,
            "reporting_year": record.period_year,
        }
