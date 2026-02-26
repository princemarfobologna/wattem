"""
Plug & Charge (ISO 15118) Module
================================
This module implements Plug & Charge support for seamless EV charging authorization.

ISO 15118 enables automatic authentication when an EV is connected to a charger,
using certificate-based TLS communication between the vehicle and charging station.

Key Components:
- Contract Certificate Pool (CCP) - stores vehicle contract certificates
- Provisioning Certificate Authority (PCA) - manages certificate lifecycle
- Certificate management for EVs and EMSPs

Reference: ISO 15118-2:2016, ISO 15118-20:2022
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
from enum import Enum
import uuid
import hashlib
import base64
import logging
import os

logger = logging.getLogger("PlugAndCharge")

# Configuration
PNC_ENABLED = os.environ.get("PNC_ENABLED", "true").lower() == "true"

# Create router
pnc_router = APIRouter(prefix="/pnc", tags=["Plug & Charge"])


# ==================== Enums ====================

class CertificateStatus(str, Enum):
    VALID = "valid"
    EXPIRED = "expired"
    REVOKED = "revoked"
    PENDING = "pending"

class AuthorizationStatus(str, Enum):
    ACCEPTED = "Accepted"
    REJECTED = "Rejected"
    PENDING = "Pending"
    EXPIRED = "Expired"

class ContractType(str, Enum):
    EV_CONTRACT = "ev_contract"
    EMSP_CONTRACT = "emsp_contract"


# ==================== Models ====================

class Certificate(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    certificate_type: str
    subject: str
    issuer: str
    serial_number: str
    valid_from: str
    valid_to: str
    status: CertificateStatus = CertificateStatus.VALID
    public_key_hash: Optional[str] = None
    emaid: Optional[str] = None  # eMobility Account Identifier
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class ContractCertificate(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    emaid: str  # eMobility Account Identifier (e.g., MAWTS123456789)
    contract_id: str
    certificate: Certificate
    provisioning_certificate_id: Optional[str] = None
    user_id: Optional[str] = None
    status: CertificateStatus = CertificateStatus.VALID
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class EVAuthorizationRequest(BaseModel):
    evcc_id: str  # EV Communication Controller ID
    emaid: Optional[str] = None
    contract_certificate_chain: Optional[str] = None  # Base64 encoded certificate chain
    station_id: str
    connector_id: str

class EVAuthorizationResponse(BaseModel):
    status: AuthorizationStatus
    message: str
    session_id: Optional[str] = None
    auth_token: Optional[str] = None
    expiry: Optional[str] = None

class PlugAndChargeStatus(BaseModel):
    enabled: bool
    registered_vehicles: int
    active_certificates: int
    pending_requests: int


# ==================== Certificate Helper Functions ====================

def generate_emaid(country_code: str = "MA", provider_id: str = "WTS") -> str:
    """Generate eMobility Account Identifier (EMAID)"""
    # Format: CC-PPP-CCCCCCCC-X (Country-Provider-ContractID-Checksum)
    contract_id = str(uuid.uuid4())[:9].upper().replace("-", "")
    base = f"{country_code}{provider_id}{contract_id}"
    
    # Simple checksum (in production, use ISO 15118 checksum algorithm)
    checksum = sum(ord(c) for c in base) % 36
    check_char = chr(ord('A') + checksum) if checksum >= 10 else str(checksum)
    
    return f"{country_code}-{provider_id}-{contract_id}-{check_char}"

def generate_certificate_hash(certificate_data: str) -> str:
    """Generate SHA-256 hash of certificate for identification"""
    return hashlib.sha256(certificate_data.encode()).hexdigest()[:32]

def validate_certificate_chain(chain: str) -> bool:
    """Validate certificate chain (simplified for demo)"""
    try:
        decoded = base64.b64decode(chain)
        return len(decoded) > 100  # Basic length check
    except:
        return False


# ==================== API Endpoints ====================

@pnc_router.get("/status", response_model=PlugAndChargeStatus)
async def get_pnc_status():
    """Get Plug & Charge service status"""
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    # Count registered certificates
    active_certs = await db.pnc_certificates.count_documents({"status": "valid"})
    pending = await db.pnc_certificates.count_documents({"status": "pending"})
    
    client.close()
    
    return PlugAndChargeStatus(
        enabled=PNC_ENABLED,
        registered_vehicles=active_certs,
        active_certificates=active_certs,
        pending_requests=pending
    )

@pnc_router.post("/authorize", response_model=EVAuthorizationResponse)
async def authorize_ev(request: EVAuthorizationRequest):
    """
    Authorize EV for Plug & Charge session
    
    This endpoint is called by the charging station when an EV connects
    and presents its contract certificate for ISO 15118 authentication.
    """
    logger.info(f"PnC authorization request: EVCC={request.evcc_id}, EMAID={request.emaid}")
    
    if not PNC_ENABLED:
        return EVAuthorizationResponse(
            status=AuthorizationStatus.REJECTED,
            message="Plug & Charge is not enabled"
        )
    
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    try:
        # Look up contract by EMAID or EVCC ID
        contract = None
        
        if request.emaid:
            contract = await db.pnc_certificates.find_one({
                "emaid": request.emaid,
                "status": "valid"
            }, {"_id": 0})
        
        if not contract and request.evcc_id:
            contract = await db.pnc_certificates.find_one({
                "evcc_id": request.evcc_id,
                "status": "valid"
            }, {"_id": 0})
        
        # If certificate chain is provided, validate it
        if request.contract_certificate_chain:
            if not validate_certificate_chain(request.contract_certificate_chain):
                return EVAuthorizationResponse(
                    status=AuthorizationStatus.REJECTED,
                    message="Invalid certificate chain"
                )
            
            # Auto-register new certificate for demo
            if not contract:
                new_emaid = request.emaid or generate_emaid()
                contract = {
                    "id": str(uuid.uuid4()),
                    "evcc_id": request.evcc_id,
                    "emaid": new_emaid,
                    "certificate_hash": generate_certificate_hash(request.contract_certificate_chain),
                    "status": "valid",
                    "valid_from": datetime.now(timezone.utc).isoformat(),
                    "valid_to": (datetime.now(timezone.utc) + timedelta(days=365)).isoformat(),
                    "created_at": datetime.now(timezone.utc).isoformat()
                }
                await db.pnc_certificates.insert_one(contract)
                logger.info(f"Auto-registered new PnC certificate: {new_emaid}")
        
        if contract:
            # Check certificate validity
            valid_to = contract.get("valid_to", "")
            if valid_to:
                try:
                    expiry = datetime.fromisoformat(valid_to.replace("Z", "+00:00"))
                    if expiry < datetime.now(timezone.utc):
                        return EVAuthorizationResponse(
                            status=AuthorizationStatus.EXPIRED,
                            message="Contract certificate has expired"
                        )
                except:
                    pass
            
            # Create charging session
            session_id = str(uuid.uuid4())
            auth_token = str(uuid.uuid4())[:16]
            
            # Record authorization
            await db.pnc_authorizations.insert_one({
                "id": str(uuid.uuid4()),
                "session_id": session_id,
                "emaid": contract.get("emaid"),
                "evcc_id": request.evcc_id,
                "station_id": request.station_id,
                "connector_id": request.connector_id,
                "auth_token": auth_token,
                "status": "authorized",
                "created_at": datetime.now(timezone.utc).isoformat()
            })
            
            logger.info(f"PnC authorization granted: session={session_id}")
            
            return EVAuthorizationResponse(
                status=AuthorizationStatus.ACCEPTED,
                message="Plug & Charge authorization successful",
                session_id=session_id,
                auth_token=auth_token,
                expiry=(datetime.now(timezone.utc) + timedelta(hours=8)).isoformat()
            )
        
        # No valid contract found
        return EVAuthorizationResponse(
            status=AuthorizationStatus.REJECTED,
            message="No valid contract certificate found"
        )
        
    finally:
        client.close()

@pnc_router.post("/register")
async def register_contract_certificate(
    user_id: str,
    vehicle_vin: Optional[str] = None,
    evcc_id: Optional[str] = None
):
    """
    Register a new contract certificate for Plug & Charge
    
    This endpoint is used by the mobile app to register a user's vehicle
    for Plug & Charge functionality.
    """
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    try:
        # Check if user exists
        user = await db.users.find_one({"id": user_id}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Generate new EMAID
        emaid = generate_emaid()
        
        # Create contract certificate record
        certificate = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "emaid": emaid,
            "evcc_id": evcc_id,
            "vehicle_vin": vehicle_vin,
            "status": "valid",
            "valid_from": datetime.now(timezone.utc).isoformat(),
            "valid_to": (datetime.now(timezone.utc) + timedelta(days=365)).isoformat(),
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.pnc_certificates.insert_one(certificate)
        
        logger.info(f"Registered new PnC certificate for user {user_id}: {emaid}")
        
        return {
            "message": "Plug & Charge certificate registered",
            "emaid": emaid,
            "valid_to": certificate["valid_to"],
            "status": "active"
        }
        
    finally:
        client.close()

@pnc_router.get("/certificates/{user_id}")
async def get_user_certificates(user_id: str):
    """Get all Plug & Charge certificates for a user"""
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    certificates = await db.pnc_certificates.find(
        {"user_id": user_id},
        {"_id": 0}
    ).to_list(100)
    
    client.close()
    
    return {
        "user_id": user_id,
        "certificates": certificates,
        "total": len(certificates)
    }

@pnc_router.delete("/certificates/{certificate_id}")
async def revoke_certificate(certificate_id: str):
    """Revoke a Plug & Charge certificate"""
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    result = await db.pnc_certificates.update_one(
        {"id": certificate_id},
        {"$set": {
            "status": "revoked",
            "revoked_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    client.close()
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Certificate not found")
    
    logger.info(f"Revoked PnC certificate: {certificate_id}")
    
    return {"message": "Certificate revoked", "certificate_id": certificate_id}

@pnc_router.get("/authorizations")
async def get_pnc_authorizations(
    station_id: Optional[str] = None,
    limit: int = 50
):
    """Get recent Plug & Charge authorizations"""
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    query = {}
    if station_id:
        query["station_id"] = station_id
    
    authorizations = await db.pnc_authorizations.find(
        query,
        {"_id": 0}
    ).sort("created_at", -1).limit(limit).to_list(limit)
    
    client.close()
    
    return {
        "authorizations": authorizations,
        "total": len(authorizations)
    }


# ==================== OCPP Integration ====================

async def handle_iso15118_authorize(evcc_id: str, certificate_hash: str) -> dict:
    """
    Handle ISO 15118 authorization from OCPP message
    
    This function is called by the OCPP server when receiving
    an Authorize request with ISO 15118 credentials.
    """
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    try:
        # Look up certificate by hash
        cert = await db.pnc_certificates.find_one({
            "$or": [
                {"certificate_hash": certificate_hash},
                {"evcc_id": evcc_id}
            ],
            "status": "valid"
        })
        
        if cert:
            return {
                "idTagInfo": {
                    "status": "Accepted",
                    "expiryDate": cert.get("valid_to"),
                    "parentIdTag": cert.get("emaid")
                }
            }
        
        return {
            "idTagInfo": {
                "status": "Invalid"
            }
        }
        
    finally:
        client.close()
