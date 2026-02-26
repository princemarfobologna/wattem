"""
CitrineOS-Compatible OCPP 2.0.1 Server
======================================
This module implements an OCPP 2.0.1 compliant WebSocket server that:
- Handles charger connections and authentication
- Routes OCPP messages to/from charging stations
- Integrates with the WATTSC backend via HTTP callbacks
- Provides a REST API for platform-initiated commands

Based on CitrineOS architecture patterns for OCPP 2.0.1 compliance.
"""

import asyncio
import json
import logging
import uuid
import os
from datetime import datetime, timezone
from typing import Dict, Optional, Any, Callable
from dataclasses import dataclass, field, asdict
from enum import Enum
import aiohttp
from websockets.asyncio.server import serve, ServerConnection
from websockets.exceptions import ConnectionClosed

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("CitrineOS-OCPP")

# OCPP 2.0.1 Message Types
class OCPPMessageType(int, Enum):
    CALL = 2
    CALL_RESULT = 3
    CALL_ERROR = 4

# OCPP 2.0.1 Actions (subset of most important ones)
class OCPPAction(str, Enum):
    # Charger -> CSMS
    BOOT_NOTIFICATION = "BootNotification"
    HEARTBEAT = "Heartbeat"
    STATUS_NOTIFICATION = "StatusNotification"
    AUTHORIZE = "Authorize"
    TRANSACTION_EVENT = "TransactionEvent"
    METER_VALUES = "MeterValues"
    FIRMWARE_STATUS_NOTIFICATION = "FirmwareStatusNotification"
    SECURITY_EVENT_NOTIFICATION = "SecurityEventNotification"
    
    # CSMS -> Charger
    RESET = "Reset"
    REQUEST_START_TRANSACTION = "RequestStartTransaction"
    REQUEST_STOP_TRANSACTION = "RequestStopTransaction"
    CHANGE_AVAILABILITY = "ChangeAvailability"
    GET_VARIABLES = "GetVariables"
    SET_VARIABLES = "SetVariables"
    TRIGGER_MESSAGE = "TriggerMessage"
    UNLOCK_CONNECTOR = "UnlockConnector"
    GET_BASE_REPORT = "GetBaseReport"
    CLEAR_CACHE = "ClearCache"

# Connector Status (OCPP 2.0.1)
class ConnectorStatusEnum(str, Enum):
    AVAILABLE = "Available"
    OCCUPIED = "Occupied"
    RESERVED = "Reserved"
    UNAVAILABLE = "Unavailable"
    FAULTED = "Faulted"

# Charger Status
class ChargingStationStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    FAULTED = "faulted"

@dataclass
class ChargingStation:
    """Represents a connected charging station"""
    station_id: str
    websocket: Optional[ServerConnection] = None
    vendor: str = ""
    model: str = ""
    serial_number: str = ""
    firmware_version: str = ""
    status: ChargingStationStatus = ChargingStationStatus.OFFLINE
    last_heartbeat: Optional[datetime] = None
    connectors: Dict[int, str] = field(default_factory=dict)  # connector_id -> status
    pending_requests: Dict[str, asyncio.Future] = field(default_factory=dict)
    connected_at: Optional[datetime] = None

