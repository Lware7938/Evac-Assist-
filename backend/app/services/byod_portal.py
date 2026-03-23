"""
BYOD (Bring Your Own Data) Portal Service
Guided upload wizard for utility bills with auto-mapping,
schema validation, and progress tracking.
"""
import hashlib
import io
import json
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.energy import UtilityBillUpload, EnergyRecord, DataSource, DataFreshnessCategory
from app.models.building import Building
from app.config import get_settings

settings = get_settings()


# ── COMMON UTILITY BILL FORMATS ────────────────────────────────────────────────

KNOWN_FORMATS = {
    "bge_csv": {
        "name": "BGE (Baltimore Gas & Electric) CSV",
        "detect_pattern": ["bge", "baltimore gas"],
        "column_map": {
            "Service Start Date": "start_date",
            "Service End Date": "end_date",
            "kWh": "electricity_kwh",
            "Amount": "cost_usd",
            "Therms": "natural_gas_therms",
        },
    },
    "pepco_csv": {
        "name": "Pepco CSV",
        "detect_pattern": ["pepco", "potomac electric"],
        "column_map": {
            "Billing Period Start": "start_date",
            "Billing Period End": "end_date",
            "Energy Used (kWh)": "electricity_kwh",
            "Total Amount Due": "cost_usd",
        },
    },
    "green_button_csv": {
        "name": "Green Button CSV (NAESB ESPI)",
        "detect_pattern": ["start", "duration", "value", "unit"],
        "column_map": {
            "start": "start_date",
            "duration": "duration_minutes",
            "value": "electricity_kwh",
        },
    },
    "generic_monthly": {
        "name": "Generic Monthly Summary",
        "detect_pattern": ["month", "kwh", "cost"],
        "column_map": {
            "month": "start_date",
            "kwh": "electricity_kwh",
            "cost": "cost_usd",
            "therms": "natural_gas_therms",
        },
    },
}

# Validation schema for uploaded data
REQUIRED_FIELDS = ["start_date", "electricity_kwh"]
OPTIONAL_FIELDS = ["end_date", "natural_gas_therms", "cost_usd", "demand_kw"]

# Maximum allowed data gaps before warning
MAX_GAP_DAYS_WARNING = 30
MAX_ESTIMATION_PCT = 30.0  # Warn if >30% of data is estimated


