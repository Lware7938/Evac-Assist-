"""Grant Tracker API routes."""
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.grant_tracker import GrantTrackerService

router = APIRouter()


@router.get("/funding-sources")
async def list_funding_sources(db: AsyncSession = Depends(get_db)):
    """List all registered funding sources."""
    svc = GrantTrackerService(db)
    sources = svc.get_all_funding_sources()
    return {
        "count": len(sources),
        "funding_sources": sources,
    }


@router.get("/funding-sources/{source_id}")
async def get_funding_source(source_id: str, db: AsyncSession = Depends(get_db)):
    """Get details for a specific funding source."""
    svc = GrantTrackerService(db)
    source = svc.get_funding_source(source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Funding source not found")
    return source


@router.get("/action-items")
async def list_action_items(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """List near-term action items for grant applications."""
    svc = GrantTrackerService(db)
    items = svc.get_action_items(status=status, priority=priority)
    return {
        "count": len(items),
        "action_items": items,
    }


@router.get("/action-items/{action_id}")
async def get_action_item(action_id: str, db: AsyncSession = Depends(get_db)):
    """Get details for a specific action item."""
    svc = GrantTrackerService(db)
    item = svc.get_action_item(action_id)
    if not item:
        raise HTTPException(status_code=404, detail="Action item not found")
    return item


@router.get("/building/{building_id}/summary")
async def get_building_funding_summary(
    building_id: uuid.UUID, db: AsyncSession = Depends(get_db)
):
    """Get complete funding summary for a building."""
    svc = GrantTrackerService(db)
    return await svc.get_building_funding_summary(building_id)