class OCPPServer:
    """
    CitrineOS-Compatible OCPP 2.0.1 Server
    
    Handles WebSocket connections from OCPP 2.0.1 charging stations and
    integrates with the WATTSC backend for data persistence and business logic.
    """
    
    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 9000,
        backend_url: str = "http://localhost:8001/api",
        auth_token: Optional[str] = None
    ):
        self.host = host
        self.port = port
        self.backend_url = backend_url
        self.auth_token = auth_token
        self.stations: Dict[str, ChargingStation] = {}
        self.message_handlers: Dict[str, Callable] = {}
        self._setup_handlers()
        
    def _setup_handlers(self):
        """Register OCPP message handlers"""
        self.message_handlers = {
            OCPPAction.BOOT_NOTIFICATION.value: self._handle_boot_notification,
            OCPPAction.HEARTBEAT.value: self._handle_heartbeat,
            OCPPAction.STATUS_NOTIFICATION.value: self._handle_status_notification,
            OCPPAction.AUTHORIZE.value: self._handle_authorize,
            OCPPAction.TRANSACTION_EVENT.value: self._handle_transaction_event,
            OCPPAction.METER_VALUES.value: self._handle_meter_values,
            OCPPAction.FIRMWARE_STATUS_NOTIFICATION.value: self._handle_firmware_status,
            OCPPAction.SECURITY_EVENT_NOTIFICATION.value: self._handle_security_event,
        }
        
    async def start(self):
        """Start the OCPP WebSocket server"""
        logger.info(f"Starting CitrineOS OCPP Server on ws://{self.host}:{self.port}")
        try:
            self._server = await serve(
                self._handle_connection,
                self.host,
                self.port,
                subprotocols=["ocpp2.0.1", "ocpp2.0", "ocpp1.6"],
            )
            logger.info("CitrineOS OCPP Server started successfully")
            # Keep running until closed
            await self._server.wait_closed()
        except Exception as e:
            logger.error(f"OCPP Server error: {e}")
            raise
            
    async def _handle_connection(self, websocket: ServerConnection):
        """Handle new WebSocket connections from charging stations"""
        # Extract station ID from path (e.g., /ocpp/CS001)
        path = websocket.request.path
        station_id = path.strip("/").split("/")[-1] if "/" in path else path.strip("/")
        
        if not station_id:
            logger.warning("Connection rejected: No station ID provided")
            await websocket.close(1008, "Station ID required")
            return
            
        logger.info(f"New connection from station: {station_id}")
        
        # Create or update station record
        if station_id not in self.stations:
            self.stations[station_id] = ChargingStation(station_id=station_id)
        
        station = self.stations[station_id]
        station.websocket = websocket
        station.status = ChargingStationStatus.ONLINE
        station.connected_at = datetime.now(timezone.utc)
        
        try:
            async for message in websocket:
                await self._process_message(station_id, message)
        except ConnectionClosed as e:
            logger.info(f"Station {station_id} disconnected: {e}")
        except Exception as e:
            logger.error(f"Error handling station {station_id}: {e}")
        finally:
            station.status = ChargingStationStatus.OFFLINE
            station.websocket = None
            await self._notify_backend_disconnect(station_id)
            
    async def _process_message(self, station_id: str, raw_message: str):
        """Process incoming OCPP message"""
        try:
            message = json.loads(raw_message)
            message_type = message[0]
            message_id = message[1]
            
            if message_type == OCPPMessageType.CALL:
                action = message[2]
                payload = message[3] if len(message) > 3 else {}
                
                logger.info(f"[{station_id}] Received {action}: {json.dumps(payload)[:200]}")
                
                # Handle the message
                handler = self.message_handlers.get(action)
                if handler:
                    response = await handler(station_id, payload)
                else:
                    logger.warning(f"[{station_id}] No handler for action: {action}")
                    response = {}
                
                # Send response
                await self._send_call_result(station_id, message_id, response)
                
            elif message_type == OCPPMessageType.CALL_RESULT:
                # Handle response to our requests
                payload = message[2] if len(message) > 2 else {}
                station = self.stations.get(station_id)
                if station and message_id in station.pending_requests:
                    station.pending_requests[message_id].set_result(payload)
                    del station.pending_requests[message_id]
                    
            elif message_type == OCPPMessageType.CALL_ERROR:
                error_code = message[2] if len(message) > 2 else "UnknownError"
                error_description = message[3] if len(message) > 3 else ""
                logger.error(f"[{station_id}] Call error: {error_code} - {error_description}")
                
                station = self.stations.get(station_id)
                if station and message_id in station.pending_requests:
                    station.pending_requests[message_id].set_exception(
                        Exception(f"{error_code}: {error_description}")
                    )
                    del station.pending_requests[message_id]
                    
        except json.JSONDecodeError as e:
            logger.error(f"[{station_id}] Invalid JSON message: {e}")
        except Exception as e:
            logger.error(f"[{station_id}] Error processing message: {e}")
            
    async def _send_call_result(self, station_id: str, message_id: str, payload: dict):
        """Send CALL_RESULT response"""
        station = self.stations.get(station_id)
        if station and station.websocket:
            response = [OCPPMessageType.CALL_RESULT, message_id, payload]
            await station.websocket.send(json.dumps(response))
            logger.debug(f"[{station_id}] Sent response: {json.dumps(payload)[:200]}")
            
    async def _send_call(self, station_id: str, action: str, payload: dict, timeout: float = 30) -> dict:
        """Send CALL message to station and wait for response"""
        station = self.stations.get(station_id)
        if not station or not station.websocket:
            raise Exception(f"Station {station_id} is not connected")
            
        message_id = str(uuid.uuid4())
        message = [OCPPMessageType.CALL, message_id, action, payload]
        
        # Create future for response
        future = asyncio.get_event_loop().create_future()
        station.pending_requests[message_id] = future
        
        try:
            await station.websocket.send(json.dumps(message))
            logger.info(f"[{station_id}] Sent {action}: {json.dumps(payload)[:200]}")
            
            # Wait for response with timeout
            response = await asyncio.wait_for(future, timeout=timeout)
            return response
        except asyncio.TimeoutError:
            if message_id in station.pending_requests:
                del station.pending_requests[message_id]
            raise Exception(f"Timeout waiting for response to {action}")
            
    # ==================== OCPP Message Handlers ====================
    
    async def _handle_boot_notification(self, station_id: str, payload: dict) -> dict:
        """Handle BootNotification from charging station"""
        station = self.stations.get(station_id)
        if station:
            charging_station = payload.get("chargingStation", {})
            station.vendor = charging_station.get("vendorName", "")
            station.model = charging_station.get("model", "")
            station.serial_number = charging_station.get("serialNumber", "")
            station.firmware_version = charging_station.get("firmwareVersion", "")
            
        # Notify backend
        await self._notify_backend(
            "/ocpp/boot-notification",
            {
                "charger_id": station_id,
                "vendor": station.vendor if station else "",
                "model": station.model if station else "",
                "serial_number": station.serial_number if station else "",
                "firmware_version": station.firmware_version if station else ""
            }
        )
        
        return {
            "currentTime": datetime.now(timezone.utc).isoformat(),
            "interval": 300,  # Heartbeat interval in seconds
            "status": "Accepted"
        }
        
    async def _handle_heartbeat(self, station_id: str, payload: dict) -> dict:
        """Handle Heartbeat from charging station"""
        station = self.stations.get(station_id)
        if station:
            station.last_heartbeat = datetime.now(timezone.utc)
            
        # Notify backend
        await self._notify_backend(
            "/ocpp/heartbeat",
            {"charger_id": station_id}
        )
        
        return {
            "currentTime": datetime.now(timezone.utc).isoformat()
        }
        
    async def _handle_status_notification(self, station_id: str, payload: dict) -> dict:
        """Handle StatusNotification from charging station"""
        connector_id = payload.get("connectorId", 0)
        connector_status = payload.get("connectorStatus", "Unknown")
        evse_id = payload.get("evseId", 1)
        
        station = self.stations.get(station_id)
        if station:
            station.connectors[connector_id] = connector_status
            
        # Notify backend
        await self._notify_backend(
            "/ocpp/status-notification",
            {
                "charger_id": station_id,
                "connector_id": connector_id,
                "status": connector_status,
                "evse_id": evse_id,
                "timestamp": payload.get("timestamp", datetime.now(timezone.utc).isoformat())
            }
        )
        
        return {}  # Empty response per OCPP 2.0.1 spec
        
    async def _handle_authorize(self, station_id: str, payload: dict) -> dict:
        """Handle Authorize request from charging station"""
        id_token = payload.get("idToken", {})
        token_id = id_token.get("idToken", "")
        token_type = id_token.get("type", "ISO14443")
        
        # Check authorization with backend
        try:
            response = await self._notify_backend(
                "/ocpp/authorize",
                {
                    "charger_id": station_id,
                    "id_tag": token_id,
                    "token_type": token_type
                }
            )
            status = response.get("idTagInfo", {}).get("status", "Invalid")
        except:
            status = "Unknown"
            
        return {
            "idTokenInfo": {
                "status": status
            }
        }
        
    async def _handle_transaction_event(self, station_id: str, payload: dict) -> dict:
        """Handle TransactionEvent from charging station"""
        event_type = payload.get("eventType", "")
        transaction_info = payload.get("transactionInfo", {})
        transaction_id = transaction_info.get("transactionId", "")
        
        evse = payload.get("evse", {})
        evse_id = evse.get("id", 1)
        connector_id = evse.get("connectorId", 1)
        
        meter_value = payload.get("meterValue", [])
        
        # Calculate energy if meter values present
        energy_kwh = 0
        for mv in meter_value:
            for sampled in mv.get("sampledValue", []):
                if sampled.get("measurand", "") == "Energy.Active.Import.Register":
                    energy_kwh = float(sampled.get("value", 0)) / 1000  # Wh to kWh
        
        # Notify backend based on event type
        if event_type == "Started":
            await self._notify_backend(
                "/ocpp/start-transaction",
                {
                    "charger_id": station_id,
                    "connector_id": connector_id,
                    "id_tag": payload.get("idToken", {}).get("idToken", ""),
                    "meter_start": int(energy_kwh * 1000),
                    "timestamp": payload.get("timestamp", datetime.now(timezone.utc).isoformat())
                }
            )
        elif event_type == "Ended":
            await self._notify_backend(
                "/ocpp/stop-transaction",
                {
                    "transaction_id": transaction_id,
                    "meter_stop": int(energy_kwh * 1000),
                    "timestamp": payload.get("timestamp", datetime.now(timezone.utc).isoformat()),
                    "reason": payload.get("stoppedReason", "Local")
                }
            )
        elif event_type == "Updated":
            await self._notify_backend(
                "/ocpp/meter-values",
                {
                    "transaction_id": transaction_id,
                    "meter_value": energy_kwh,
                    "timestamp": payload.get("timestamp", datetime.now(timezone.utc).isoformat())
                }
            )
            
        return {}
        
    async def _handle_meter_values(self, station_id: str, payload: dict) -> dict:
        """Handle MeterValues from charging station (OCPP 1.6 style, still supported)"""
        connector_id = payload.get("connectorId", 0)
        transaction_id = payload.get("transactionId")
        meter_value = payload.get("meterValue", [])
        
        for mv in meter_value:
            timestamp = mv.get("timestamp", datetime.now(timezone.utc).isoformat())
            for sampled in mv.get("sampledValue", []):
                value = sampled.get("value", 0)
                measurand = sampled.get("measurand", "Energy.Active.Import.Register")
                
                await self._notify_backend(
                    "/ocpp/meter-values",
                    {
                        "transaction_id": transaction_id,
                        "meter_value": float(value) / 1000 if "Energy" in measurand else float(value),
                        "timestamp": timestamp,
                        "measurand": measurand
                    }
                )
                
        return {}
        
    async def _handle_firmware_status(self, station_id: str, payload: dict) -> dict:
        """Handle FirmwareStatusNotification"""
        status = payload.get("status", "")
        logger.info(f"[{station_id}] Firmware status: {status}")
        return {}
        
    async def _handle_security_event(self, station_id: str, payload: dict) -> dict:
        """Handle SecurityEventNotification"""
        event_type = payload.get("type", "")
        timestamp = payload.get("timestamp", "")
        logger.warning(f"[{station_id}] Security event: {event_type} at {timestamp}")
        return {}
        
    # ==================== Backend Communication ====================
    
    async def _notify_backend(self, endpoint: str, data: dict) -> dict:
        """Send notification to backend API"""
        url = f"{self.backend_url}{endpoint}"
        headers = {"Content-Type": "application/json"}
        
        if self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"
            
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=data, headers=headers, timeout=10) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        logger.warning(f"Backend returned {response.status} for {endpoint}")
                        return {}
        except Exception as e:
            logger.error(f"Failed to notify backend {endpoint}: {e}")
            return {}
            
    async def _notify_backend_disconnect(self, station_id: str):
        """Notify backend when station disconnects"""
        await self._notify_backend(
            "/ocpp/disconnect",
            {"charger_id": station_id}
        )
        
    # ==================== Platform Commands (CSMS -> Charger) ====================
    
    async def remote_start_transaction(
        self,
        station_id: str,
        id_token: str,
        evse_id: int = 1,
        connector_id: int = 1
    ) -> dict:
        """Send RemoteStartTransaction to charging station"""
        payload = {
            "idToken": {
                "idToken": id_token,
                "type": "Central"
            },
            "evseId": evse_id
        }
        return await self._send_call(station_id, OCPPAction.REQUEST_START_TRANSACTION.value, payload)
        
    async def remote_stop_transaction(self, station_id: str, transaction_id: str) -> dict:
        """Send RemoteStopTransaction to charging station"""
        payload = {
            "transactionId": transaction_id
        }
        return await self._send_call(station_id, OCPPAction.REQUEST_STOP_TRANSACTION.value, payload)
        
    async def reset_station(self, station_id: str, reset_type: str = "Immediate") -> dict:
        """Send Reset command to charging station"""
        payload = {
            "type": reset_type
        }
        return await self._send_call(station_id, OCPPAction.RESET.value, payload)
        
    async def change_availability(
        self,
        station_id: str,
        operative: bool,
        evse_id: Optional[int] = None,
        connector_id: Optional[int] = None
    ) -> dict:
        """Change availability of station/EVSE/connector"""
        payload = {
            "operationalStatus": "Operative" if operative else "Inoperative"
        }
        if evse_id is not None:
            payload["evse"] = {"id": evse_id}
            if connector_id is not None:
                payload["evse"]["connectorId"] = connector_id
                
        return await self._send_call(station_id, OCPPAction.CHANGE_AVAILABILITY.value, payload)
        
    async def unlock_connector(self, station_id: str, evse_id: int, connector_id: int) -> dict:
        """Unlock a connector"""
        payload = {
            "evseId": evse_id,
            "connectorId": connector_id
        }
        return await self._send_call(station_id, OCPPAction.UNLOCK_CONNECTOR.value, payload)
        
    async def trigger_message(self, station_id: str, requested_message: str, evse_id: Optional[int] = None) -> dict:
        """Trigger a message from the charging station"""
        payload = {
            "requestedMessage": requested_message
        }
        if evse_id is not None:
            payload["evse"] = {"id": evse_id}
            
        return await self._send_call(station_id, OCPPAction.TRIGGER_MESSAGE.value, payload)
        
    async def clear_cache(self, station_id: str) -> dict:
        """Clear authorization cache on charging station"""
        return await self._send_call(station_id, OCPPAction.CLEAR_CACHE.value, {})
        
    # ==================== Status Methods ====================
    
    def get_connected_stations(self) -> list:
        """Get list of all connected stations"""
        result = []
        for station_id, station in self.stations.items():
            result.append({
                "station_id": station_id,
                "vendor": station.vendor,
                "model": station.model,
                "serial_number": station.serial_number,
                "firmware_version": station.firmware_version,
                "status": station.status.value,
                "last_heartbeat": station.last_heartbeat.isoformat() if station.last_heartbeat else None,
                "connectors": station.connectors,
                "connected_at": station.connected_at.isoformat() if station.connected_at else None,
                "is_connected": station.websocket is not None
            })
        return result
        
    def get_station_status(self, station_id: str) -> Optional[dict]:
        """Get status of a specific station"""
        station = self.stations.get(station_id)
        if not station:
            return None
            
        return {
            "station_id": station_id,
            "vendor": station.vendor,
            "model": station.model,
            "serial_number": station.serial_number,
            "firmware_version": station.firmware_version,
            "status": station.status.value,
            "last_heartbeat": station.last_heartbeat.isoformat() if station.last_heartbeat else None,
            "connectors": station.connectors,
            "connected_at": station.connected_at.isoformat() if station.connected_at else None,
            "is_connected": station.websocket is not None
        }


# Global server instance
ocpp_server: Optional[OCPPServer] = None


def get_ocpp_server() -> OCPPServer:
    """Get or create the OCPP server instance"""
    global ocpp_server
    if ocpp_server is None:
        ocpp_server = OCPPServer(
            host="0.0.0.0",
            port=int(os.environ.get("OCPP_PORT", "9000")),
            backend_url=os.environ.get("BACKEND_URL", "http://localhost:8001/api"),
            auth_token=os.environ.get("OCPP_AUTH_TOKEN", None)
        )
    return ocpp_server


async def main():
    """Main entry point for standalone OCPP server"""
    server = get_ocpp_server()
    await server.start()


if __name__ == "__main__":
    asyncio.run(main())
