"""
CitrineOS FastAPI Integration Module
====================================
This module integrates the OCPP server with FastAPI, providing:
- REST API endpoints for controlling chargers
- WebSocket proxy endpoints
- Dashboard integration endpoints
"""

from fastapi import APIRouter, HTTPException, Depends, Query, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import asyncio
import logging

from .ocpp_server import get_ocpp_server, OCPPServer

logger = logging.getLogger("CitrineOS-API")

# Create router
citrineos_router = APIRouter(prefix="/citrineos", tags=["CitrineOS OCPP"])


# ==================== Request/Response Models ====================

class RemoteStartRequest(BaseModel):
    id_token: str = Field(..., description="User ID token for authorization")
    evse_id: int = Field(default=1, description="EVSE ID")
    connector_id: int = Field(default=1, description="Connector ID")

class RemoteStopRequest(BaseModel):
    transaction_id: str = Field(..., description="Transaction ID to stop")

class ResetRequest(BaseModel):
    reset_type: str = Field(default="Immediate", description="Reset type: Immediate or OnIdle")

class AvailabilityRequest(BaseModel):
    operative: bool = Field(..., description="Set to true for Operative, false for Inoperative")
    evse_id: Optional[int] = Field(default=None, description="EVSE ID (optional)")
    connector_id: Optional[int] = Field(default=None, description="Connector ID (optional)")

class UnlockRequest(BaseModel):
    evse_id: int = Field(..., description="EVSE ID")
    connector_id: int = Field(..., description="Connector ID")

class TriggerMessageRequest(BaseModel):
    requested_message: str = Field(..., description="Message to trigger (e.g., StatusNotification, MeterValues)")
    evse_id: Optional[int] = Field(default=None, description="EVSE ID (optional)")

class StationInfo(BaseModel):
    station_id: str
    vendor: str
    model: str
    serial_number: str
    firmware_version: str
    status: str
    last_heartbeat: Optional[str]
    connectors: Dict[int, str]
    connected_at: Optional[str]
    is_connected: bool

class CommandResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None


# ==================== Helper Functions ====================

def get_server() -> OCPPServer:
    """Dependency to get OCPP server instance"""
    return get_ocpp_server()


# ==================== API Endpoints ====================

@citrineos_router.get("/status")
async def get_citrineos_status():
    """Get CitrineOS OCPP server status"""
    server = get_server()
    stations = server.get_connected_stations()
    
    return {
        "status": "running",
        "connected_stations": len([s for s in stations if s["is_connected"]]),
        "total_stations": len(stations),
        "ocpp_version": "2.0.1"
    }


@citrineos_router.get("/stations", response_model=List[StationInfo])
async def get_connected_stations():
    """Get all connected charging stations"""
    server = get_server()
    stations = server.get_connected_stations()
    return stations


@citrineos_router.get("/stations/{station_id}", response_model=StationInfo)
async def get_station_details(station_id: str):
    """Get details of a specific charging station"""
    server = get_server()
    station = server.get_station_status(station_id)
    
    if not station:
        raise HTTPException(status_code=404, detail="Station not found")
        
    return station


