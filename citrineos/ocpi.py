"""
OCPI 2.2.1 Module - EV Charging Roaming Protocol
=================================================
This module implements the OCPI (Open Charge Point Interface) 2.2.1 protocol
for enabling roaming between different EV charging networks.

Modules implemented:
- Versions: Protocol version negotiation
- Credentials: Platform authentication
- Locations: Charging station data exchange
- Sessions: Real-time charging session tracking
- Tariffs: Pricing information
- Tokens: Driver authorization
- CDRs: Charge Detail Records for billing

Reference: https://evroaming.org/wp-content/uploads/2024/11/OCPI-2.2.1-d2.pdf
"""

from fastapi import APIRouter, HTTPException, Depends, Header, Request
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from enum import Enum
import uuid
import hmac
import hashlib
import logging
import os

logger = logging.getLogger("OCPI")

# OCPI Configuration
OCPI_VERSION = "2.2.1"
OCPI_PARTY_ID = os.environ.get("OCPI_PARTY_ID", "WTS")  # 3 char party ID
OCPI_COUNTRY_CODE = os.environ.get("OCPI_COUNTRY_CODE", "MA")  # ISO 3166-1 alpha-2
OCPI_BASE_URL = os.environ.get("OCPI_BASE_URL", "")

# Create router
ocpi_router = APIRouter(prefix="/ocpi", tags=["OCPI Roaming"])


# ==================== Enums ====================

class ConnectorType(str, Enum):
    CHADEMO = "CHADEMO"
    IEC_62196_T1 = "IEC_62196_T1"  # Type 1
    IEC_62196_T1_COMBO = "IEC_62196_T1_COMBO"  # CCS1
    IEC_62196_T2 = "IEC_62196_T2"  # Type 2
    IEC_62196_T2_COMBO = "IEC_62196_T2_COMBO"  # CCS2
    TESLA_S = "TESLA_S"
    TESLA_R = "TESLA_R"

class ConnectorFormat(str, Enum):
    SOCKET = "SOCKET"
    CABLE = "CABLE"

class PowerType(str, Enum):
    AC_1_PHASE = "AC_1_PHASE"
    AC_3_PHASE = "AC_3_PHASE"
    DC = "DC"

class Status(str, Enum):
    AVAILABLE = "AVAILABLE"
    BLOCKED = "BLOCKED"
    CHARGING = "CHARGING"
    INOPERATIVE = "INOPERATIVE"
    OUTOFORDER = "OUTOFORDER"
    PLANNED = "PLANNED"
    REMOVED = "REMOVED"
    RESERVED = "RESERVED"
    UNKNOWN = "UNKNOWN"

class SessionStatus(str, Enum):
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"
    INVALID = "INVALID"
    PENDING = "PENDING"

class TokenType(str, Enum):
    AD_HOC_USER = "AD_HOC_USER"
    APP_USER = "APP_USER"
    OTHER = "OTHER"
    RFID = "RFID"

class AuthMethod(str, Enum):
    AUTH_REQUEST = "AUTH_REQUEST"
    COMMAND = "COMMAND"
    WHITELIST = "WHITELIST"


# ==================== Models ====================

class OCPIResponse(BaseModel):
    data: Any = None
    status_code: int = 1000
    status_message: str = "Success"
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class GeoLocation(BaseModel):
    latitude: float
    longitude: float

class DisplayText(BaseModel):
    language: str = "en"
    text: str

class Image(BaseModel):
    url: str
    thumbnail: Optional[str] = None
    category: str = "CHARGER"
    type: str = "jpeg"
    width: Optional[int] = None
    height: Optional[int] = None

class BusinessDetails(BaseModel):
    name: str
    website: Optional[str] = None
    logo: Optional[Image] = None

class OCPIConnector(BaseModel):
    id: str
    standard: ConnectorType
    format: ConnectorFormat
    power_type: PowerType
    max_voltage: int
    max_amperage: int
    max_electric_power: int
    last_updated: str

