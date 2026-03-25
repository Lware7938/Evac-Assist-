"""BYOD Portal API routes."""
import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.byod_portal import BYODPortalService

router = APIRouter()


@router.post("/upload/{building_id}")
async def upload_utility_bill(
    building_id: uuid.UUID,
    file: UploadFile = File(...),
    uploaded_by: str = Form(None),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload a utility bill CSV or PDF.
    Returns upload ID for progress tracking.
    """
    svc = BYODPortalService(db)
    content = await file.read()
    upload = await svc.initiate_upload(
        building_id=building_id,
        file_name=file.filename,
        file_content=content,
        uploaded_by=uploaded_by,
    )
    return {
        "upload_id": str(upload.id),
        "file_name": file.filename,
        "status": "pending",
        "message": "Upload received. Processing started.",
    }


@router.post("/process/{upload_id}")
async def process_upload(upload_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Process a pending CSV upload: auto-detect, validate, and ingest."""
    svc = BYODPortalService(db)
    result = await svc.process_csv_upload(upload_id)
    return result


@router.get("/progress/{upload_id}")
async def get_upload_progress(upload_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Get real-time progress for an upload."""
    svc = BYODPortalService(db)
    return await svc.get_upload_progress(upload_id)


@router.get("/detect-format")
async def detect_csv_format(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Preview format detection for a CSV file before full upload."""
    svc = BYODPortalService(db)
    content = (await file.read()).decode("utf-8-sig", errors="replace")
    fmt_key, col_map = svc.detect_format(content, file.filename)

    # Try to auto-map if unknown
    if not col_map:
        import csv, io
        reader = csv.DictReader(io.StringIO(content))
        headers = reader.fieldnames or []
        col_map = svc.auto_map_columns(headers)

    return {
        "format_detected": fmt_key,
        "column_mapping": col_map,
        "confidence": "high" if fmt_key != "unknown" else "low",
        "guidance": (
            "Format recognized. Column mapping confirmed automatically."
            if fmt_key != "unknown" else
            "Unknown format. Review the auto-detected column mapping below and adjust if needed."
        ),
    }


@router.get("/formats")
async def list_supported_formats():
    """List all supported utility bill formats for the upload wizard."""
    from app.services.byod_portal import KNOWN_FORMATS
    return {
        "formats": [
            {"key": k, "name": v["name"], "auto_detected": True}
            for k, v in KNOWN_FORMATS.items()
        ],
        "also_supported": ["Generic CSV (with column mapping)", "PDF (AI extraction)", "Excel (.xlsx)"],
        "instructions": "Upload 12 months of utility bills to get your complete EcoGuard Risk Score.",
    }
