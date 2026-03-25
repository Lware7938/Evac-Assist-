"""
Data Freshness & Confidence System
Audit-grade data lineage, quality scoring, and provenance tracking.
Implements EcoGuard's 3-tier freshness model (LIVE/CACHED/ESTIMATED)
elevated to enterprise ESG standards (Watershed/IBM Envizi level).
"""
import hashlib
import uuid
from datetime import datetime, timedelta
from typing import Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.energy import (
    EnergyRecord, DataFreshnessCategory, DataSource, DataProvenanceLog
)
from app.config import get_settings

settings = get_settings()


# ── FRESHNESS THRESHOLDS ────────────────────────────────────────────────────────
LIVE_THRESHOLD_SECONDS = settings.LIVE_DATA_MAX_AGE       # 300s = 5 min
CACHED_THRESHOLD_SECONDS = settings.CACHED_DATA_MAX_AGE   # 86400s = 24 hr


# ── DATA QUALITY SCORING RUBRIC ────────────────────────────────────────────────
# Maximum points per criterion = listed value; total = 100
QUALITY_CRITERIA = {
    "source_type": {
        "max_points": 30,
        "scores": {
            DataSource.GREEN_BUTTON_CONNECT: 30,
            DataSource.BMS_BACNET: 28,
            DataSource.BMS_MODBUS: 26,
            DataSource.GREEN_BUTTON_CSV: 22,
            DataSource.ENERGY_STAR_API: 20,
            DataSource.AI_BILL_EXTRACTION: 14,
            DataSource.BYOD_UPLOAD: 12,
            DataSource.MANUAL_ENTRY: 5,
        },
    },
    "freshness": {
        "max_points": 30,
        "thresholds": {   # age_hours → points
            0.08: 30,     # < 5 minutes
            1.0: 25,      # < 1 hour
            24.0: 15,     # < 24 hours
            168.0: 8,     # < 1 week
            720.0: 3,     # < 30 days
        },
    },
    "interval_granularity": {
        "max_points": 20,
        "scores": {
            15: 20,    # 15-minute intervals
            30: 18,    # 30-minute
            60: 15,    # hourly
            1440: 8,   # daily
            43200: 3,  # monthly
        },
    },
    "completeness": {
        "max_points": 10,
        # Calculated based on gap analysis
    },
    "provenance_documented": {
        "max_points": 10,
        "full": 10,
        "partial": 5,
        "none": 0,
    },
}


