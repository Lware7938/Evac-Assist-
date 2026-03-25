"""BMS Protocol Integration API routes."""
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.database import get_db
from app.models.risk import BMSConnection
from app.services.bms_integration import BMSIntegrationService

router = APIRouter()


class AddBACnetRequest(BaseModel):
    building_id: uuid.UUID
    display_name: str
    host: str
    port: int = 47808
    device_instance: int
    data_points: list[dict]
    poll_interval_seconds: int = 300


class AddModbusRequest(BaseModel):
    building_id: uuid.UUID
    display_name: str
    host: str
    port: int = 502
    unit_id: int = 1
    data_points: list[dict]
    poll_interval_seconds: int = 300


@router.post("/bacnet")
async def add_bacnet_connection(data: AddBACnetRequest, db: AsyncSession = Depends(get_db)):
    """Add a BACnet/IP read-only BMS connection."""
    svc = BMSIntegrationService(db)
    conn = await svc.add_bacnet_connection(
        building_id=data.building_id,
        display_name=data.display_name,
        host=data.host,
        port=data.port,
        device_instance=data.device_instance,
        data_points=data.data_points,
        poll_interval_seconds=data.poll_interval_seconds,
    )
    return {"connection_id": str(conn.id), "protocol": "bacnet", "status": "registered"}


@router.post("/modbus")
async def add_modbus_connection(data: AddModbusRequest, db: AsyncSession = Depends(get_db)):
    """Add a Modbus TCP read-only BMS connection."""
    svc = BMSIntegrationService(db)
    conn = await svc.add_modbus_connection(
        building_id=data.building_id,
        display_name=data.display_name,
        host=data.host,
        port=data.port,
        unit_id=data.unit_id,
        data_points=data.data_points,
        poll_interval_seconds=data.poll_interval_seconds,
    )
    return {"connection_id": str(conn.id), "protocol": "modbus", "status": "registered"}


@router.post("/test/{connection_id}")
async def test_connection(connection_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Test a BMS connection."""
    svc = BMSIntegrationService(db)
    result = await svc.test_connection(connection_id)
    return result


@router.post("/poll/{connection_id}")
async def poll_connection(connection_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Trigger an on-demand poll of a BMS connection."""
    svc = BMSIntegrationService(db)
    result = await svc.poll_connection(connection_id)
    return result


@router.get("/building/{building_id}")
async def list_connections(building_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """List all BMS connections for a building."""
    result = await db.execute(
        select(BMSConnection).where(BMSConnection.building_id == building_id)
    )
    connections = result.scalars().all()
    return [
        {
            "id": str(c.id),
            "protocol": c.protocol,
            "display_name": c.display_name,
            "host": c.host,
            "port": c.port,
            "is_active": c.is_active,
            "last_successful_poll": c.last_successful_poll,
            "data_points_count": len(c.data_points or []),
            "poll_interval_seconds": c.poll_interval_seconds,
        }
        for c in connections
    ]


@router.delete("/{connection_id}")
async def deactivate_connection(connection_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(BMSConnection).where(BMSConnection.id == connection_id))
    conn = result.scalar_one_or_none()
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")
    conn.is_active = False
    await db.flush()
    return {"status": "deactivated"}


@router.get("/protocols/supported")
async def get_supported_protocols():
    """List supported BMS protocols and their capabilities."""
    return {
        "protocols": [
            {
                "name": "BACnet/IP",
                "standard": "ASHRAE 135-2020",
                "access": "read-only",
                "default_port": 47808,
                "capabilities": ["ReadProperty", "ReadPropertyMultiple", "Who-Is/I-Am", "COV Subscription"],
                "middleware_option": "Tridium Niagara, Connects IoT",
            },
            {
                "name": "Modbus TCP",
                "standard": "Modbus Application Protocol v1.1b",
                "access": "read-only",
                "default_port": 502,
                "capabilities": ["FC01-FC04 (read coil/register)", "Float32, Int16, UInt16 decoding"],
                "middleware_option": "Connects IoT, Kepware",
            },
            {
                "name": "LonWorks",
                "standard": "ISO/IEC 14908",
                "access": "read-only (via IP gateway)",
                "default_port": None,
                "capabilities": ["SNVT data point reads via IP tunnel"],
                "middleware_option": "SmartServer IoT, i.LON 100",
                "status": "beta",
            },
        ],
        "note": "All integrations are read-only. No write/control commands are sent to BMS systems.",
    }