class EVSE(BaseModel):
    uid: str
    evse_id: str
    status: Status
    connectors: List[OCPIConnector]
    floor_level: Optional[str] = None
    physical_reference: Optional[str] = None
    directions: Optional[List[DisplayText]] = None
    last_updated: str

class OCPILocation(BaseModel):
    country_code: str
    party_id: str
    id: str
    publish: bool = True
    name: str
    address: str
    city: str
    postal_code: Optional[str] = None
    country: str
    coordinates: GeoLocation
    evses: List[EVSE]
    operator: Optional[BusinessDetails] = None
    opening_times: Optional[Dict[str, Any]] = None
    last_updated: str

class TariffElement(BaseModel):
    price_components: List[Dict[str, Any]]

class OCPITariff(BaseModel):
    country_code: str
    party_id: str
    id: str
    currency: str
    elements: List[TariffElement]
    last_updated: str

class OCPISession(BaseModel):
    country_code: str
    party_id: str
    id: str
    start_date_time: str
    end_date_time: Optional[str] = None
    kwh: float
    cdr_token: Dict[str, Any]
    auth_method: AuthMethod
    location_id: str
    evse_uid: str
    connector_id: str
    currency: str
    total_cost: Optional[float] = None
    status: SessionStatus
    last_updated: str

class OCPIToken(BaseModel):
    country_code: str
    party_id: str
    uid: str
    type: TokenType
    contract_id: str
    issuer: str
    valid: bool
    whitelist: str = "ALLOWED"
    language: str = "en"
    last_updated: str

class OCPICDR(BaseModel):
    country_code: str
    party_id: str
    id: str
    start_date_time: str
    end_date_time: str
    session_id: str
    cdr_token: Dict[str, Any]
    auth_method: AuthMethod
    location: Dict[str, Any]
    currency: str
    tariffs: List[Dict[str, Any]]
    total_cost: float
    total_energy: float
    total_time: float
    last_updated: str


# ==================== Auth ====================

