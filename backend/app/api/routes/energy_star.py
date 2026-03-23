"""ENERGY STAR Portfolio Manager API routes."""
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database import get_db
from app.models.building import Building
from app.services.energy_star import EnergyStarService

router = APIRouter()


class LinkPropertyRequest(BaseModel):
    building_id: uuid.UUID
    pm_property_id: str


class SyncScoreRequest(BaseModel):
    building_id: uuid.UUID


class MeterConsumptionEntry(BaseModel):
    start_date: str
    end_date: str
    usage: float
    cost: Optional[float] = None
    estimation_applied: bool = False


class UploadMeterRequest(BaseModel):
    pm_meter_id: str
    consumption: list[MeterConsumptionEntry]


@router.post("/link-property")
async def link_energy_star_property(
    data: LinkPropertyRequest,
    db: AsyncSession = Depends(get_db),
):
    """Link a building to an existing ENERGY STAR Portfolio Manager property."""
    result = await db.execute(select(Building).where(Building.id == data.building_id))
    building = result.scalar_one_or_none()
    if not building:
        raise HTTPException(status_code=404, detail="Building not found")
    building.energy_star_property_id = data.pm_property_id
    await db.flush()
    return {"status": "linked", "pm_property_id": data.pm_property_id}


@router.post("/create-property/{building_id}")
async def create_energy_star_property(
    building_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Create a new property in ENERGY STAR Portfolio Manager for a building."""
    result = await db.execute(select(Building).where(Building.id == building_id))
    building = result.scalar_one_or_none()
    if not building:
        raise HTTPException(status_code=404, detail="Building not found")

    svc = EnergyStarService(db)
    try:
        pm_id = await svc.create_property(building)
        building.energy_star_property_id = pm_id
        await db.flush()
        return {"status": "created", "pm_property_id": pm_id}
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"ENERGY STAR API error: {str(e)}")


@router.post("/sync-score/{building_id}")
async def sync_energy_star_score(
    building_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Sync the current ENERGY STAR score from Portfolio Manager."""
    svc = EnergyStarService(db)
    try:
        result = await svc.sync_building_score(building_id, db)
        return result
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"ENERGY STAR API error: {str(e)}")


@router.get("/score/{building_id}")
async def get_energy_star_score(
    building_id: uuid.UUID,
    year: int,
    month: int = 12,
    db: AsyncSession = Depends(get_db),
):
    """Get ENERGY STAR score for a specific reporting period."""
    result = await db.execute(select(Building).where(Building.id == building_id))
    building = result.scalar_one_or_none()
    if not building or not building.energy_star_property_id:
        raise HTTPException(status_code=400, detail="Building not linked to ENERGY STAR Portfolio Manager")

    svc = EnergyStarService(db)
    try:
        comparison = await svc.get_benchmarking_comparison(building.energy_star_property_id, year)
        return comparison
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"ENERGY STAR API error: {str(e)}")


@router.post("/upload-meter-data")
async def upload_meter_consumption(
    data: UploadMeterRequest,
    db: AsyncSession = Depends(get_db),
):
    """Upload consumption data to a Portfolio Manager meter."""
    svc = EnergyStarService(db)
    try:
        await svc.upload_meter_consumption(
            data.pm_meter_id,
            [e.model_dump() for e in data.consumption]
        )
        return {"status": "uploaded", "records": len(data.consumption)}
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"ENERGY STAR API error: {str(e)}")
