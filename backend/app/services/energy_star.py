"""
ENERGY STAR Portfolio Manager Integration Service
Implements the Portfolio Manager Web Services API for benchmarking,
score retrieval, and data submission.

API Docs: https://portfoliomanager.energystar.gov/pm/glossary
"""
import base64
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Optional
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.config import get_settings
from app.models.building import Building

settings = get_settings()


# ENERGY STAR property type codes (Portfolio Manager nomenclature)
ENERGYSTAR_PROPERTY_TYPES = {
    "office": "Office",
    "retail": "Retail Store",
    "multifamily": "Multifamily Housing",
    "hotel": "Hotel",
    "warehouse": "Warehouse",
    "data_center": "Data Center",
    "hospital": "Hospital (General Medical & Surgical)",
    "school": "K-12 School",
    "mixed_use": "Mixed Use Property",
}

# ENERGY STAR meter type codes
METER_TYPES = {
    "electricity_grid": "Electric",
    "natural_gas": "Natural Gas",
    "fuel_oil_2": "Fuel Oil (No. 2)",
    "steam": "District Steam",
    "chilled_water": "District Chilled Water",
    "solar": "Electric - Solar",
}


class EnergyStarService:
    """
    ENERGY STAR Portfolio Manager Web Services API client.

    Authentication: HTTP Basic Auth with Portfolio Manager credentials.
    All API calls use XML (REST+XML pattern).
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.base_url = settings.ENERGY_STAR_API_URL
        self._auth_header = self._build_auth_header()

    def _build_auth_header(self) -> str:
        """Build HTTP Basic Auth header from configured credentials."""
        if not settings.ENERGY_STAR_USERNAME or not settings.ENERGY_STAR_PASSWORD:
            return ""
        credentials = f"{settings.ENERGY_STAR_USERNAME}:{settings.ENERGY_STAR_PASSWORD}"
        encoded = base64.b64encode(credentials.encode()).decode()
        return f"Basic {encoded}"

    def _get_headers(self) -> dict:
        return {
            "Authorization": self._auth_header,
            "Content-Type": "application/xml",
            "Accept": "application/xml",
            "PM-Metrics": "score,eui,percentileRank",  # Request extended metrics
        }

    async def get_property(self, pm_property_id: str) -> dict:
        """
        Retrieve property details from Portfolio Manager.
        GET /property/{propertyId}
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(
                f"{self.base_url}/property/{pm_property_id}",
                headers=self._get_headers(),
            )
            resp.raise_for_status()
            return self._parse_property_xml(resp.text)

    async def get_energy_star_score(self, pm_property_id: str, year: int, month: int = 12) -> dict:
        """
        Retrieve the ENERGY STAR score for a specific time period.
        GET /property/{propertyId}/metrics?year={year}&month={month}&measurementSystem=EPA
        """
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(
                f"{self.base_url}/property/{pm_property_id}/metrics",
                headers=self._get_headers(),
                params={
                    "year": year,
                    "month": month,
                    "measurementSystem": "EPA",
                },
            )
            resp.raise_for_status()
            return self._parse_metrics_xml(resp.text)

    async def create_property(self, building: Building) -> str:
        """
        Create a new property in Portfolio Manager.
        POST /property/
        Returns the new Portfolio Manager property ID.
        """
        property_type = ENERGYSTAR_PROPERTY_TYPES.get(
            building.building_type.value, "Office"
        )
        xml_payload = f"""<?xml version="1.0" encoding="UTF-8"?>
<property>
    <name>{building.name}</name>
    <primaryFunction>{property_type}</primaryFunction>
    <yearBuilt>{building.year_built or 2000}</yearBuilt>
    <constructionStatus>Existing Building</constructionStatus>
    <federalOwned>N</federalOwned>
    <isFederalProperty>N</isFederalProperty>
    <address>
        <address1>{building.address}</address1>
        <city>{building.city}</city>
        <state>{building.state}</state>
        <postalCode>{building.zip_code}</postalCode>
        <country>US</country>
    </address>
    <grossFloorArea>
        <value>{int(building.gross_floor_area_sqft)}</value>
        <units>Square Feet</units>
        <temporary>N</temporary>
    </grossFloorArea>
    <occupancyPercentage>100</occupancyPercentage>
</property>"""

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{self.base_url}/property/",
                headers=self._get_headers(),
                content=xml_payload.encode("utf-8"),
            )
            resp.raise_for_status()

        # Extract property ID from Location header
        location = resp.headers.get("Location", "")
        pm_property_id = location.rstrip("/").split("/")[-1]
        return pm_property_id

    async def add_meter(
        self,
        pm_property_id: str,
        meter_type: str,
        name: str,
        in_use: bool = True,
    ) -> str:
        """
        Add an energy meter to a Portfolio Manager property.
        POST /property/{propertyId}/meter
        Returns meter ID.
        """
        pm_meter_type = METER_TYPES.get(meter_type, "Electric")
        xml_payload = f"""<?xml version="1.0" encoding="UTF-8"?>
<meter>
    <type>{pm_meter_type}</type>
    <name>{name}</name>
    <metered>Yes</metered>
    <inUse>{str(in_use).lower()}</inUse>
    <firstBillDate>{datetime.utcnow().strftime('%Y-%m-%d')}</firstBillDate>
</meter>"""

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{self.base_url}/property/{pm_property_id}/meter",
                headers=self._get_headers(),
                content=xml_payload.encode("utf-8"),
            )
            resp.raise_for_status()

        location = resp.headers.get("Location", "")
        return location.rstrip("/").split("/")[-1]

    async def upload_meter_consumption(
        self,
        pm_meter_id: str,
        consumption_list: list[dict],
    ) -> bool:
        """
        Upload meter consumption data to Portfolio Manager.
        POST /meter/{meterId}/consumptionData

        consumption_list: [{start_date, end_date, usage, cost, estimation_applied}]
        """
        entries_xml = ""
        for entry in consumption_list:
            estimated = "true" if entry.get("estimation_applied") else "false"
            entries_xml += f"""
    <meterConsumption estimatedValue="{estimated}">
        <startDate>{entry['start_date']}</startDate>
        <endDate>{entry['end_date']}</endDate>
        <usage>{entry['usage']}</usage>
        <cost>{entry.get('cost', '')}</cost>
    </meterConsumption>"""

        xml_payload = f"""<?xml version="1.0" encoding="UTF-8"?>
<meterData>
    <meterConsumption>{entries_xml}
    </meterConsumption>
</meterData>"""

        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{self.base_url}/meter/{pm_meter_id}/consumptionData",
                headers=self._get_headers(),
                content=xml_payload.encode("utf-8"),
            )
            resp.raise_for_status()
        return True

    async def sync_building_score(self, building_id: str, db: AsyncSession) -> dict:
        """
        Full sync: fetch ENERGY STAR score and update the Building record.
        Used for scheduled daily refresh.
        """
        result = await db.execute(select(Building).where(Building.id == building_id))
        building = result.scalar_one_or_none()
        if not building or not building.energy_star_property_id:
            return {"status": "skipped", "reason": "No ENERGY STAR property linked"}

        year = datetime.utcnow().year
        metrics = await self.get_energy_star_score(building.energy_star_property_id, year)

        if metrics.get("score"):
            building.energy_star_score = metrics["score"]
            building.energy_star_score_updated = datetime.utcnow()
            await db.flush()

        return {
            "status": "success",
            "building_id": str(building_id),
            "energy_star_score": metrics.get("score"),
            "site_eui": metrics.get("site_eui"),
            "source_eui": metrics.get("source_eui"),
            "percentile_rank": metrics.get("percentile_rank"),
            "synced_at": datetime.utcnow().isoformat(),
        }

    async def get_benchmarking_comparison(
        self, pm_property_id: str, year: int
    ) -> dict:
        """
        Retrieve full benchmarking comparison data including national median.
        """
        metrics = await self.get_energy_star_score(pm_property_id, year)

        # Build comparison object matching EcoGuard's data structures
        score = metrics.get("score")
        site_eui = metrics.get("site_eui")

        rating_label = "N/A"
        if score:
            if score >= 75:
                rating_label = "ENERGY STAR Certified (≥75)"
            elif score >= 50:
                rating_label = "Above Average"
            elif score >= 25:
                rating_label = "Below Average"
            else:
                rating_label = "Poor Performer"

        return {
            "pm_property_id": pm_property_id,
            "reporting_year": year,
            "energy_star_score": score,
            "site_eui_kbtu_sqft": site_eui,
            "source_eui_kbtu_sqft": metrics.get("source_eui"),
            "national_median_site_eui": metrics.get("national_median_eui"),
            "percentile_rank": metrics.get("percentile_rank"),
            "rating_label": rating_label,
            "eligible_for_certification": score >= 75 if score else False,
            "retrieved_at": datetime.utcnow().isoformat(),
        }

    # ── XML PARSING HELPERS ────────────────────────────────────────────────

    def _parse_property_xml(self, xml_text: str) -> dict:
        """Parse Portfolio Manager property XML response."""
        root = ET.fromstring(xml_text)
        return {
            "name": self._find_text(root, "name"),
            "primary_function": self._find_text(root, "primaryFunction"),
            "year_built": self._find_text(root, "yearBuilt"),
            "gfa_sqft": self._find_text(root, ".//value"),
        }

    def _parse_metrics_xml(self, xml_text: str) -> dict:
        """Parse Portfolio Manager metrics XML response."""
        try:
            root = ET.fromstring(xml_text)
            return {
                "score": self._safe_int(self._find_text(root, ".//score")),
                "site_eui": self._safe_float(self._find_text(root, ".//siteEUI")),
                "source_eui": self._safe_float(self._find_text(root, ".//sourceEUI")),
                "percentile_rank": self._safe_float(self._find_text(root, ".//percentileRank")),
                "national_median_eui": self._safe_float(self._find_text(root, ".//nationalMedianSiteEUI")),
            }
        except ET.ParseError:
            return {}

    def _find_text(self, root, path: str) -> Optional[str]:
        el = root.find(path)
        return el.text if el is not None else None

    def _safe_int(self, val: Optional[str]) -> Optional[int]:
        try:
            return int(val) if val else None
        except (ValueError, TypeError):
            return None

    def _safe_float(self, val: Optional[str]) -> Optional[float]:
        try:
            return float(val) if val else None
        except (ValueError, TypeError):
            return None