async def verify_ocpi_token(authorization: str = Header(None)):
    """Verify OCPI authorization token"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header required")
    
    if not authorization.startswith("Token "):
        raise HTTPException(status_code=401, detail="Invalid authorization format")
    
    token = authorization[6:]  # Remove "Token " prefix
    
    # In production, verify token against stored credentials
    # For now, accept any properly formatted token
    if len(token) < 32:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    return token


# ==================== Versions Endpoint ====================

@ocpi_router.get("/versions")
async def get_versions():
    """OCPI Versions endpoint - returns supported versions"""
    base_url = OCPI_BASE_URL or "https://your-server.com/api/ocpi"
    
    return OCPIResponse(
        data=[
            {
                "version": "2.2.1",
                "url": f"{base_url}/2.2.1"
            }
        ]
    )

@ocpi_router.get("/2.2.1")
async def get_version_details():
    """Get details of OCPI 2.2.1 endpoints"""
    base_url = OCPI_BASE_URL or "https://your-server.com/api/ocpi"
    
    return OCPIResponse(
        data={
            "version": "2.2.1",
            "endpoints": [
                {"identifier": "credentials", "url": f"{base_url}/2.2.1/credentials"},
                {"identifier": "locations", "url": f"{base_url}/2.2.1/locations"},
                {"identifier": "sessions", "url": f"{base_url}/2.2.1/sessions"},
                {"identifier": "tariffs", "url": f"{base_url}/2.2.1/tariffs"},
                {"identifier": "tokens", "url": f"{base_url}/2.2.1/tokens"},
                {"identifier": "cdrs", "url": f"{base_url}/2.2.1/cdrs"},
            ]
        }
    )


# ==================== Credentials ====================

@ocpi_router.get("/2.2.1/credentials")
async def get_credentials():
    """Get OCPI credentials"""
    base_url = OCPI_BASE_URL or "https://your-server.com/api/ocpi"
    
    return OCPIResponse(
        data={
            "token": str(uuid.uuid4()),  # Generate new token for handshake
            "url": f"{base_url}/versions",
            "business_details": {
                "name": "WATTSC Morocco",
                "website": "https://wattsc.ma",
                "logo": {
                    "url": "https://wattsc.ma/logo.png",
                    "category": "OPERATOR",
                    "type": "png"
                }
            },
            "party_id": OCPI_PARTY_ID,
            "country_code": OCPI_COUNTRY_CODE
        }
    )

@ocpi_router.post("/2.2.1/credentials")
async def register_credentials(credentials: Dict[str, Any], token: str = Depends(verify_ocpi_token)):
    """Register/update OCPI credentials from partner"""
    logger.info(f"Received credentials registration: {credentials.get('party_id')}")
    
    # Store partner credentials in database
    # In production, save to db.ocpi_partners collection
    
    return OCPIResponse(
        data={
            "token": str(uuid.uuid4()),
            "url": f"{OCPI_BASE_URL}/versions",
            "business_details": {
                "name": "WATTSC Morocco",
                "website": "https://wattsc.ma"
            },
            "party_id": OCPI_PARTY_ID,
            "country_code": OCPI_COUNTRY_CODE
        }
    )


# ==================== Locations (CPO Module) ====================

@ocpi_router.get("/2.2.1/locations")
async def get_locations(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    offset: int = 0,
    limit: int = 100,
    token: str = Depends(verify_ocpi_token)
):
    """Get all locations (charging stations) in OCPI format"""
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    # Query stations
    query = {}
    if date_from:
        query["updated_at"] = {"$gte": date_from}
    if date_to:
        query["updated_at"] = {**query.get("updated_at", {}), "$lte": date_to}
    
    stations = await db.stations.find(query, {"_id": 0}).skip(offset).limit(limit).to_list(limit)
    
    # Convert to OCPI format
    locations = []
    for station in stations:
        evses = []
        for i, connector in enumerate(station.get("connectors", [])):
            # Map internal connector type to OCPI
            connector_type = ConnectorType.IEC_62196_T2  # Default
            if "CCS" in connector.get("connector_type", ""):
                connector_type = ConnectorType.IEC_62196_T2_COMBO
            elif "CHAdeMO" in connector.get("connector_type", ""):
                connector_type = ConnectorType.CHADEMO
            
            evses.append({
                "uid": connector.get("id", str(i+1)),
                "evse_id": f"{OCPI_COUNTRY_CODE}*{OCPI_PARTY_ID}*E{station['id'][:8]}*{i+1}",
                "status": "AVAILABLE" if connector.get("status") == "available" else "CHARGING" if connector.get("status") == "charging" else "UNKNOWN",
                "connectors": [{
                    "id": "1",
                    "standard": connector_type.value,
                    "format": "CABLE",
                    "power_type": "DC" if connector.get("power_kw", 0) > 22 else "AC_3_PHASE",
                    "max_voltage": 400,
                    "max_amperage": int(connector.get("power_kw", 22) * 1000 / 400),
                    "max_electric_power": int(connector.get("power_kw", 22) * 1000),
                    "last_updated": station.get("updated_at", datetime.now(timezone.utc).isoformat())
                }],
                "last_updated": station.get("updated_at", datetime.now(timezone.utc).isoformat())
            })
        
        location = {
            "country_code": OCPI_COUNTRY_CODE,
            "party_id": OCPI_PARTY_ID,
            "id": station["id"],
            "publish": True,
            "name": station.get("name", "Charging Station"),
            "address": station.get("address", ""),
            "city": station.get("city", ""),
            "country": station.get("country", "Morocco"),
            "coordinates": {
                "latitude": station.get("location", {}).get("coordinates", [0, 0])[1],
                "longitude": station.get("location", {}).get("coordinates", [0, 0])[0]
            },
            "evses": evses,
            "operator": {
                "name": station.get("operator_name", "WATTSC")
            },
            "last_updated": station.get("updated_at", datetime.now(timezone.utc).isoformat())
        }
        locations.append(location)
    
    client.close()
    
    return OCPIResponse(data=locations)

@ocpi_router.get("/2.2.1/locations/{location_id}")
async def get_location(location_id: str, token: str = Depends(verify_ocpi_token)):
    """Get a specific location"""
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    station = await db.stations.find_one({"id": location_id}, {"_id": 0})
    
    client.close()
    
    if not station:
        return OCPIResponse(
            status_code=2004,
            status_message="Location not found"
        )
    
    # Return single location (conversion similar to above)
    return OCPIResponse(data={
        "country_code": OCPI_COUNTRY_CODE,
        "party_id": OCPI_PARTY_ID,
        "id": station["id"],
        "name": station.get("name", ""),
        "address": station.get("address", ""),
        "city": station.get("city", ""),
        "country": "Morocco",
        "coordinates": {
            "latitude": station.get("location", {}).get("coordinates", [0, 0])[1],
            "longitude": station.get("location", {}).get("coordinates", [0, 0])[0]
        },
        "last_updated": station.get("updated_at", datetime.now(timezone.utc).isoformat())
    })


# ==================== Sessions ====================

@ocpi_router.get("/2.2.1/sessions")
async def get_sessions(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    offset: int = 0,
    limit: int = 100,
    token: str = Depends(verify_ocpi_token)
):
    """Get charging sessions in OCPI format"""
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    query = {}
    if date_from:
        query["start_time"] = {"$gte": date_from}
    
    sessions = await db.sessions.find(query, {"_id": 0}).skip(offset).limit(limit).to_list(limit)
    
    ocpi_sessions = []
    for session in sessions:
        ocpi_sessions.append({
            "country_code": OCPI_COUNTRY_CODE,
            "party_id": OCPI_PARTY_ID,
            "id": session["id"],
            "start_date_time": session.get("start_time", ""),
            "end_date_time": session.get("end_time"),
            "kwh": session.get("energy_delivered_kwh", 0),
            "cdr_token": {
                "uid": session.get("user_id", ""),
                "type": "APP_USER"
            },
            "auth_method": "AUTH_REQUEST",
            "location_id": session.get("station_id", ""),
            "evse_uid": session.get("connector_id", ""),
            "connector_id": "1",
            "currency": "MAD",
            "total_cost": session.get("total_amount", 0),
            "status": "COMPLETED" if session.get("status") == "completed" else "ACTIVE",
            "last_updated": session.get("updated_at", datetime.now(timezone.utc).isoformat())
        })
    
    client.close()
    
    return OCPIResponse(data=ocpi_sessions)


# ==================== Tariffs ====================

@ocpi_router.get("/2.2.1/tariffs")
async def get_tariffs(token: str = Depends(verify_ocpi_token)):
    """Get tariff information"""
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    # Get unique pricing from stations
    stations = await db.stations.find({}, {"_id": 0, "pricing": 1, "id": 1}).to_list(1000)
    
    tariffs = []
    seen_prices = set()
    
    for station in stations:
        pricing = station.get("pricing", {})
        price_key = f"{pricing.get('price_per_kwh', 0)}-{pricing.get('currency', 'MAD')}"
        
        if price_key not in seen_prices:
            seen_prices.add(price_key)
            tariffs.append({
                "country_code": OCPI_COUNTRY_CODE,
                "party_id": OCPI_PARTY_ID,
                "id": f"TARIFF-{len(tariffs)+1}",
                "currency": pricing.get("currency", "MAD"),
                "elements": [{
                    "price_components": [{
                        "type": "ENERGY",
                        "price": pricing.get("price_per_kwh", 2.5),
                        "step_size": 1
                    }]
                }],
                "last_updated": datetime.now(timezone.utc).isoformat()
            })
    
    client.close()
    
    return OCPIResponse(data=tariffs)


# ==================== Tokens (eMSP Module) ====================

@ocpi_router.post("/2.2.1/tokens/{country_code}/{party_id}/{token_uid}/authorize")
async def authorize_token(
    country_code: str,
    party_id: str,
    token_uid: str,
    location_id: Optional[str] = None,
    token: str = Depends(verify_ocpi_token)
):
    """Authorize a roaming token from partner network"""
    logger.info(f"Authorization request for token {token_uid} from {country_code}-{party_id}")
    
    # In production, query partner system or local cache
    # For now, return authorized for valid format tokens
    
    return OCPIResponse(
        data={
            "allowed": "ALLOWED",
            "token": {
                "country_code": country_code,
                "party_id": party_id,
                "uid": token_uid,
                "type": "APP_USER",
                "contract_id": f"{country_code}{party_id}{token_uid[:10]}",
                "issuer": party_id,
                "valid": True,
                "whitelist": "ALLOWED",
                "last_updated": datetime.now(timezone.utc).isoformat()
            },
            "location": {"id": location_id} if location_id else None
        }
    )


# ==================== CDRs (Charge Detail Records) ====================

@ocpi_router.get("/2.2.1/cdrs")
async def get_cdrs(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    offset: int = 0,
    limit: int = 100,
    token: str = Depends(verify_ocpi_token)
):
    """Get Charge Detail Records for billing reconciliation"""
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    # Get completed sessions as CDRs
    query = {"status": "completed"}
    if date_from:
        query["end_time"] = {"$gte": date_from}
    
    sessions = await db.sessions.find(query, {"_id": 0}).skip(offset).limit(limit).to_list(limit)
    
    cdrs = []
    for session in sessions:
        # Get station for location data
        station = await db.stations.find_one({"id": session.get("station_id")}, {"_id": 0, "name": 1, "address": 1})
        
        cdrs.append({
            "country_code": OCPI_COUNTRY_CODE,
            "party_id": OCPI_PARTY_ID,
            "id": f"CDR-{session['id']}",
            "start_date_time": session.get("start_time", ""),
            "end_date_time": session.get("end_time", ""),
            "session_id": session["id"],
            "cdr_token": {
                "uid": session.get("user_id", ""),
                "type": "APP_USER",
                "contract_id": f"{OCPI_COUNTRY_CODE}{OCPI_PARTY_ID}{session.get('user_id', '')[:8]}"
            },
            "auth_method": "AUTH_REQUEST",
            "location": {
                "id": session.get("station_id", ""),
                "name": station.get("name", "") if station else "",
                "address": station.get("address", "") if station else ""
            },
            "currency": "MAD",
            "tariffs": [{
                "currency": "MAD",
                "elements": [{
                    "price_components": [{
                        "type": "ENERGY",
                        "price": session.get("price_per_kwh", 2.5),
                        "step_size": 1
                    }]
                }]
            }],
            "total_cost": session.get("total_amount", 0),
            "total_energy": session.get("energy_delivered_kwh", 0),
            "total_time": session.get("duration_minutes", 0) / 60 if session.get("duration_minutes") else 0,
            "last_updated": session.get("updated_at", datetime.now(timezone.utc).isoformat())
        })
    
    client.close()
    
    return OCPIResponse(data=cdrs)


# ==================== Commands (eMSP -> CPO) ====================

@ocpi_router.post("/2.2.1/commands/START_SESSION")
async def start_session_command(
    token_uid: str,
    location_id: str,
    evse_uid: str,
    token: str = Depends(verify_ocpi_token)
):
    """Remote start session command from eMSP"""
    logger.info(f"Remote start command: token={token_uid}, location={location_id}, evse={evse_uid}")
    
    # This would integrate with CitrineOS/OCPP to actually start the session
    # For now, return acknowledgment
    
    return OCPIResponse(
        data={
            "result": "ACCEPTED",
            "timeout": 30,
            "message": "Start session command accepted"
        }
    )

@ocpi_router.post("/2.2.1/commands/STOP_SESSION")
async def stop_session_command(
    session_id: str,
    token: str = Depends(verify_ocpi_token)
):
    """Remote stop session command from eMSP"""
    logger.info(f"Remote stop command: session={session_id}")
    
    return OCPIResponse(
        data={
            "result": "ACCEPTED",
            "timeout": 30,
            "message": "Stop session command accepted"
        }
    )
