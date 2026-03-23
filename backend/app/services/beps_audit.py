"""
BEPS Audit Service
Implements ASHRAE Level 1/2/3 audit workflow with ECM recommendations
and integration with ENERGY STAR Portfolio Manager for benchmarking.
"""
import csv
import io
import json
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from typing import Optional
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.audit import AuditReport, AuditLevel, AuditStatus, ASHRAETemplate
from app.models.energy import EnergyRecord, DataSource, DataFreshnessCategory
from app.models.building import Building
from app.config import get_settings

settings = get_settings()


# ── ASHRAE LEVEL TEMPLATES ─────────────────────────────────────────────────────

ASHRAE_TEMPLATES = {
    AuditLevel.LEVEL_1: {
        "name": "ASHRAE Level 1 — Walk-Through Analysis",
        "version": "ASHRAE Standard 211-2018",
        "required_measurements": [
            "gross_floor_area_sqft",
            "year_built",
            "building_type",
            "utility_bills_12_months",
            "annual_energy_cost",
        ],
        "checklist_items": [
            {"id": "L1-001", "category": "Building Envelope", "item": "Observe visible wall/roof/window condition", "required": True},
            {"id": "L1-002", "category": "Building Envelope", "item": "Note window-to-wall ratio estimate", "required": True},
            {"id": "L1-003", "category": "HVAC", "item": "Identify primary HVAC system types", "required": True},
            {"id": "L1-004", "category": "HVAC", "item": "Note approximate equipment age and condition", "required": True},
            {"id": "L1-005", "category": "HVAC", "item": "Identify thermostat/control system type", "required": False},
            {"id": "L1-006", "category": "Lighting", "item": "Identify primary lighting technology (LED/fluorescent/HID)", "required": True},
            {"id": "L1-007", "category": "Lighting", "item": "Note presence of occupancy/daylight controls", "required": True},
            {"id": "L1-008", "category": "Plug Loads", "item": "Observe major plug load categories", "required": False},
            {"id": "L1-009", "category": "Domestic Hot Water", "item": "Identify DHW system type and fuel", "required": True},
            {"id": "L1-010", "category": "Energy Metering", "item": "Identify available submetering", "required": False},
        ],
        "eui_benchmarks_kbtu_sqft": {  # CBECS 2018 medians
            "office": 83.0,
            "retail": 61.0,
            "hotel": 106.0,
            "school": 60.0,
            "hospital": 250.0,
            "multifamily": 57.0,
            "warehouse": 25.0,
            "data_center": 450.0,
        },
        "deliverables": [
            "List of low-cost/no-cost ECMs",
            "Estimate of potential annual energy savings",
            "Preliminary identification of major ECMs for Level 2",
        ],
    },
    AuditLevel.LEVEL_2: {
        "name": "ASHRAE Level 2 — Energy Survey and Analysis",
        "version": "ASHRAE Standard 211-2018",
        "required_measurements": [
            "utility_bills_24_months",
            "end_use_breakdown",
            "hvac_equipment_inventory",
            "lighting_inventory",
            "building_envelope_thermal_properties",
            "occupancy_schedules",
        ],
        "checklist_items": [
            {"id": "L2-001", "category": "Energy Analysis", "item": "Collect 24 months interval meter data", "required": True},
            {"id": "L2-002", "category": "Energy Analysis", "item": "Perform energy balance/accounting analysis", "required": True},
            {"id": "L2-003", "category": "HVAC", "item": "Complete HVAC equipment inventory (make, model, age, efficiency)", "required": True},
            {"id": "L2-004", "category": "HVAC", "item": "Document controls sequences of operation", "required": True},
            {"id": "L2-005", "category": "HVAC", "item": "Measure/record supply air temperatures and quantities", "required": True},
            {"id": "L2-006", "category": "Lighting", "item": "Complete fixture-by-fixture lighting inventory", "required": True},
            {"id": "L2-007", "category": "Lighting", "item": "Document lighting controls and schedules", "required": True},
            {"id": "L2-008", "category": "Envelope", "item": "Measure or estimate R-values for walls/roof", "required": True},
            {"id": "L2-009", "category": "Envelope", "item": "Document window U-factor and SHGC", "required": True},
            {"id": "L2-010", "category": "Plug Loads", "item": "Inventory major plug load equipment with nameplate data", "required": True},
            {"id": "L2-011", "category": "Domestic Hot Water", "item": "Document DHW system capacity and efficiency", "required": True},
            {"id": "L2-012", "category": "Renewable Energy", "item": "Assess feasibility of on-site renewables", "required": False},
        ],
        "deliverables": [
            "Detailed energy cost savings analysis for each ECM",
            "Implementation costs and simple payback calculations",
            "Prioritized ECM list with ROI analysis",
            "ENERGY STAR score and benchmarking",
        ],
    },
    AuditLevel.LEVEL_3: {
        "name": "ASHRAE Level 3 — Detailed Analysis of Capital-Intensive Modifications",
        "version": "ASHRAE Standard 211-2018",
        "required_measurements": [
            "calibrated_energy_model",
            "measured_end_use_data",
            "peak_demand_data",
            "weather_normalized_baseline",
        ],
        "checklist_items": [
            {"id": "L3-001", "category": "Energy Modeling", "item": "Develop calibrated whole-building energy model", "required": True},
            {"id": "L3-002", "category": "Energy Modeling", "item": "Validate model within ASHRAE 14-2014 accuracy criteria", "required": True},
            {"id": "L3-003", "category": "Energy Modeling", "item": "Run parametric ECM simulations for each measure", "required": True},
            {"id": "L3-004", "category": "Financial", "item": "Develop investment-grade financial analysis (NPV, IRR)", "required": True},
            {"id": "L3-005", "category": "Financial", "item": "Identify and quantify all available incentives/rebates", "required": True},
            {"id": "L3-006", "category": "M&V", "item": "Develop IPMVP-aligned M&V plan for each major ECM", "required": True},
            {"id": "L3-007", "category": "Risk", "item": "Document performance guarantee parameters if applicable", "required": False},
        ],
        "deliverables": [
            "Investment-grade energy analysis",
            "Calibrated energy model files",
            "IPMVP Measurement & Verification plan",
            "Financing options analysis",
        ],
    },
}