class DataFreshnessService:
    """
    Data Freshness & Confidence Service
    Provides audit-grade data lineage for all EcoGuard energy data.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    # ── FRESHNESS CLASSIFICATION ───────────────────────────────────────────

    def classify_freshness(
        self, fetched_at: Optional[datetime], data_timestamp: Optional[datetime] = None
    ) -> DataFreshnessCategory:
        """
        Classify data freshness as LIVE, CACHED, or ESTIMATED.
        Uses the more conservative (older) of fetched_at vs data_timestamp.
        """
        reference_time = min(
            filter(None, [fetched_at, data_timestamp]),
            default=None
        )
        if not reference_time:
            return DataFreshnessCategory.ESTIMATED

        age_seconds = (datetime.utcnow() - reference_time).total_seconds()

        if age_seconds <= LIVE_THRESHOLD_SECONDS:
            return DataFreshnessCategory.LIVE
        elif age_seconds <= CACHED_THRESHOLD_SECONDS:
            return DataFreshnessCategory.CACHED
        else:
            return DataFreshnessCategory.ESTIMATED

    def compute_confidence_score(
        self,
        data_source: DataSource,
        freshness: DataFreshnessCategory,
        is_estimated: bool = False,
        has_gaps: bool = False,
        provenance_complete: bool = True,
    ) -> float:
        """
        Compute confidence score (0.0–1.0) using multi-factor formula.

        Formula:
          confidence = source_weight × freshness_weight × completeness_weight
        """
        # Source weight
        source_weights = {
            DataSource.GREEN_BUTTON_CONNECT: 0.99,
            DataSource.BMS_BACNET: 0.97,
            DataSource.BMS_MODBUS: 0.95,
            DataSource.GREEN_BUTTON_CSV: 0.92,
            DataSource.ENERGY_STAR_API: 0.90,
            DataSource.UTILITY_API: 0.90,
            DataSource.AI_BILL_EXTRACTION: 0.75,
            DataSource.BYOD_UPLOAD: 0.70,
            DataSource.MANUAL_ENTRY: 0.50,
        }
        source_w = source_weights.get(data_source, 0.60)

        # Freshness weight
        freshness_weights = {
            DataFreshnessCategory.LIVE: 1.00,
            DataFreshnessCategory.CACHED: 0.85,
            DataFreshnessCategory.ESTIMATED: 0.55,
        }
        freshness_w = freshness_weights[freshness]

        # Degradation factors
        estimation_penalty = 0.85 if is_estimated else 1.0
        gap_penalty = 0.90 if has_gaps else 1.0
        provenance_bonus = 1.0 if provenance_complete else 0.95

        confidence = source_w * freshness_w * estimation_penalty * gap_penalty * provenance_bonus
        return round(min(max(confidence, 0.0), 1.0), 4)

    def compute_data_quality_score(
        self,
        data_source: DataSource,
        fetched_at: Optional[datetime],
        interval_duration_minutes: int,
        has_transformation_log: bool,
        has_raw_snapshot: bool,
        gap_percentage: float = 0.0,
    ) -> float:
        """
        Compute audit-grade data quality score (0–100).
        Follows the EcoGuard quality rubric modeled on Watershed/IBM Envizi standards.
        """
        total = 0.0

        # 1. Source type (max 30)
        source_pts = QUALITY_CRITERIA["source_type"]["scores"].get(data_source, 5)
        total += source_pts

        # 2. Freshness (max 30)
        if fetched_at:
            age_hours = (datetime.utcnow() - fetched_at).total_seconds() / 3600
            freshness_pts = 3  # Default: > 30 days
            for threshold, pts in QUALITY_CRITERIA["freshness"]["thresholds"].items():
                if age_hours < threshold:
                    freshness_pts = pts
                    break
            total += freshness_pts

        # 3. Granularity (max 20)
        granularity_pts = 3  # Default: sub-hourly unknown
        for interval, pts in sorted(QUALITY_CRITERIA["interval_granularity"]["scores"].items()):
            if interval_duration_minutes <= interval:
                granularity_pts = pts
                break
        total += granularity_pts

        # 4. Completeness (max 10)
        completeness = max(0.0, 1.0 - gap_percentage / 100.0)
        total += completeness * 10

        # 5. Provenance (max 10)
        if has_transformation_log and has_raw_snapshot:
            total += 10
        elif has_transformation_log or has_raw_snapshot:
            total += 5

        return round(min(total, 100.0), 1)

    # ── PROVENANCE LOGGING ─────────────────────────────────────────────────

    async def log_provenance(
        self,
        operation: str,
        actor: str,
        source_details: dict,
        building_id: Optional[uuid.UUID] = None,
        entity_type: Optional[str] = None,
        entity_id: Optional[uuid.UUID] = None,
        result_summary: Optional[dict] = None,
        session_id: Optional[str] = None,
    ) -> DataProvenanceLog:
        """Create an immutable provenance log entry."""
        log_entry = DataProvenanceLog(
            building_id=building_id,
            entity_type=entity_type,
            entity_id=entity_id,
            operation=operation,
            actor=actor,
            source_details=source_details,
            result_summary=result_summary,
            session_id=session_id,
            timestamp=datetime.utcnow(),
        )
        self.db.add(log_entry)
        await self.db.flush()
        return log_entry

    # ── EXPORT-READY AUDIT TRAIL ───────────────────────────────────────────

    async def generate_audit_trail_export(
        self,
        building_id: uuid.UUID,
        start_date: datetime,
        end_date: datetime,
    ) -> dict:
        """
        Generate an export-ready audit trail for a building's data.
        Suitable for regulatory submission and ESG buyer due diligence.
        """
        from sqlalchemy import select, and_
        logs_result = await self.db.execute(
            select(DataProvenanceLog).where(
                and_(
                    DataProvenanceLog.building_id == building_id,
                    DataProvenanceLog.timestamp >= start_date,
                    DataProvenanceLog.timestamp <= end_date,
                )
            ).order_by(DataProvenanceLog.timestamp)
        )
        logs = logs_result.scalars().all()

        records_result = await self.db.execute(
            select(EnergyRecord).where(
                and_(
                    EnergyRecord.building_id == building_id,
                    EnergyRecord.interval_start >= start_date,
                    EnergyRecord.interval_end <= end_date,
                )
            )
        )
        energy_records = records_result.scalars().all()

        # Aggregate quality stats
        quality_scores = [r.data_quality_score for r in energy_records if r.data_quality_score]
        confidence_scores = [r.confidence_score for r in energy_records]
        source_distribution = {}
        for r in energy_records:
            src = r.data_source.value
            source_distribution[src] = source_distribution.get(src, 0) + 1

        return {
            "report_metadata": {
                "building_id": str(building_id),
                "export_timestamp": datetime.utcnow().isoformat(),
                "period_start": start_date.isoformat(),
                "period_end": end_date.isoformat(),
                "generated_by": "EcoGuard Data Freshness & Lineage Engine v1.0",
                "standard": "EcoGuard Data Quality Standard v1.0 (aligned with GHG Protocol Data Quality Guidance)",
            },
            "data_summary": {
                "total_records": len(energy_records),
                "data_sources": source_distribution,
                "average_quality_score": sum(quality_scores) / len(quality_scores) if quality_scores else None,
                "average_confidence": sum(confidence_scores) / len(confidence_scores) if confidence_scores else None,
                "live_records": sum(1 for r in energy_records if r.freshness_category == DataFreshnessCategory.LIVE),
                "cached_records": sum(1 for r in energy_records if r.freshness_category == DataFreshnessCategory.CACHED),
                "estimated_records": sum(1 for r in energy_records if r.freshness_category == DataFreshnessCategory.ESTIMATED),
                "estimated_pct": sum(1 for r in energy_records if r.is_estimated) / max(len(energy_records), 1) * 100,
            },
            "quality_assessment": {
                "overall_grade": self._quality_grade(
                    sum(quality_scores) / len(quality_scores) if quality_scores else 0
                ),
                "regulatory_submission_ready": (
                    (sum(quality_scores) / len(quality_scores) if quality_scores else 0) >= 70
                ),
                "notes": self._quality_notes(energy_records),
            },
            "provenance_log": [
                {
                    "timestamp": log.timestamp.isoformat(),
                    "operation": log.operation,
                    "actor": log.actor,
                    "entity_type": log.entity_type,
                    "source_details": log.source_details,
                }
                for log in logs
            ],
            "record_lineage_sample": [
                {
                    "record_id": str(r.id),
                    "period": f"{r.interval_start.isoformat()} – {r.interval_end.isoformat()}",
                    "source": r.data_source.value,
                    "freshness": r.freshness_category.value,
                    "confidence": r.confidence_score,
                    "quality_score": r.data_quality_score,
                    "file_hash": r.source_file_hash,
                    "transformations": len(r.transformation_log or []),
                }
                for r in energy_records[:50]  # Sample first 50
            ],
        }

    def annotate_record(
        self,
        record: EnergyRecord,
        transformation_step: str,
        details: dict,
    ) -> EnergyRecord:
        """Append a transformation step to a record's lineage log."""
        if record.transformation_log is None:
            record.transformation_log = []
        record.transformation_log.append({
            "step": transformation_step,
            "timestamp": datetime.utcnow().isoformat(),
            **details,
        })
        return record

    def _quality_grade(self, score: float) -> str:
        if score >= 90:
            return "A — Excellent (audit-ready)"
        elif score >= 75:
            return "B — Good (regulatory-grade)"
        elif score >= 60:
            return "C — Acceptable (internal reporting)"
        elif score >= 40:
            return "D — Poor (estimates dominant)"
        else:
            return "F — Insufficient"

    def _quality_notes(self, records: list) -> list[str]:
        notes = []
        estimated_count = sum(1 for r in records if r.is_estimated)
        if estimated_count / max(len(records), 1) > 0.20:
            notes.append(f"Warning: {estimated_count} records ({estimated_count/len(records)*100:.0f}%) are estimated. "
                         "Consider connecting live data feeds.")
        manual_count = sum(1 for r in records if r.data_source == DataSource.MANUAL_ENTRY)
        if manual_count > 0:
            notes.append(f"{manual_count} records from manual entry. Recommend verification against utility bills.")
        return notes
