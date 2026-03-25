"""Building CRUD API routes."""
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel

from app.database import get_db
from app.models.building import Building, BuildingType

router = APIRouter()


class BuildingCreate(BaseModel):
    name: str
    address: str
    city: str
    state: str
    zip_code: str
    building_type: BuildingType
    gross_floor_area_sqft: float
    year_built: Optional[int] = None
    floors_above_grade: Optional[int] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    egrid_subregion: Optional[str] = None
    organization: Optional[str] = None
    jurisdiction_beps_program: Optional[str] = None
    beps_target_eui: Optional[float] = None
    typical_weekly_hours: Optional[float] = None
    number_of_workers: Optional[int] = None


class BuildingUpdate(BaseModel):
    name: Optional[str] = None
    energy_star_property_id: Optional[str] = None
    egrid_subregion: Optional[str] = None
    beps_target_eui: Optional[float] = None
    attributes: Optional[dict] = None


@router.post("/")
async def create_building(data: BuildingCreate, db: AsyncSession = Depends(get_db)):
    """Create a new building."""
    building = Building(**data.model_dump())
    db.add(building)
    await db.flush()
    return {"id": str(building.id), "name": building.name}


@router.get("/")
async def list_buildings(
    building_type: Optional[str] = None,
    state: Optional[str] = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    """List all buildings with optional filters."""
    query = select(Building).where(Building.is_active == True)
    if building_type:
        query = query.where(Building.building_type == building_type)
    if state:
        query = query.where(Building.state == state)
    query = query.limit(limit).offset(offset)

    result = await db.execute(query)
    buildings = result.scalars().all()
    return [
        {
            "id": str(b.id),
            "name": b.name,
            "address": b.address,
            "city": b.city,
            "state": b.state,
            "type": b.building_type.value,
            "gfa_sqft": b.gross_floor_area_sqft,
            "energy_star_score": b.energy_star_score,
            "beps_target_eui": b.beps_target_eui,
        }
        for b in buildings
    ]


@router.get("/{building_id}")
async def get_building(building_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Get building details."""
    result = await db.execute(select(Building).where(Building.id == building_id))
    building = result.scalar_one_or_none()
    if not building:
        raise HTTPException(status_code=404, detail="Building not found")
    return {
        "id": str(building.id),
        "name": building.name,
        "address": building.address,
        "city": building.city,
        "state": building.state,
        "zip_code": building.zip_code,
        "building_type": building.building_type.value,
        "gross_floor_area_sqft": building.gross_floor_area_sqft,
        "year_built": building.year_built,
        "egrid_subregion": building.egrid_subregion,
        "energy_star_property_id": building.energy_star_property_id,
        "energy_star_score": building.energy_star_score,
        "energy_star_score_updated": building.energy_star_score_updated,
        "beps_target_eui": building.beps_target_eui,
        "jurisdiction_beps_program": building.jurisdiction_beps_program,
        "latitude": building.latitude,
        "longitude": building.longitude,
        "organization": building.organization,
        "attributes": building.attributes,
        "created_at": building.created_at,
    }


@router.patch("/{building_id}")
async def update_building(
    building_id: uuid.UUID,
    data: BuildingUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Building).where(Building.id == building_id))
    building = result.scalar_one_or_none()
    if not building:
        raise HTTPException(status_code=404, detail="Building not found")

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(building, field, value)
    await db.flush()
    return {"status": "updated", "id": str(building_id)}


@router.delete("/{building_id}")
async def deactivate_building(building_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Building).where(Building.id == building_id))
    building = result.scalar_one_or_none()
    if not building:
        raise HTTPException(status_code=404, detail="Building not found")
    building.is_active = False
    await db.flush()
    return {"status": "deactivated"}