class BEPSAuditService:
    """
    BEPS Audit Service
    Manages the full lifecycle of ASHRAE Level 1/2/3 energy audits.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_audit(
        self,
        building_id: uuid.UUID,
        audit_level: AuditLevel,
        auditor_name: Optional[str] = None,
        auditor_certification: Optional[str] = None,
    ) -> AuditReport:
        """Initialize a new audit with the appropriate ASHRAE template."""
        template = ASHRAE_TEMPLATES[audit_level]

        # Generate a report number
        report_number = f"EG-{datetime.utcnow().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"

        audit = AuditReport(
            building_id=building_id,
            audit_level=audit_level,
            status=AuditStatus.IN_PROGRESS,
            report_number=report_number,
            auditor_name=auditor_name,
            auditor_certification=auditor_certification,
            audit_date=datetime.utcnow(),
            level_1_data={
                "template": template["name"],
                "version": template["version"],
                "checklist": {item["id"]: False for item in template["checklist_items"]},
                "completed_items": 0,
                "total_items": len(template["checklist_items"]),
            },
        )

        self.db.add(audit)
        await self.db.flush()
        return audit

    def get_template(self, audit_level: AuditLevel) -> dict:
        """Return the ASHRAE template definition for a given level."""
        return ASHRAE_TEMPLATES[audit_level]

    def calculate_eui(
        self,
        annual_electricity_kwh: float,
        annual_natural_gas_therms: float,
        gross_floor_area_sqft: float,
        annual_fuel_oil_gallons: float = 0.0,
        annual_steam_mlbs: float = 0.0,
    ) -> float:
        """
        Calculate Energy Use Intensity (EUI) in kBtu/sqft/year.
        Converts all fuel types to kBtu.
        """
        electricity_kbtu = annual_electricity_kwh * 3.412          # 1 kWh = 3.412 kBtu
        natural_gas_kbtu = annual_natural_gas_therms * 100.0       # 1 therm = 100 kBtu
        fuel_oil_kbtu = annual_fuel_oil_gallons * 139.0            # #2 fuel oil ≈ 139 kBtu/gal
        steam_kbtu = annual_steam_mlbs * 1000.0 * 1.194            # Approx. enthalpy of steam

        total_kbtu = electricity_kbtu + natural_gas_kbtu + fuel_oil_kbtu + steam_kbtu
        return total_kbtu / gross_floor_area_sqft if gross_floor_area_sqft > 0 else 0.0

    def get_benchmark_eui(self, building_type: str, audit_level: AuditLevel = AuditLevel.LEVEL_1) -> Optional[float]:
        """Return CBECS median EUI benchmark for the building type."""
        benchmarks = ASHRAE_TEMPLATES[audit_level]["eui_benchmarks_kbtu_sqft"]
        return benchmarks.get(building_type.lower())

    def assess_beps_compliance(
        self,
        actual_eui: float,
        target_eui: float,
        gross_floor_area_sqft: float,
        energy_cost_per_kbtu: float = 0.015,
    ) -> dict:
        """
        Assess BEPS compliance and estimate gap/remediation cost.
        Returns structured compliance assessment.
        """
        gap_kbtu_sqft = max(0.0, actual_eui - target_eui)
        annual_gap_kbtu = gap_kbtu_sqft * gross_floor_area_sqft
        is_compliant = gap_kbtu_sqft <= 0.0

        # Rough cost estimate: energy cost × gap × marginal efficiency premium
        remediation_cost_estimate = annual_gap_kbtu * energy_cost_per_kbtu * 10 if not is_compliant else 0.0

        return {
            "is_compliant": is_compliant,
            "actual_eui": actual_eui,
            "target_eui": target_eui,
            "gap_kbtu_sqft": gap_kbtu_sqft,
            "gap_percentage": (gap_kbtu_sqft / target_eui * 100) if target_eui > 0 else 0,
            "annual_gap_kbtu": annual_gap_kbtu,
            "estimated_remediation_cost_usd": remediation_cost_estimate,
            "compliance_note": (
                f"Building exceeds BEPS target EUI by {gap_kbtu_sqft:.1f} kBtu/sqft/yr. "
                f"Requires {gap_kbtu_sqft / actual_eui * 100:.1f}% energy reduction."
                if not is_compliant
                else "Building meets BEPS target EUI requirements."
            ),
        }

    async def parse_green_button_csv(
        self,
        building_id: uuid.UUID,
        csv_content: str,
        source_file_name: str,
    ) -> list[EnergyRecord]:
        """
        Parse Green Button CSV format (NAESB ESPI standard).
        Returns list of EnergyRecord objects ready for database insertion.
        """
        import hashlib
        records = []
        file_hash = hashlib.sha256(csv_content.encode()).hexdigest()

        reader = csv.DictReader(io.StringIO(csv_content))
        for row in reader:
            try:
                # Standard Green Button CSV columns: start, duration, value, unit
                start_ts = datetime.fromisoformat(row.get("start", row.get("Date/Time", "")))
                duration_min = int(row.get("duration", 60))
                end_ts = start_ts + timedelta(minutes=duration_min)
                kwh_value = float(row.get("value", row.get("Consumption (kWh)", 0)))

                age_seconds = (datetime.utcnow() - start_ts).total_seconds()
                if age_seconds < 300:
                    freshness = DataFreshnessCategory.LIVE
                elif age_seconds < 86400:
                    freshness = DataFreshnessCategory.CACHED
                else:
                    freshness = DataFreshnessCategory.ESTIMATED

                record = EnergyRecord(
                    building_id=building_id,
                    interval_start=start_ts,
                    interval_end=end_ts,
                    interval_duration_minutes=duration_min,
                    electricity_kwh=kwh_value,
                    data_source=DataSource.GREEN_BUTTON_CSV,
                    source_api_name="Green Button CSV (NAESB ESPI)",
                    source_file_name=source_file_name,
                    source_file_hash=file_hash,
                    fetched_at=datetime.utcnow(),
                    freshness_category=freshness,
                    confidence_score=0.95,   # CSV uploads are high confidence
                    data_quality_score=90.0,
                    transformation_log=[
                        {
                            "step": "csv_parse",
                            "timestamp": datetime.utcnow().isoformat(),
                            "columns_mapped": list(row.keys()),
                        }
                    ],
                    raw_data_snapshot=dict(row),
                )
                records.append(record)
            except (ValueError, KeyError):
                continue  # Skip malformed rows

        return records

    async def parse_green_button_xml(
        self,
        building_id: uuid.UUID,
        xml_content: str,
        source_file_name: str,
    ) -> list[EnergyRecord]:
        """
        Parse Green Button XML (ESPI Atom feed) format.
        Used with Green Button Connect my data API responses.
        """
        import hashlib
        records = []
        file_hash = hashlib.sha256(xml_content.encode()).hexdigest()

        try:
            root = ET.fromstring(xml_content)
            ns = {
                "atom": "http://www.w3.org/2005/Atom",
                "espi": "http://naesb.org/espi",
            }

            for entry in root.findall("atom:entry", ns):
                usage_points = entry.findall(".//espi:IntervalReading", ns)
                for reading in usage_points:
                    try:
                        time_period = reading.find("espi:timePeriod", ns)
                        start_epoch = int(time_period.find("espi:start", ns).text)
                        duration_sec = int(time_period.find("espi:duration", ns).text)
                        value_raw = int(reading.find("espi:value", ns).text)

                        # ESPI power of ten (multiplier)
                        power_of_ten = int(reading.find(".//espi:powerOfTenMultiplier", ns).text or 0)
                        value_wh = value_raw * (10 ** power_of_ten)
                        value_kwh = value_wh / 1000.0

                        start_ts = datetime.utcfromtimestamp(start_epoch)
                        end_ts = start_ts + timedelta(seconds=duration_sec)

                        record = EnergyRecord(
                            building_id=building_id,
                            interval_start=start_ts,
                            interval_end=end_ts,
                            interval_duration_minutes=duration_sec // 60,
                            electricity_kwh=value_kwh,
                            data_source=DataSource.GREEN_BUTTON_CONNECT,
                            source_api_name="Green Button Connect — ESPI Atom Feed",
                            source_file_name=source_file_name,
                            source_file_hash=file_hash,
                            fetched_at=datetime.utcnow(),
                            freshness_category=DataFreshnessCategory.LIVE,
                            confidence_score=0.99,
                            data_quality_score=98.0,
                            transformation_log=[
                                {
                                    "step": "espi_xml_parse",
                                    "timestamp": datetime.utcnow().isoformat(),
                                    "power_of_ten": power_of_ten,
                                    "raw_value_wh": value_wh,
                                }
                            ],
                        )
                        records.append(record)
                    except (AttributeError, ValueError, TypeError):
                        continue
        except ET.ParseError:
            raise ValueError("Invalid Green Button XML format")

        return records

    async def generate_audit_summary(self, audit_id: uuid.UUID) -> dict:
        """Compile full audit summary with all metrics and ECM list."""
        result = await self.db.execute(select(AuditReport).where(AuditReport.id == audit_id))
        audit = result.scalar_one_or_none()
        if not audit:
            raise ValueError(f"Audit {audit_id} not found")

        building_result = await self.db.execute(select(Building).where(Building.id == audit.building_id))
        building = building_result.scalar_one()

        eui = None
        if all([audit.annual_electricity_kwh, audit.annual_natural_gas_therms]):
            eui = self.calculate_eui(
                audit.annual_electricity_kwh,
                audit.annual_natural_gas_therms,
                building.gross_floor_area_sqft,
                audit.annual_fuel_oil_gallons or 0,
            )

        benchmark_eui = self.get_benchmark_eui(building.building_type.value, audit.audit_level)
        beps_assessment = None
        if eui and building.beps_target_eui:
            beps_assessment = self.assess_beps_compliance(
                eui, building.beps_target_eui, building.gross_floor_area_sqft
            )

        return {
            "audit_id": str(audit.id),
            "report_number": audit.report_number,
            "audit_level": audit.audit_level.value,
            "status": audit.status.value,
            "building": {
                "name": building.name,
                "type": building.building_type.value,
                "gfa_sqft": building.gross_floor_area_sqft,
                "address": building.address,
            },
            "energy_metrics": {
                "eui_kbtu_sqft": eui,
                "benchmark_eui_kbtu_sqft": benchmark_eui,
                "percent_above_benchmark": (
                    (eui - benchmark_eui) / benchmark_eui * 100 if eui and benchmark_eui else None
                ),
                "annual_energy_cost_usd": audit.total_annual_energy_cost,
                "energy_star_score": audit.energy_star_score_at_audit,
            },
            "beps_assessment": beps_assessment,
            "audit_completeness": audit.level_1_data.get("completed_items", 0) /
                                  max(audit.level_1_data.get("total_items", 1), 1) * 100,
        }