class BYODPortalService:
    """
    BYOD Portal Service
    Handles guided utility bill uploads with automatic format detection,
    field mapping, validation, and progress tracking.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.upload_dir = Path(settings.UPLOAD_DIR)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    # ── STEP 1: UPLOAD & AUTO-DETECT ──────────────────────────────────────────

    async def initiate_upload(
        self,
        building_id: uuid.UUID,
        file_name: str,
        file_content: bytes,
        uploaded_by: Optional[str] = None,
    ) -> UtilityBillUpload:
        """
        Save uploaded file and create a UtilityBillUpload tracking record.
        """
        file_hash = hashlib.sha256(file_content).hexdigest()
        file_size = len(file_content)

        # Determine file type
        ext = Path(file_name).suffix.lower()
        file_type_map = {".csv": "csv", ".pdf": "pdf", ".png": "image",
                         ".jpg": "image", ".jpeg": "image", ".xlsx": "excel", ".xls": "excel"}
        file_type = file_type_map.get(ext, "unknown")

        # Save to disk
        safe_name = f"{uuid.uuid4()}_{file_name}"
        file_path = self.upload_dir / safe_name
        with open(file_path, "wb") as f:
            f.write(file_content)

        upload = UtilityBillUpload(
            building_id=building_id,
            file_name=file_name,
            file_type=file_type,
            file_path=str(file_path),
            file_hash=file_hash,
            file_size_bytes=file_size,
            processing_status="pending",
            processing_progress=0,
            uploaded_by=uploaded_by,
        )
        self.db.add(upload)
        await self.db.flush()
        return upload

    def detect_format(self, file_content: str, file_name: str) -> tuple[str, dict]:
        """
        Auto-detect the utility bill format based on content patterns.
        Returns (format_key, column_map).
        """
        content_lower = file_content[:2000].lower()
        file_lower = file_name.lower()

        for fmt_key, fmt_def in KNOWN_FORMATS.items():
            # Check filename and content for format indicators
            patterns = fmt_def["detect_pattern"]
            matches = sum(1 for p in patterns if p in content_lower or p in file_lower)
            if matches >= max(1, len(patterns) // 2):
                return fmt_key, fmt_def["column_map"]

        # Fallback: generic auto-mapping
        return "unknown", {}

    def auto_map_columns(self, csv_headers: list[str]) -> dict:
        """
        Attempt to automatically map CSV column headers to EcoGuard field names.
        Uses fuzzy matching on common patterns.
        """
        mapping = {}
        header_lower = {h: h.lower().strip() for h in csv_headers}

        mapping_patterns = {
            "start_date": ["start", "begin", "from", "period start", "service start", "billing start", "date"],
            "end_date": ["end", "to", "period end", "service end", "billing end"],
            "electricity_kwh": ["kwh", "kilo", "electric", "energy used", "consumption", "usage"],
            "natural_gas_therms": ["therm", "gas", "natural gas"],
            "cost_usd": ["cost", "amount", "charge", "bill", "total", "usd", "$"],
            "demand_kw": ["demand", "kw", "peak", "max demand"],
        }

        for field, patterns in mapping_patterns.items():
            for header, header_lc in header_lower.items():
                if any(p in header_lc for p in patterns):
                    mapping[field] = header
                    break

        return mapping

    # ── STEP 2: VALIDATE & SCHEMA CHECK ──────────────────────────────────────

    def validate_data(
        self,
        rows: list[dict],
        column_map: dict,
    ) -> tuple[list[dict], list[str]]:
        """
        Validate and parse rows using the resolved column mapping.
        Returns (validated_rows, error_messages).
        """
        validated = []
        errors = []

        for i, row in enumerate(rows, 1):
            row_errors = []
            parsed = {}

            # Required fields
            for field in REQUIRED_FIELDS:
                source_col = column_map.get(field)
                if not source_col or source_col not in row:
                    row_errors.append(f"Row {i}: Missing required field '{field}'")
                    continue
                val = row[source_col]
                if field == "start_date":
                    try:
                        parsed["start_date"] = self._parse_date(str(val))
                    except ValueError:
                        row_errors.append(f"Row {i}: Cannot parse date '{val}'")
                elif field == "electricity_kwh":
                    try:
                        parsed["electricity_kwh"] = float(str(val).replace(",", ""))
                        if parsed["electricity_kwh"] < 0:
                            row_errors.append(f"Row {i}: Negative kWh value")
                    except ValueError:
                        row_errors.append(f"Row {i}: Cannot parse kWh '{val}'")

            # Optional fields
            for field in OPTIONAL_FIELDS:
                source_col = column_map.get(field)
                if source_col and source_col in row:
                    try:
                        val = str(row[source_col]).replace(",", "").replace("$", "")
                        if val.strip():
                            if field == "end_date":
                                parsed["end_date"] = self._parse_date(val)
                            else:
                                parsed[field] = float(val)
                    except (ValueError, AttributeError):
                        pass  # Optional field parse failure is non-blocking

            if row_errors:
                errors.extend(row_errors)
            else:
                validated.append(parsed)

        return validated, errors

    def _parse_date(self, date_str: str) -> datetime:
        """Try multiple date formats."""
        formats = [
            "%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y",
            "%B %d, %Y", "%b %d, %Y", "%Y-%m", "%m/%Y",
        ]
        for fmt in formats:
            try:
                return datetime.strptime(date_str.strip(), fmt)
            except ValueError:
                continue
        raise ValueError(f"Cannot parse date: {date_str}")

    def calculate_data_completeness(
        self,
        validated_rows: list[dict],
        expected_months: int = 12,
    ) -> dict:
        """
        Calculate data completeness score and identify gaps.
        """
        if not validated_rows:
            return {"completeness_pct": 0, "gaps": [], "months_covered": 0}

        dates = sorted([r["start_date"] for r in validated_rows])
        months_covered = len(set((d.year, d.month) for d in dates))
        completeness_pct = min(100.0, months_covered / expected_months * 100)

        # Find gaps
        gaps = []
        for i in range(1, len(dates)):
            gap_days = (dates[i] - dates[i - 1]).days
            if gap_days > MAX_GAP_DAYS_WARNING:
                gaps.append({
                    "start": dates[i - 1].isoformat(),
                    "end": dates[i].isoformat(),
                    "gap_days": gap_days,
                })

        return {
            "completeness_pct": completeness_pct,
            "months_covered": months_covered,
            "expected_months": expected_months,
            "data_gaps": gaps,
            "total_rows": len(validated_rows),
            "date_range": f"{dates[0].strftime('%b %Y')} – {dates[-1].strftime('%b %Y')}",
        }

    # ── STEP 3: PROCESS & INGEST ──────────────────────────────────────────────

    async def process_csv_upload(
        self,
        upload_id: uuid.UUID,
    ) -> dict:
        """
        Process a CSV upload: detect format, validate, and ingest EnergyRecords.
        Updates the UtilityBillUpload progress in real-time.
        """
        result = await self.db.execute(select(UtilityBillUpload).where(UtilityBillUpload.id == upload_id))
        upload = result.scalar_one_or_none()
        if not upload:
            return {"status": "error", "message": "Upload not found"}

        upload.processing_status = "processing"
        upload.processing_progress = 10
        await self.db.flush()

        try:
            # Read file
            with open(upload.file_path, "r", encoding="utf-8-sig", errors="replace") as f:
                content = f.read()

            upload.processing_progress = 20
            await self.db.flush()

            # Detect format
            fmt_key, col_map = self.detect_format(content, upload.file_name)

            # Parse CSV
            import csv
            reader = csv.DictReader(io.StringIO(content))
            headers = reader.fieldnames or []
            rows = list(reader)

            upload.processing_progress = 40
            await self.db.flush()

            # Auto-map if format unknown
            if not col_map:
                col_map = self.auto_map_columns(headers)
                upload.auto_mapped_fields = col_map

            # Validate
            validated_rows, errors = self.validate_data(rows, col_map)

            upload.processing_progress = 60
            upload.validation_errors = errors[:20]  # Store first 20 errors
            await self.db.flush()

            # Completeness analysis
            completeness = self.calculate_data_completeness(validated_rows)

            upload.processing_progress = 70
            await self.db.flush()

            # Ingest as EnergyRecords
            energy_records = []
            for row_data in validated_rows:
                start = row_data["start_date"]
                from datetime import timedelta
                end = row_data.get("end_date", start + timedelta(days=30))

                record = EnergyRecord(
                    building_id=upload.building_id,
                    interval_start=start,
                    interval_end=end,
                    interval_duration_minutes=(end - start).days * 1440,
                    electricity_kwh=row_data.get("electricity_kwh"),
                    natural_gas_therms=row_data.get("natural_gas_therms"),
                    electricity_cost_usd=row_data.get("cost_usd"),
                    demand_kw=row_data.get("demand_kw"),
                    data_source=DataSource.BYOD_UPLOAD,
                    source_file_name=upload.file_name,
                    source_file_hash=upload.file_hash,
                    fetched_at=datetime.utcnow(),
                    freshness_category=DataFreshnessCategory.CACHED,
                    confidence_score=0.75,
                    data_quality_score=70.0,
                    transformation_log=[{
                        "step": "byod_csv_ingest",
                        "format_detected": fmt_key,
                        "column_map": col_map,
                        "timestamp": datetime.utcnow().isoformat(),
                    }],
                )
                energy_records.append(record)
                self.db.add(record)

            upload.processing_progress = 90
            upload.processing_status = "success"
            upload.processed_at = datetime.utcnow()
            if validated_rows:
                dates = sorted([r["start_date"] for r in validated_rows])
                upload.bill_period_start = dates[0]
                upload.bill_period_end = dates[-1]
            upload.extracted_data = {
                "format_detected": fmt_key,
                "rows_parsed": len(rows),
                "rows_validated": len(validated_rows),
                "column_map": col_map,
                "completeness": completeness,
            }
            upload.extraction_confidence = 0.85 if fmt_key != "unknown" else 0.65
            upload.processing_progress = 100
            await self.db.flush()

            return {
                "status": "success",
                "upload_id": str(upload_id),
                "format_detected": fmt_key,
                "rows_ingested": len(energy_records),
                "validation_errors": errors[:5],
                "completeness": completeness,
                "column_mapping": col_map,
                "value_exchange": self._generate_value_message(completeness),
            }

        except Exception as e:
            upload.processing_status = "failed"
            upload.error_message = str(e)
            upload.processing_progress = 0
            await self.db.flush()
            return {"status": "error", "message": str(e)}

    def _generate_value_message(self, completeness: dict) -> str:
        """
        Generate the 'upload your data, get your risk score' value message.
        """
        months = completeness.get("months_covered", 0)
        pct = completeness.get("completeness_pct", 0)
        if pct >= 80:
            return (
                f"Great! {months} months of data uploaded. "
                "Your Energy Risk Score and BEPS compliance analysis are ready."
            )
        elif pct >= 50:
            return (
                f"{months} months uploaded. Upload {12 - months} more months "
                "for a complete annual risk assessment and ENERGY STAR benchmarking."
            )
        else:
            return (
                f"Partial data received ({months} months). "
                "Upload 12 months of utility bills to unlock your full EcoGuard Risk Score and ECM analysis."
            )

    async def get_upload_progress(self, upload_id: uuid.UUID) -> dict:
        """Get real-time progress for an upload."""
        result = await self.db.execute(select(UtilityBillUpload).where(UtilityBillUpload.id == upload_id))
        upload = result.scalar_one_or_none()
        if not upload:
            return {"status": "not_found"}

        return {
            "upload_id": str(upload_id),
            "file_name": upload.file_name,
            "status": upload.processing_status,
            "progress_pct": upload.processing_progress,
            "errors": upload.validation_errors or [],
            "auto_mapped_fields": upload.auto_mapped_fields,
            "extracted_data": upload.extracted_data,
            "error_message": upload.error_message,
            "value_exchange_message": self._generate_value_message(
                (upload.extracted_data or {}).get("completeness", {})
            ) if upload.processing_status == "success" else None,
        }