@citrineos_router.post("/stations/{station_id}/start", response_model=CommandResponse)
async def remote_start_transaction(station_id: str, request: RemoteStartRequest):
    """Send RemoteStartTransaction command to a charging station"""
    server = get_server()
    
    try:
        response = await server.remote_start_transaction(
            station_id=station_id,
            id_token=request.id_token,
            evse_id=request.evse_id,
            connector_id=request.connector_id
        )
        
        status = response.get("status", "Unknown")
        success = status in ["Accepted", "Scheduled"]
        
        return CommandResponse(
            success=success,
            message=f"RemoteStartTransaction: {status}",
            data=response
        )
    except Exception as e:
        logger.error(f"RemoteStart failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@citrineos_router.post("/stations/{station_id}/stop", response_model=CommandResponse)
async def remote_stop_transaction(station_id: str, request: RemoteStopRequest):
    """Send RemoteStopTransaction command to a charging station"""
    server = get_server()
    
    try:
        response = await server.remote_stop_transaction(
            station_id=station_id,
            transaction_id=request.transaction_id
        )
        
        status = response.get("status", "Unknown")
        success = status == "Accepted"
        
        return CommandResponse(
            success=success,
            message=f"RemoteStopTransaction: {status}",
            data=response
        )
    except Exception as e:
        logger.error(f"RemoteStop failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@citrineos_router.post("/stations/{station_id}/reset", response_model=CommandResponse)
async def reset_station(station_id: str, request: ResetRequest):
    """Send Reset command to a charging station"""
    server = get_server()
    
    try:
        response = await server.reset_station(
            station_id=station_id,
            reset_type=request.reset_type
        )
        
        status = response.get("status", "Unknown")
        success = status in ["Accepted", "Scheduled"]
        
        return CommandResponse(
            success=success,
            message=f"Reset: {status}",
            data=response
        )
    except Exception as e:
        logger.error(f"Reset failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@citrineos_router.post("/stations/{station_id}/availability", response_model=CommandResponse)
async def change_availability(station_id: str, request: AvailabilityRequest):
    """Change availability of a station/EVSE/connector"""
    server = get_server()
    
    try:
        response = await server.change_availability(
            station_id=station_id,
            operative=request.operative,
            evse_id=request.evse_id,
            connector_id=request.connector_id
        )
        
        status = response.get("status", "Unknown")
        success = status in ["Accepted", "Scheduled"]
        
        return CommandResponse(
            success=success,
            message=f"ChangeAvailability: {status}",
            data=response
        )
    except Exception as e:
        logger.error(f"ChangeAvailability failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@citrineos_router.post("/stations/{station_id}/unlock", response_model=CommandResponse)
async def unlock_connector(station_id: str, request: UnlockRequest):
    """Unlock a connector on a charging station"""
    server = get_server()
    
    try:
        response = await server.unlock_connector(
            station_id=station_id,
            evse_id=request.evse_id,
            connector_id=request.connector_id
        )
        
        status = response.get("status", "Unknown")
        success = status == "Unlocked"
        
        return CommandResponse(
            success=success,
            message=f"UnlockConnector: {status}",
            data=response
        )
    except Exception as e:
        logger.error(f"UnlockConnector failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@citrineos_router.post("/stations/{station_id}/trigger", response_model=CommandResponse)
async def trigger_message(station_id: str, request: TriggerMessageRequest):
    """Trigger a message from the charging station"""
    server = get_server()
    
    try:
        response = await server.trigger_message(
            station_id=station_id,
            requested_message=request.requested_message,
            evse_id=request.evse_id
        )
        
        status = response.get("status", "Unknown")
        success = status in ["Accepted", "NotImplemented"]
        
        return CommandResponse(
            success=success,
            message=f"TriggerMessage: {status}",
            data=response
        )
    except Exception as e:
        logger.error(f"TriggerMessage failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@citrineos_router.post("/stations/{station_id}/clear-cache", response_model=CommandResponse)
async def clear_cache(station_id: str):
    """Clear authorization cache on a charging station"""
    server = get_server()
    
    try:
        response = await server.clear_cache(station_id=station_id)
        
        status = response.get("status", "Unknown")
        success = status == "Accepted"
        
        return CommandResponse(
            success=success,
            message=f"ClearCache: {status}",
            data=response
        )
    except Exception as e:
        logger.error(f"ClearCache failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Dashboard Integration ====================

@citrineos_router.get("/dashboard/stats")
async def get_ocpp_dashboard_stats():
    """Get OCPP statistics for dashboard"""
    server = get_server()
    stations = server.get_connected_stations()
    
    # Calculate statistics
    total_stations = len(stations)
    online_stations = len([s for s in stations if s["is_connected"]])
    offline_stations = total_stations - online_stations
    
    # Count connectors by status
    connector_status_count = {
        "Available": 0,
        "Occupied": 0,
        "Reserved": 0,
        "Unavailable": 0,
        "Faulted": 0
    }
    
    total_connectors = 0
    for station in stations:
        for connector_id, status in station.get("connectors", {}).items():
            total_connectors += 1
            if status in connector_status_count:
                connector_status_count[status] += 1
                
    return {
        "total_stations": total_stations,
        "online_stations": online_stations,
        "offline_stations": offline_stations,
        "total_connectors": total_connectors,
        "connector_status": connector_status_count,
        "ocpp_version": "2.0.1"
    }


@citrineos_router.get("/dashboard/recent-events")
async def get_recent_events(limit: int = Query(default=20, le=100)):
    """Get recent OCPP events (placeholder - would need event storage)"""
    # This would typically pull from a database of stored events
    return {
        "events": [],
        "message": "Event logging requires database storage implementation"
    }
