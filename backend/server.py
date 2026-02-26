from fastapi import FastAPI, APIRouter, HTTPException, Depends, status, Query, WebSocket, WebSocketDisconnect, Request, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
from passlib.context import CryptContext
from jose import JWTError, jwt
import json
import asyncio
from enum import Enum
import math
import qrcode
import io
import base64

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'wattsc-ev-cpms-secret-key-change-in-production')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Security
security = HTTPBearer()

# Stripe Configuration
STRIPE_API_KEY = os.environ.get('STRIPE_API_KEY', 'sk_test_emergent')

# Emergent LLM Key
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY', 'sk-emergent-0B65c97Ed0d81B4E3B')

# CMI Configuration
CMI_MERCHANT_ID = os.environ.get('CMI_MERCHANT_ID', '')
CMI_STORE_KEY = os.environ.get('CMI_STORE_KEY', '')

# Create the main app
app = FastAPI(title="WATTSC EV CPMS API", version="1.0.0")

# Create routers
api_router = APIRouter(prefix="/api")
auth_router = APIRouter(prefix="/auth", tags=["Authentication"])
stations_router = APIRouter(prefix="/stations", tags=["Stations"])
sessions_router = APIRouter(prefix="/sessions", tags=["Sessions"])
payments_router = APIRouter(prefix="/payments", tags=["Payments"])
subscriptions_router = APIRouter(prefix="/subscriptions", tags=["Subscriptions"])
users_router = APIRouter(prefix="/users", tags=["Users"])
admin_router = APIRouter(prefix="/admin", tags=["Admin"])
ai_router = APIRouter(prefix="/ai", tags=["AI"])
qr_router = APIRouter(prefix="/qr", tags=["QR Code"])
reservations_router = APIRouter(prefix="/reservations", tags=["Reservations"])
ocpp_router = APIRouter(prefix="/ocpp", tags=["OCPP / CitrineOS"])
webhooks_router = APIRouter(prefix="/webhooks", tags=["Webhooks"])

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ============== ENUMS ==============
class UserRole(str, Enum):
    DRIVER = "driver"
    CPO = "cpo"  # Charging Point Operator
    ADMIN = "admin"
    OPERATOR = "operator"

class ConnectorType(str, Enum):
    TYPE1 = "Type1"
    TYPE2 = "Type2"
    CCS1 = "CCS1"
    CCS2 = "CCS2"
    CHADEMO = "CHAdeMO"
    TESLA = "Tesla"

class ConnectorStatus(str, Enum):
    AVAILABLE = "available"
    CHARGING = "charging"
    BUSY = "busy"
    OFFLINE = "offline"
    FAULTED = "faulted"

class PaymentMethod(str, Enum):
    STRIPE = "stripe"
    CMI = "cmi"
    SUBSCRIPTION = "subscription"
    QR_PAY = "qr_pay"
    AT_STATION = "at_station"

class SessionStatus(str, Enum):
    PENDING = "pending"
    AUTHORIZED = "authorized"
    CHARGING = "charging"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class SubscriptionPlan(str, Enum):
    FREE = "free"
    BASIC = "basic"
    PREMIUM = "premium"
    ENTERPRISE = "enterprise"

class ReservationStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"

# ============== MODELS ==============
class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    phone: Optional[str] = None
    role: UserRole = UserRole.DRIVER

class UserCreate(UserBase):
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    email: str
    full_name: str
    phone: Optional[str] = None
    role: UserRole
    subscription_plan: SubscriptionPlan = SubscriptionPlan.FREE
    subscription_active: bool = False
    created_at: datetime
    avatar_url: Optional[str] = None

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class Location(BaseModel):
    latitude: float
    longitude: float
    address: Optional[str] = None
    city: Optional[str] = None
    country: str = "Morocco"

class Connector(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    connector_type: ConnectorType
    power_kw: float
    status: ConnectorStatus = ConnectorStatus.AVAILABLE
    price_per_kwh: float
    price_per_minute: Optional[float] = None

class Amenity(BaseModel):
    name: str
    icon: Optional[str] = None

class Station(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    location: Location
    connectors: List[Connector] = []
    amenities: List[str] = []
    payment_methods: List[PaymentMethod] = [PaymentMethod.STRIPE, PaymentMethod.CMI]
    operator_id: Optional[str] = None
    host_id: Optional[str] = None
    is_active: bool = True
    images: List[str] = []
    opening_hours: Optional[str] = "24/7"
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class StationCreate(BaseModel):
    name: str
    location: Location
    connectors: List[Connector]
    amenities: List[str] = []
    payment_methods: List[PaymentMethod] = [PaymentMethod.STRIPE]
    opening_hours: Optional[str] = "24/7"
    description: Optional[str] = None
    images: List[str] = []

class StationFilter(BaseModel):
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    radius_km: float = 25
    connector_types: List[ConnectorType] = []
    min_power_kw: Optional[float] = None
    max_price_per_kwh: Optional[float] = None
    amenities: List[str] = []
    payment_methods: List[PaymentMethod] = []
    status: Optional[ConnectorStatus] = None

class ChargingSession(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    station_id: str
    connector_id: str
    status: SessionStatus = SessionStatus.PENDING
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    energy_delivered_kwh: float = 0.0
    total_amount: float = 0.0
    currency: str = "MAD"
    payment_method: Optional[PaymentMethod] = None
    payment_reference: Optional[str] = None
    is_guest_session: bool = False
    qr_token: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class SessionStart(BaseModel):
    station_id: str
    connector_id: str
    payment_method: PaymentMethod
    estimated_kwh: Optional[float] = None

class Payment(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: Optional[str] = None
    session_id: str
    amount: float
    currency: str = "MAD"
    payment_method: PaymentMethod
    status: str = "pending"
    stripe_session_id: Optional[str] = None
    cmi_reference: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None

class Subscription(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    plan: SubscriptionPlan
    is_active: bool = True
    start_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    end_date: Optional[datetime] = None
    monthly_price: float = 0.0
    included_kwh: float = 0.0
    discount_percent: float = 0.0

class Reservation(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    station_id: str
    connector_id: str
    status: ReservationStatus = ReservationStatus.PENDING
    start_time: datetime
    end_time: datetime
    estimated_kwh: Optional[float] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ReservationCreate(BaseModel):
    station_id: str
    connector_id: str
    start_time: datetime
    duration_minutes: int = 60
    estimated_kwh: Optional[float] = None

class DashboardKPIs(BaseModel):
    total_stations: int = 0
    total_connectors: int = 0
    online_connectors: int = 0
    active_sessions: int = 0
    total_sessions: int = 0
    total_revenue: float = 0.0
    total_energy_kwh: float = 0.0
    total_hosts: int = 0
    issues_count: int = 0

# ============== HELPER FUNCTIONS ==============
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
    if user is None:
        raise credentials_exception
    return user

async def get_optional_user(request: Request) -> Optional[dict]:
    """Get user if token is provided, otherwise return None for guest access"""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return None
    try:
        token = auth_header.split(" ")[1]
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id:
            user = await db.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
            return user
    except:
        pass
    return None

def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two points using Haversine formula"""
    R = 6371  # Earth's radius in kilometers
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    a = math.sin(delta_lat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    
    return R * c

def generate_qr_code(data: str) -> str:
    """Generate QR code and return base64 encoded image"""
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    return base64.b64encode(buffer.getvalue()).decode()

# ============== AUTH ROUTES ==============
@auth_router.post("/register", response_model=Token)
async def register(user_data: UserCreate):
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_id = str(uuid.uuid4())
    user_dict = {
        "id": user_id,
        "email": user_data.email,
        "full_name": user_data.full_name,
        "phone": user_data.phone,
        "role": user_data.role.value,
        "password": get_password_hash(user_data.password),
        "subscription_plan": SubscriptionPlan.FREE.value,
        "subscription_active": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "avatar_url": f"https://api.dicebear.com/7.x/avataaars/svg?seed={user_id}"
    }
    
    await db.users.insert_one(user_dict)
    
    access_token = create_access_token(data={"sub": user_id, "role": user_data.role.value})
    
    user_response = UserResponse(
        id=user_id,
        email=user_data.email,
        full_name=user_data.full_name,
        phone=user_data.phone,
        role=user_data.role,
        subscription_plan=SubscriptionPlan.FREE,
        subscription_active=False,
        created_at=datetime.now(timezone.utc),
        avatar_url=user_dict["avatar_url"]
    )
    
    return Token(access_token=access_token, user=user_response)

@auth_router.post("/login", response_model=Token)
async def login(credentials: UserLogin):
    user = await db.users.find_one({"email": credentials.email})
    if not user or not verify_password(credentials.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    access_token = create_access_token(data={"sub": user["id"], "role": user["role"]})
    
    created_at = user.get("created_at")
    if isinstance(created_at, str):
        created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
    
    user_response = UserResponse(
        id=user["id"],
        email=user["email"],
        full_name=user["full_name"],
        phone=user.get("phone"),
        role=UserRole(user["role"]),
        subscription_plan=SubscriptionPlan(user.get("subscription_plan", "free")),
        subscription_active=user.get("subscription_active", False),
        created_at=created_at,
        avatar_url=user.get("avatar_url")
    )
    
    return Token(access_token=access_token, user=user_response)

@auth_router.get("/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    created_at = current_user.get("created_at")
    if isinstance(created_at, str):
        created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
    
    return UserResponse(
        id=current_user["id"],
        email=current_user["email"],
        full_name=current_user["full_name"],
        phone=current_user.get("phone"),
        role=UserRole(current_user["role"]),
        subscription_plan=SubscriptionPlan(current_user.get("subscription_plan", "free")),
        subscription_active=current_user.get("subscription_active", False),
        created_at=created_at,
        avatar_url=current_user.get("avatar_url")
    )

# ============== STATIONS ROUTES ==============
@stations_router.get("", response_model=List[Station])
async def get_stations(
    lat: Optional[float] = Query(None),
    lng: Optional[float] = Query(None),
    radius: float = Query(25),
    connector_type: Optional[str] = Query(None),
    min_power: Optional[float] = Query(None),
    max_price: Optional[float] = Query(None),
    amenity: Optional[str] = Query(None),
    payment_method: Optional[str] = Query(None),
    status: Optional[str] = Query(None)
):
    query = {"is_active": True}
    stations_cursor = db.stations.find(query, {"_id": 0})
    stations = await stations_cursor.to_list(1000)
    
    result = []
    for station in stations:
        # Parse dates
        if isinstance(station.get("created_at"), str):
            station["created_at"] = datetime.fromisoformat(station["created_at"].replace('Z', '+00:00'))
        if isinstance(station.get("updated_at"), str):
            station["updated_at"] = datetime.fromisoformat(station["updated_at"].replace('Z', '+00:00'))
        
        # Filter by distance if coordinates provided
        if lat is not None and lng is not None:
            distance = calculate_distance(lat, lng, station["location"]["latitude"], station["location"]["longitude"])
            if distance > radius:
                continue
            station["distance_km"] = round(distance, 2)
        
        # Filter by connector type
        if connector_type:
            has_type = any(c.get("connector_type") == connector_type for c in station.get("connectors", []))
            if not has_type:
                continue
        
        # Filter by minimum power
        if min_power:
            has_power = any(c.get("power_kw", 0) >= min_power for c in station.get("connectors", []))
            if not has_power:
                continue
        
        # Filter by max price
        if max_price:
            has_price = any(c.get("price_per_kwh", 0) <= max_price for c in station.get("connectors", []))
            if not has_price:
                continue
        
        # Filter by amenity
        if amenity and amenity not in station.get("amenities", []):
            continue
        
        # Filter by payment method
        if payment_method and payment_method not in station.get("payment_methods", []):
            continue
        
        # Filter by connector status
        if status:
            has_status = any(c.get("status") == status for c in station.get("connectors", []))
            if not has_status:
                continue
        
        result.append(station)
    
    # Sort by distance if coordinates provided
    if lat is not None and lng is not None:
        result.sort(key=lambda x: x.get("distance_km", float("inf")))
    
    return result

@stations_router.get("/{station_id}", response_model=Station)
async def get_station(station_id: str):
    station = await db.stations.find_one({"id": station_id}, {"_id": 0})
    if not station:
        raise HTTPException(status_code=404, detail="Station not found")
    
    if isinstance(station.get("created_at"), str):
        station["created_at"] = datetime.fromisoformat(station["created_at"].replace('Z', '+00:00'))
    if isinstance(station.get("updated_at"), str):
        station["updated_at"] = datetime.fromisoformat(station["updated_at"].replace('Z', '+00:00'))
    
    return station

@stations_router.post("", response_model=Station)
async def create_station(station_data: StationCreate, current_user: dict = Depends(get_current_user)):
    if current_user["role"] not in [UserRole.ADMIN.value, UserRole.CPO.value, UserRole.OPERATOR.value]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    station_id = str(uuid.uuid4())
    station = Station(
        id=station_id,
        name=station_data.name,
        location=station_data.location,
        connectors=station_data.connectors,
        amenities=station_data.amenities,
        payment_methods=station_data.payment_methods,
        opening_hours=station_data.opening_hours,
        description=station_data.description,
        images=station_data.images,
        operator_id=current_user["id"]
    )
    
    station_dict = station.model_dump()
    station_dict["created_at"] = station_dict["created_at"].isoformat()
    station_dict["updated_at"] = station_dict["updated_at"].isoformat()
    
    await db.stations.insert_one(station_dict)
    return station

@stations_router.put("/{station_id}", response_model=Station)
async def update_station(station_id: str, station_data: StationCreate, current_user: dict = Depends(get_current_user)):
    if current_user["role"] not in [UserRole.ADMIN.value, UserRole.CPO.value, UserRole.OPERATOR.value]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    existing = await db.stations.find_one({"id": station_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Station not found")
    
    update_data = station_data.model_dump()
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    # Convert location to dict
    if hasattr(update_data["location"], "model_dump"):
        update_data["location"] = update_data["location"].model_dump()
    
    # Convert connectors to dicts
    update_data["connectors"] = [c.model_dump() if hasattr(c, "model_dump") else c for c in update_data["connectors"]]
    
    # Convert payment_methods to values
    update_data["payment_methods"] = [pm.value if hasattr(pm, "value") else pm for pm in update_data["payment_methods"]]
    
    await db.stations.update_one({"id": station_id}, {"$set": update_data})
    
    updated = await db.stations.find_one({"id": station_id}, {"_id": 0})
    if isinstance(updated.get("created_at"), str):
        updated["created_at"] = datetime.fromisoformat(updated["created_at"].replace('Z', '+00:00'))
    if isinstance(updated.get("updated_at"), str):
        updated["updated_at"] = datetime.fromisoformat(updated["updated_at"].replace('Z', '+00:00'))
    
    return updated

@stations_router.delete("/{station_id}")
async def delete_station(station_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] not in [UserRole.ADMIN.value, UserRole.CPO.value]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    result = await db.stations.delete_one({"id": station_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Station not found")
    
    return {"message": "Station deleted successfully"}

@stations_router.patch("/{station_id}/connectors/{connector_id}/status")
async def update_connector_status(
    station_id: str,
    connector_id: str,
    status: ConnectorStatus,
    current_user: dict = Depends(get_current_user)
):
    if current_user["role"] not in [UserRole.ADMIN.value, UserRole.CPO.value, UserRole.OPERATOR.value]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    station = await db.stations.find_one({"id": station_id})
    if not station:
        raise HTTPException(status_code=404, detail="Station not found")
    
    connectors = station.get("connectors", [])
    updated = False
    for conn in connectors:
        if conn["id"] == connector_id:
            conn["status"] = status.value
            updated = True
            break
    
    if not updated:
        raise HTTPException(status_code=404, detail="Connector not found")
    
    await db.stations.update_one(
        {"id": station_id},
        {"$set": {"connectors": connectors, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": "Connector status updated"}

# ============== SESSIONS ROUTES ==============
@sessions_router.post("/start", response_model=ChargingSession)
async def start_session(session_data: SessionStart, current_user: dict = Depends(get_current_user)):
    # Check if station and connector exist
    station = await db.stations.find_one({"id": session_data.station_id})
    if not station:
        raise HTTPException(status_code=404, detail="Station not found")
    
    connector = None
    for conn in station.get("connectors", []):
        if conn["id"] == session_data.connector_id:
            connector = conn
            break
    
    if not connector:
        raise HTTPException(status_code=404, detail="Connector not found")
    
    if connector["status"] != ConnectorStatus.AVAILABLE.value:
        raise HTTPException(status_code=400, detail="Connector is not available")
    
    # Check subscription for payment bypass
    user_sub = await db.subscriptions.find_one({"user_id": current_user["id"], "is_active": True})
    
    if session_data.payment_method == PaymentMethod.SUBSCRIPTION and not user_sub:
        raise HTTPException(status_code=400, detail="No active subscription found")
    
    # Create session
    session = ChargingSession(
        user_id=current_user["id"],
        station_id=session_data.station_id,
        connector_id=session_data.connector_id,
        status=SessionStatus.AUTHORIZED,
        start_time=datetime.now(timezone.utc),
        payment_method=session_data.payment_method
    )
    
    session_dict = session.model_dump()
    session_dict["start_time"] = session_dict["start_time"].isoformat()
    session_dict["created_at"] = session_dict["created_at"].isoformat()
    
    await db.sessions.insert_one(session_dict)
    
    # Update connector status
    for conn in station["connectors"]:
        if conn["id"] == session_data.connector_id:
            conn["status"] = ConnectorStatus.CHARGING.value
            break
    
    await db.stations.update_one(
        {"id": session_data.station_id},
        {"$set": {"connectors": station["connectors"], "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return session

@sessions_router.post("/{session_id}/stop", response_model=ChargingSession)
async def stop_session(session_id: str, current_user: dict = Depends(get_current_user)):
    session = await db.sessions.find_one({"id": session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session["user_id"] != current_user["id"] and current_user["role"] not in [UserRole.ADMIN.value, UserRole.OPERATOR.value]:
        raise HTTPException(status_code=403, detail="Not authorized to stop this session")
    
    if session["status"] not in [SessionStatus.CHARGING.value, SessionStatus.AUTHORIZED.value]:
        raise HTTPException(status_code=400, detail="Session is not active")
    
    # Calculate charging duration and cost
    start_time = session["start_time"]
    if isinstance(start_time, str):
        start_time = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
    
    end_time = datetime.now(timezone.utc)
    duration_minutes = (end_time - start_time).total_seconds() / 60
    
    # Get connector pricing
    station = await db.stations.find_one({"id": session["station_id"]})
    connector = None
    for conn in station.get("connectors", []):
        if conn["id"] == session["connector_id"]:
            connector = conn
            break
    
    # Simulate energy delivery (in production, this would come from OCPP)
    energy_kwh = round(duration_minutes * connector["power_kw"] / 60 * 0.8, 2)  # 80% efficiency
    total_amount = round(energy_kwh * connector["price_per_kwh"], 2)
    
    # Update session
    update_data = {
        "status": SessionStatus.COMPLETED.value,
        "end_time": end_time.isoformat(),
        "energy_delivered_kwh": energy_kwh,
        "total_amount": total_amount
    }
    
    await db.sessions.update_one({"id": session_id}, {"$set": update_data})
    
    # Update connector status
    for conn in station["connectors"]:
        if conn["id"] == session["connector_id"]:
            conn["status"] = ConnectorStatus.AVAILABLE.value
            break
    
    await db.stations.update_one(
        {"id": session["station_id"]},
        {"$set": {"connectors": station["connectors"], "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Get updated session
    updated_session = await db.sessions.find_one({"id": session_id}, {"_id": 0})
    if isinstance(updated_session.get("start_time"), str):
        updated_session["start_time"] = datetime.fromisoformat(updated_session["start_time"].replace('Z', '+00:00'))
    if isinstance(updated_session.get("end_time"), str):
        updated_session["end_time"] = datetime.fromisoformat(updated_session["end_time"].replace('Z', '+00:00'))
    if isinstance(updated_session.get("created_at"), str):
        updated_session["created_at"] = datetime.fromisoformat(updated_session["created_at"].replace('Z', '+00:00'))
    
    return updated_session

@sessions_router.get("", response_model=List[ChargingSession])
async def get_sessions(
    current_user: dict = Depends(get_current_user),
    status: Optional[SessionStatus] = None,
    limit: int = 50
):
    query = {}
    
    # Non-admin users can only see their own sessions
    if current_user["role"] not in [UserRole.ADMIN.value, UserRole.OPERATOR.value]:
        query["user_id"] = current_user["id"]
    
    if status:
        query["status"] = status.value
    
    sessions = await db.sessions.find(query, {"_id": 0}).sort("created_at", -1).limit(limit).to_list(limit)
    
    for session in sessions:
        if isinstance(session.get("start_time"), str):
            session["start_time"] = datetime.fromisoformat(session["start_time"].replace('Z', '+00:00'))
        if isinstance(session.get("end_time"), str):
            session["end_time"] = datetime.fromisoformat(session["end_time"].replace('Z', '+00:00'))
        if isinstance(session.get("created_at"), str):
            session["created_at"] = datetime.fromisoformat(session["created_at"].replace('Z', '+00:00'))
    
    return sessions

@sessions_router.get("/{session_id}", response_model=ChargingSession)
async def get_session(session_id: str, current_user: dict = Depends(get_current_user)):
    session = await db.sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session["user_id"] != current_user["id"] and current_user["role"] not in [UserRole.ADMIN.value, UserRole.OPERATOR.value]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if isinstance(session.get("start_time"), str):
        session["start_time"] = datetime.fromisoformat(session["start_time"].replace('Z', '+00:00'))
    if isinstance(session.get("end_time"), str):
        session["end_time"] = datetime.fromisoformat(session["end_time"].replace('Z', '+00:00'))
    if isinstance(session.get("created_at"), str):
        session["created_at"] = datetime.fromisoformat(session["created_at"].replace('Z', '+00:00'))
    
    return session

# ============== QR CODE ROUTES (for non-subscribers like WEVO) ==============
@qr_router.post("/generate/{connector_id}")
async def generate_charging_qr(connector_id: str, station_id: str):
    """Generate QR code for guest charging"""
    station = await db.stations.find_one({"id": station_id})
    if not station:
        raise HTTPException(status_code=404, detail="Station not found")
    
    connector = None
    for conn in station.get("connectors", []):
        if conn["id"] == connector_id:
            connector = conn
            break
    
    if not connector:
        raise HTTPException(status_code=404, detail="Connector not found")
    
    # Generate unique QR token
    qr_token = str(uuid.uuid4())
    
    # Store QR token with expiry
    qr_data = {
        "token": qr_token,
        "station_id": station_id,
        "connector_id": connector_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        "used": False
    }
    
    await db.qr_tokens.insert_one(qr_data)
    
    # Generate QR code URL
    qr_url = f"/qr/scan/{qr_token}"
    qr_image = generate_qr_code(qr_url)
    
    return {
        "qr_token": qr_token,
        "qr_image": qr_image,
        "qr_url": qr_url,
        "station_name": station["name"],
        "connector_type": connector["connector_type"],
        "price_per_kwh": connector["price_per_kwh"]
    }

@qr_router.get("/scan/{qr_token}")
async def scan_qr_code(qr_token: str):
    """Validate QR code and return charging info"""
    qr_data = await db.qr_tokens.find_one({"token": qr_token})
    if not qr_data:
        raise HTTPException(status_code=404, detail="Invalid QR code")
    
    if qr_data.get("used"):
        raise HTTPException(status_code=400, detail="QR code already used")
    
    expires_at = qr_data.get("expires_at")
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at.replace('Z', '+00:00'))
    
    if datetime.now(timezone.utc) > expires_at:
        raise HTTPException(status_code=400, detail="QR code expired")
    
    station = await db.stations.find_one({"id": qr_data["station_id"]}, {"_id": 0})
    
    connector = None
    for conn in station.get("connectors", []):
        if conn["id"] == qr_data["connector_id"]:
            connector = conn
            break
    
    return {
        "valid": True,
        "qr_token": qr_token,
        "station": station,
        "connector": connector,
        "payment_required": True
    }

@qr_router.post("/start-guest-session")
async def start_guest_session(qr_token: str, email: EmailStr, payment_method: PaymentMethod):
    """Start charging session for non-subscribed user via QR code"""
    qr_data = await db.qr_tokens.find_one({"token": qr_token})
    if not qr_data or qr_data.get("used"):
        raise HTTPException(status_code=400, detail="Invalid or used QR code")
    
    # Create guest session
    session = ChargingSession(
        user_id=f"guest_{email}",
        station_id=qr_data["station_id"],
        connector_id=qr_data["connector_id"],
        status=SessionStatus.PENDING,
        payment_method=payment_method,
        is_guest_session=True,
        qr_token=qr_token
    )
    
    session_dict = session.model_dump()
    session_dict["created_at"] = session_dict["created_at"].isoformat()
    
    await db.sessions.insert_one(session_dict)
    
    # Mark QR as used
    await db.qr_tokens.update_one({"token": qr_token}, {"$set": {"used": True}})
    
    return {
        "session_id": session.id,
        "message": "Guest session created. Complete payment to start charging.",
        "payment_method": payment_method
    }

# ============== PAYMENTS ROUTES ==============
@payments_router.post("/stripe/create-session")
async def create_stripe_payment(
    request: Request,
    session_id: str,
    amount: float,
    current_user: Optional[dict] = None
):
    """Create Stripe checkout session"""
    try:
        from emergentintegrations.payments.stripe.checkout import StripeCheckout, CheckoutSessionRequest
        
        host_url = str(request.base_url).rstrip('/')
        webhook_url = f"{host_url}/api/payments/webhook/stripe"
        
        stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
        
        success_url = f"{host_url}/payment/success?session_id={{CHECKOUT_SESSION_ID}}"
        cancel_url = f"{host_url}/payment/cancel"
        
        checkout_request = CheckoutSessionRequest(
            amount=float(amount),
            currency="mad",
            success_url=success_url,
            cancel_url=cancel_url,
            metadata={
                "charging_session_id": session_id,
                "user_id": current_user["id"] if current_user else "guest"
            }
        )
        
        response = await stripe_checkout.create_checkout_session(checkout_request)
        
        # Store payment record
        payment = {
            "id": str(uuid.uuid4()),
            "session_id": session_id,
            "user_id": current_user["id"] if current_user else None,
            "amount": amount,
            "currency": "MAD",
            "payment_method": PaymentMethod.STRIPE.value,
            "status": "pending",
            "stripe_session_id": response.session_id,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.payments.insert_one(payment)
        
        return {"checkout_url": response.url, "session_id": response.session_id}
        
    except Exception as e:
        logger.error(f"Stripe payment error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@payments_router.get("/stripe/status/{stripe_session_id}")
async def get_stripe_payment_status(stripe_session_id: str):
    """Check Stripe payment status"""
    try:
        from emergentintegrations.payments.stripe.checkout import StripeCheckout
        
        stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url="")
        status = await stripe_checkout.get_checkout_status(stripe_session_id)
        
        # Update payment record
        if status.payment_status == "paid":
            payment = await db.payments.find_one({"stripe_session_id": stripe_session_id})
            if payment:
                await db.payments.update_one(
                    {"stripe_session_id": stripe_session_id},
                    {"$set": {"status": "completed", "completed_at": datetime.now(timezone.utc).isoformat()}}
                )
                
                # Update charging session status
                await db.sessions.update_one(
                    {"id": payment["session_id"]},
                    {"$set": {"status": SessionStatus.AUTHORIZED.value, "payment_reference": stripe_session_id}}
                )
        
        return {
            "status": status.status,
            "payment_status": status.payment_status,
            "amount": status.amount_total,
            "currency": status.currency
        }
        
    except Exception as e:
        logger.error(f"Stripe status error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@payments_router.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    """Handle Stripe webhooks"""
    try:
        from emergentintegrations.payments.stripe.checkout import StripeCheckout
        
        body = await request.body()
        signature = request.headers.get("Stripe-Signature")
        
        stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url="")
        webhook_response = await stripe_checkout.handle_webhook(body, signature)
        
        if webhook_response.payment_status == "paid":
            await db.payments.update_one(
                {"stripe_session_id": webhook_response.session_id},
                {"$set": {"status": "completed", "completed_at": datetime.now(timezone.utc).isoformat()}}
            )
        
        return {"received": True}
        
    except Exception as e:
        logger.error(f"Webhook error: {str(e)}")
        return {"error": str(e)}

# CMI Payment Routes - Morocco Payment Gateway
CMI_GATEWAY_URL = os.environ.get('CMI_GATEWAY_URL', 'https://payment.cmi.co.ma/fim/est3Dgate')
CMI_CALLBACK_URL = os.environ.get('CMI_CALLBACK_URL', '')  # Set this in production
CMI_SUCCESS_URL = os.environ.get('CMI_SUCCESS_URL', '')
CMI_FAIL_URL = os.environ.get('CMI_FAIL_URL', '')

def generate_cmi_hash(data: dict, store_key: str) -> str:
    """Generate CMI HMAC hash for payment verification"""
    import hmac
    import hashlib
    import base64
    
    # Sort parameters alphabetically and join them
    sorted_params = []
    for key in sorted(data.keys()):
        if data[key] is not None and data[key] != '':
            sorted_params.append(f"{data[key]}")
    
    hash_data = '|'.join(sorted_params)
    
    # Generate HMAC SHA512 hash
    hmac_hash = hmac.new(
        store_key.encode('utf-8'),
        hash_data.encode('utf-8'),
        hashlib.sha512
    ).digest()
    
    return base64.b64encode(hmac_hash).decode('utf-8')

class CMIPaymentRequest(BaseModel):
    session_id: str
    amount: float
    email: EmailStr
    customer_name: Optional[str] = "Customer"
    description: Optional[str] = "EV Charging Payment"

@payments_router.post("/cmi/initiate")
async def initiate_cmi_payment(request: CMIPaymentRequest, current_user: dict = Depends(get_current_user)):
    """
    Initiate CMI payment (Morocco local payment gateway)
    Returns form data to be posted to CMI gateway
    """
    if not CMI_MERCHANT_ID or not CMI_STORE_KEY:
        # Return demo mode response
        cmi_reference = f"CMI-{str(uuid.uuid4())[:8].upper()}"
        
        payment = {
            "id": str(uuid.uuid4()),
            "user_id": current_user["id"],
            "session_id": request.session_id,
            "amount": request.amount,
            "currency": "MAD",
            "payment_method": PaymentMethod.CMI.value,
            "status": "pending",
            "cmi_reference": cmi_reference,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.payments.insert_one(payment)
        
        return {
            "demo_mode": True,
            "message": "CMI in demo mode. Configure CMI_MERCHANT_ID and CMI_STORE_KEY for live payments.",
            "payment_id": payment["id"],
            "cmi_reference": cmi_reference,
            "amount": request.amount,
            "currency": "MAD",
            "demo_checkout_url": f"/payment/cmi-demo/{cmi_reference}"
        }
    
    # Generate unique order ID
    order_id = f"WATTSC-{datetime.now().strftime('%Y%m%d%H%M%S')}-{str(uuid.uuid4())[:6].upper()}"
    
    # Amount in centimes (MAD * 100)
    amount_centimes = int(request.amount * 100)
    
    # Build CMI payment parameters
    cmi_params = {
        "clientid": CMI_MERCHANT_ID,
        "amount": str(amount_centimes),
        "oid": order_id,
        "okUrl": CMI_SUCCESS_URL or f"{os.environ.get('FRONTEND_URL', '')}/payment/success",
        "failUrl": CMI_FAIL_URL or f"{os.environ.get('FRONTEND_URL', '')}/payment/cancel",
        "callbackUrl": CMI_CALLBACK_URL or f"{os.environ.get('BACKEND_URL', '')}/api/payments/cmi/callback",
        "email": request.email,
        "BillToName": request.customer_name or "Customer",
        "currency": "504",  # MAD currency code
        "lang": "fr",
        "storetype": "3D_PAY_HOSTING",
        "hashAlgorithm": "ver3",
        "encoding": "UTF-8",
        "TranType": "Auth",
        "description": request.description or "EV Charging Payment"
    }
    
    # Generate hash
    cmi_hash = generate_cmi_hash(cmi_params, CMI_STORE_KEY)
    cmi_params["hash"] = cmi_hash
    
    # Create payment record
    payment = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["id"],
        "session_id": request.session_id,
        "amount": request.amount,
        "currency": "MAD",
        "payment_method": PaymentMethod.CMI.value,
        "status": "pending",
        "cmi_reference": order_id,
        "cmi_params": {k: v for k, v in cmi_params.items() if k != "hash"},  # Don't store hash
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.payments.insert_one(payment)
    
    return {
        "payment_id": payment["id"],
        "cmi_reference": order_id,
        "gateway_url": CMI_GATEWAY_URL,
        "form_data": cmi_params,
        "method": "POST",
        "message": "Redirect user to CMI gateway with form POST"
    }

@payments_router.post("/cmi/callback")
async def cmi_callback(
    oid: str = Form(None),
    AuthCode: str = Form(None),
    Response: str = Form(None),
    ProcReturnCode: str = Form(None),
    mdStatus: str = Form(None),
    TransId: str = Form(None),
    HASH: str = Form(None),
    HASHPARAMS: str = Form(None),
    HASHPARAMSVAL: str = Form(None),
    amount: str = Form(None)
):
    """
    Handle CMI payment callback (server-to-server)
    CMI sends POST request with payment result
    """
    logger.info(f"CMI callback received for order: {oid}, Response: {Response}, AuthCode: {AuthCode}")
    
    # Find payment by CMI reference (order ID)
    payment = await db.payments.find_one({"cmi_reference": oid})
    if not payment:
        logger.error(f"CMI callback: Payment not found for order {oid}")
        raise HTTPException(status_code=404, detail="Payment not found")
    
    # Verify hash if store key is configured
    if CMI_STORE_KEY and HASH:
        # Reconstruct hash params
        if HASHPARAMSVAL:
            expected_hash = generate_cmi_hash({"data": HASHPARAMSVAL}, CMI_STORE_KEY)
            if expected_hash != HASH:
                logger.warning(f"CMI callback: Hash mismatch for order {oid}")
    
    # Determine status based on CMI response
    # Response == "Approved" or ProcReturnCode == "00" means success
    if Response == "Approved" or ProcReturnCode == "00":
        new_status = "completed"
        logger.info(f"CMI payment approved for order {oid}")
    else:
        new_status = "failed"
        logger.info(f"CMI payment failed for order {oid}: {Response}")
    
    # Update payment record
    await db.payments.update_one(
        {"cmi_reference": oid},
        {"$set": {
            "status": new_status, 
            "cmi_response": {
                "auth_code": AuthCode,
                "response": Response,
                "proc_return_code": ProcReturnCode,
                "md_status": mdStatus,
                "trans_id": TransId
            },
            "completed_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Update session if payment successful
    if new_status == "completed":
        await db.sessions.update_one(
            {"id": payment["session_id"]},
            {"$set": {"status": SessionStatus.AUTHORIZED.value, "payment_reference": oid}}
        )
    
    # CMI expects "ACTION=POSTAUTH" response for successful callbacks
    return {"status": new_status, "order_id": oid}

@payments_router.get("/cmi/status/{order_id}")
async def get_cmi_payment_status(order_id: str, current_user: dict = Depends(get_current_user)):
    """Check CMI payment status"""
    payment = await db.payments.find_one(
        {"cmi_reference": order_id, "user_id": current_user["id"]},
        {"_id": 0}
    )
    
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    return {
        "order_id": order_id,
        "status": payment.get("status"),
        "amount": payment.get("amount"),
        "currency": payment.get("currency"),
        "created_at": payment.get("created_at"),
        "completed_at": payment.get("completed_at"),
        "cmi_response": payment.get("cmi_response")
    }

@payments_router.post("/cmi/demo-complete/{reference}")
async def demo_complete_cmi_payment(reference: str, success: bool = True):
    """Demo endpoint to simulate CMI payment completion (for testing)"""
    payment = await db.payments.find_one({"cmi_reference": reference})
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    new_status = "completed" if success else "failed"
    
    await db.payments.update_one(
        {"cmi_reference": reference},
        {"$set": {
            "status": new_status,
            "cmi_response": {"demo": True, "simulated": True},
            "completed_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    if new_status == "completed":
        await db.sessions.update_one(
            {"id": payment["session_id"]},
            {"$set": {"status": SessionStatus.AUTHORIZED.value, "payment_reference": reference}}
        )
    
    return {"status": new_status, "reference": reference}

# ============== SUBSCRIPTIONS ROUTES ==============
SUBSCRIPTION_PLANS = {
    SubscriptionPlan.FREE: {"monthly_price": 0, "included_kwh": 0, "discount_percent": 0},
    SubscriptionPlan.BASIC: {"monthly_price": 99, "included_kwh": 50, "discount_percent": 5},
    SubscriptionPlan.PREMIUM: {"monthly_price": 199, "included_kwh": 150, "discount_percent": 15},
    SubscriptionPlan.ENTERPRISE: {"monthly_price": 499, "included_kwh": 500, "discount_percent": 25}
}

@subscriptions_router.get("/plans")
async def get_subscription_plans():
    """Get available subscription plans"""
    return [
        {
            "plan": plan.value,
            "monthly_price": details["monthly_price"],
            "included_kwh": details["included_kwh"],
            "discount_percent": details["discount_percent"],
            "currency": "MAD"
        }
        for plan, details in SUBSCRIPTION_PLANS.items()
    ]

@subscriptions_router.post("/subscribe")
async def subscribe(plan: SubscriptionPlan, current_user: dict = Depends(get_current_user)):
    """Subscribe to a plan"""
    plan_details = SUBSCRIPTION_PLANS[plan]
    
    # Check existing subscription
    existing = await db.subscriptions.find_one({"user_id": current_user["id"], "is_active": True})
    if existing:
        # Deactivate existing
        await db.subscriptions.update_one({"id": existing["id"]}, {"$set": {"is_active": False}})
    
    subscription = Subscription(
        user_id=current_user["id"],
        plan=plan,
        monthly_price=plan_details["monthly_price"],
        included_kwh=plan_details["included_kwh"],
        discount_percent=plan_details["discount_percent"],
        end_date=datetime.now(timezone.utc) + timedelta(days=30)
    )
    
    sub_dict = subscription.model_dump()
    sub_dict["start_date"] = sub_dict["start_date"].isoformat()
    sub_dict["end_date"] = sub_dict["end_date"].isoformat()
    
    await db.subscriptions.insert_one(sub_dict)
    
    # Update user
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$set": {"subscription_plan": plan.value, "subscription_active": True}}
    )
    
    return {"message": f"Subscribed to {plan.value} plan", "subscription_id": subscription.id}

@subscriptions_router.get("/my-subscription")
async def get_my_subscription(current_user: dict = Depends(get_current_user)):
    """Get current user's subscription"""
    subscription = await db.subscriptions.find_one(
        {"user_id": current_user["id"], "is_active": True},
        {"_id": 0}
    )
    
    if not subscription:
        return {"plan": "free", "is_active": False}
    
    return subscription

# ============== RESERVATIONS ROUTES ==============
@reservations_router.post("", response_model=Reservation)
async def create_reservation(
    reservation_data: ReservationCreate,
    current_user: dict = Depends(get_current_user)
):
    """Create a charging reservation with time slot"""
    station = await db.stations.find_one({"id": reservation_data.station_id})
    if not station:
        raise HTTPException(status_code=404, detail="Station not found")
    
    connector = None
    for conn in station.get("connectors", []):
        if conn["id"] == reservation_data.connector_id:
            connector = conn
            break
    
    if not connector:
        raise HTTPException(status_code=404, detail="Connector not found")
    
    end_time = reservation_data.start_time + timedelta(minutes=reservation_data.duration_minutes)
    
    # Check for overlapping reservations
    overlapping = await db.reservations.find_one({
        "station_id": reservation_data.station_id,
        "connector_id": reservation_data.connector_id,
        "status": {"$in": [ReservationStatus.PENDING.value, ReservationStatus.CONFIRMED.value, ReservationStatus.ACTIVE.value]},
        "$or": [
            {"start_time": {"$lt": end_time.isoformat()}, "end_time": {"$gt": reservation_data.start_time.isoformat()}}
        ]
    })
    
    if overlapping:
        raise HTTPException(status_code=400, detail="Time slot already reserved")
    
    reservation = Reservation(
        user_id=current_user["id"],
        station_id=reservation_data.station_id,
        connector_id=reservation_data.connector_id,
        start_time=reservation_data.start_time,
        end_time=end_time,
        estimated_kwh=reservation_data.estimated_kwh,
        status=ReservationStatus.CONFIRMED
    )
    
    res_dict = reservation.model_dump()
    res_dict["start_time"] = res_dict["start_time"].isoformat()
    res_dict["end_time"] = res_dict["end_time"].isoformat()
    res_dict["created_at"] = res_dict["created_at"].isoformat()
    
    await db.reservations.insert_one(res_dict)
    
    return reservation

@reservations_router.get("", response_model=List[Reservation])
async def get_reservations(
    current_user: dict = Depends(get_current_user),
    station_id: Optional[str] = None
):
    """Get user's reservations or all reservations for a station (operators)"""
    query = {}
    
    if current_user["role"] in [UserRole.ADMIN.value, UserRole.OPERATOR.value] and station_id:
        query["station_id"] = station_id
    else:
        query["user_id"] = current_user["id"]
    
    reservations = await db.reservations.find(query, {"_id": 0}).sort("start_time", 1).to_list(100)
    
    for res in reservations:
        if isinstance(res.get("start_time"), str):
            res["start_time"] = datetime.fromisoformat(res["start_time"].replace('Z', '+00:00'))
        if isinstance(res.get("end_time"), str):
            res["end_time"] = datetime.fromisoformat(res["end_time"].replace('Z', '+00:00'))
        if isinstance(res.get("created_at"), str):
            res["created_at"] = datetime.fromisoformat(res["created_at"].replace('Z', '+00:00'))
    
    return reservations

@reservations_router.delete("/{reservation_id}")
async def cancel_reservation(reservation_id: str, current_user: dict = Depends(get_current_user)):
    """Cancel a reservation"""
    reservation = await db.reservations.find_one({"id": reservation_id})
    if not reservation:
        raise HTTPException(status_code=404, detail="Reservation not found")
    
    if reservation["user_id"] != current_user["id"] and current_user["role"] not in [UserRole.ADMIN.value, UserRole.OPERATOR.value]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    await db.reservations.update_one(
        {"id": reservation_id},
        {"$set": {"status": ReservationStatus.CANCELLED.value}}
    )
    
    return {"message": "Reservation cancelled"}

@reservations_router.get("/available-slots/{station_id}/{connector_id}")
async def get_available_slots(
    station_id: str,
    connector_id: str,
    date: str = Query(..., description="Date in YYYY-MM-DD format"),
    duration_minutes: int = Query(60, description="Duration of the reservation")
):
    """Get available time slots for a specific connector on a given date"""
    from datetime import date as date_type
    
    # Parse the date
    try:
        target_date = datetime.strptime(date, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")
    
    # Get station info
    station = await db.stations.find_one({"id": station_id})
    if not station:
        raise HTTPException(status_code=404, detail="Station not found")
    
    # Parse opening hours (default 24/7)
    opening_hours = station.get("opening_hours", "24/7")
    if opening_hours == "24/7":
        start_hour, end_hour = 0, 24
    else:
        try:
            parts = opening_hours.split("-")
            start_hour = int(parts[0].split(":")[0])
            end_hour = int(parts[1].split(":")[0])
        except:
            start_hour, end_hour = 8, 22  # Default
    
    # Get existing reservations for that day
    day_start = datetime(target_date.year, target_date.month, target_date.day, tzinfo=timezone.utc)
    day_end = day_start + timedelta(days=1)
    
    existing = await db.reservations.find({
        "station_id": station_id,
        "connector_id": connector_id,
        "status": {"$in": [ReservationStatus.PENDING.value, ReservationStatus.CONFIRMED.value, ReservationStatus.ACTIVE.value]},
        "start_time": {"$gte": day_start.isoformat(), "$lt": day_end.isoformat()}
    }, {"_id": 0}).to_list(100)
    
    # Generate available slots (every 30 minutes)
    available_slots = []
    slot_duration = timedelta(minutes=duration_minutes)
    current_time = datetime.now(timezone.utc)
    
    for hour in range(start_hour, end_hour):
        for minute in [0, 30]:
            slot_start = datetime(target_date.year, target_date.month, target_date.day, hour, minute, tzinfo=timezone.utc)
            slot_end = slot_start + slot_duration
            
            # Skip if slot is in the past
            if slot_start < current_time:
                continue
            
            # Skip if slot extends beyond opening hours
            if slot_end.hour > end_hour or (slot_end.hour == end_hour and slot_end.minute > 0):
                continue
            
            # Check for overlapping reservations
            is_available = True
            for res in existing:
                res_start = datetime.fromisoformat(res["start_time"].replace('Z', '+00:00'))
                res_end = datetime.fromisoformat(res["end_time"].replace('Z', '+00:00'))
                
                if not (slot_end <= res_start or slot_start >= res_end):
                    is_available = False
                    break
            
            if is_available:
                available_slots.append({
                    "start_time": slot_start.isoformat(),
                    "end_time": slot_end.isoformat(),
                    "formatted": f"{slot_start.strftime('%H:%M')} - {slot_end.strftime('%H:%M')}"
                })
    
    return {
        "date": date,
        "station_id": station_id,
        "connector_id": connector_id,
        "duration_minutes": duration_minutes,
        "slots": available_slots
    }

@reservations_router.get("/station/{station_id}")
async def get_station_reservations(
    station_id: str,
    current_user: dict = Depends(get_current_user),
    date: Optional[str] = Query(None, description="Filter by date YYYY-MM-DD")
):
    """Get all reservations for a station (operators only)"""
    if current_user["role"] not in [UserRole.ADMIN.value, UserRole.OPERATOR.value, UserRole.CPO.value]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    query = {"station_id": station_id}
    
    if date:
        try:
            target_date = datetime.strptime(date, "%Y-%m-%d").date()
            day_start = datetime(target_date.year, target_date.month, target_date.day, tzinfo=timezone.utc)
            day_end = day_start + timedelta(days=1)
            query["start_time"] = {"$gte": day_start.isoformat(), "$lt": day_end.isoformat()}
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format")
    
    reservations = await db.reservations.find(query, {"_id": 0}).sort("start_time", 1).to_list(200)
    
    # Enrich with user info
    for res in reservations:
        user = await db.users.find_one({"id": res["user_id"]}, {"_id": 0, "full_name": 1, "email": 1})
        res["user_name"] = user.get("full_name", "Unknown") if user else "Unknown"
        res["user_email"] = user.get("email", "") if user else ""
        
        if isinstance(res.get("start_time"), str):
            res["start_time"] = datetime.fromisoformat(res["start_time"].replace('Z', '+00:00'))
        if isinstance(res.get("end_time"), str):
            res["end_time"] = datetime.fromisoformat(res["end_time"].replace('Z', '+00:00'))
        if isinstance(res.get("created_at"), str):
            res["created_at"] = datetime.fromisoformat(res["created_at"].replace('Z', '+00:00'))
    
    return reservations

@reservations_router.get("/{reservation_id}")
async def get_reservation(reservation_id: str, current_user: dict = Depends(get_current_user)):
    """Get a specific reservation"""
    reservation = await db.reservations.find_one({"id": reservation_id}, {"_id": 0})
    if not reservation:
        raise HTTPException(status_code=404, detail="Reservation not found")
    
    if reservation["user_id"] != current_user["id"] and current_user["role"] not in [UserRole.ADMIN.value, UserRole.OPERATOR.value]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Parse dates
    if isinstance(reservation.get("start_time"), str):
        reservation["start_time"] = datetime.fromisoformat(reservation["start_time"].replace('Z', '+00:00'))
    if isinstance(reservation.get("end_time"), str):
        reservation["end_time"] = datetime.fromisoformat(reservation["end_time"].replace('Z', '+00:00'))
    if isinstance(reservation.get("created_at"), str):
        reservation["created_at"] = datetime.fromisoformat(reservation["created_at"].replace('Z', '+00:00'))
    
    # Get station info
    station = await db.stations.find_one({"id": reservation["station_id"]}, {"_id": 0, "name": 1})
    reservation["station_name"] = station.get("name", "Unknown") if station else "Unknown"
    
    return reservation

# ============== ADMIN ROUTES ==============
@admin_router.get("/dashboard", response_model=DashboardKPIs)
async def get_dashboard_kpis(current_user: dict = Depends(get_current_user)):
    """Get dashboard KPIs"""
    if current_user["role"] not in [UserRole.ADMIN.value, UserRole.CPO.value, UserRole.OPERATOR.value]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    # Get station stats
    stations = await db.stations.find({}, {"_id": 0}).to_list(1000)
    total_stations = len(stations)
    total_connectors = sum(len(s.get("connectors", [])) for s in stations)
    online_connectors = sum(
        1 for s in stations 
        for c in s.get("connectors", []) 
        if c.get("status") in [ConnectorStatus.AVAILABLE.value, ConnectorStatus.CHARGING.value]
    )
    
    # Get session stats
    all_sessions = await db.sessions.find({}, {"_id": 0}).to_list(10000)
    total_sessions = len(all_sessions)
    active_sessions = len([s for s in all_sessions if s.get("status") == SessionStatus.CHARGING.value])
    total_revenue = sum(s.get("total_amount", 0) for s in all_sessions if s.get("status") == SessionStatus.COMPLETED.value)
    total_energy = sum(s.get("energy_delivered_kwh", 0) for s in all_sessions if s.get("status") == SessionStatus.COMPLETED.value)
    
    # Get host count (unique operators)
    hosts = set(s.get("operator_id") for s in stations if s.get("operator_id"))
    
    # Get issues (offline/faulted connectors)
    issues = sum(
        1 for s in stations 
        for c in s.get("connectors", []) 
        if c.get("status") in [ConnectorStatus.OFFLINE.value, ConnectorStatus.FAULTED.value]
    )
    
    return DashboardKPIs(
        total_stations=total_stations,
        total_connectors=total_connectors,
        online_connectors=online_connectors,
        active_sessions=active_sessions,
        total_sessions=total_sessions,
        total_revenue=round(total_revenue, 2),
        total_energy_kwh=round(total_energy, 2),
        total_hosts=len(hosts),
        issues_count=issues
    )

@admin_router.get("/sessions/recent")
async def get_recent_sessions(
    current_user: dict = Depends(get_current_user),
    limit: int = 10
):
    """Get recent sessions for dashboard"""
    if current_user["role"] not in [UserRole.ADMIN.value, UserRole.CPO.value, UserRole.OPERATOR.value]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    sessions = await db.sessions.find({}, {"_id": 0}).sort("created_at", -1).limit(limit).to_list(limit)
    
    # Enrich with station and user info
    for session in sessions:
        station = await db.stations.find_one({"id": session["station_id"]}, {"name": 1, "_id": 0})
        session["station_name"] = station["name"] if station else "Unknown"
        
        if not session.get("is_guest_session"):
            user = await db.users.find_one({"id": session["user_id"]}, {"full_name": 1, "_id": 0})
            session["user_name"] = user["full_name"] if user else "Unknown"
        else:
            session["user_name"] = "Guest"
    
    return sessions

@admin_router.get("/users")
async def get_all_users(
    current_user: dict = Depends(get_current_user),
    role: Optional[UserRole] = None,
    limit: int = 100
):
    """Get all users (admin only)"""
    if current_user["role"] != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    query = {}
    if role:
        query["role"] = role.value
    
    users = await db.users.find(query, {"_id": 0, "password": 0}).limit(limit).to_list(limit)
    return users

# ============== AI ROUTES ==============
@ai_router.post("/recommend-stations")
async def recommend_stations(
    latitude: float,
    longitude: float,
    preferences: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """AI-powered station recommendations"""
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        # Get nearby stations
        stations = await db.stations.find({"is_active": True}, {"_id": 0}).to_list(100)
        
        # Calculate distances and filter
        nearby = []
        for station in stations:
            distance = calculate_distance(
                latitude, longitude,
                station["location"]["latitude"],
                station["location"]["longitude"]
            )
            if distance <= 50:  # 50km radius
                station["distance_km"] = round(distance, 2)
                nearby.append(station)
        
        nearby.sort(key=lambda x: x["distance_km"])
        nearby = nearby[:10]  # Top 10
        
        # Prepare station info for AI
        station_info = "\n".join([
            f"- {s['name']}: {s['distance_km']}km away, connectors: {len(s['connectors'])}, amenities: {', '.join(s.get('amenities', []))}"
            for s in nearby
        ])
        
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"recommend_{current_user['id']}_{datetime.now().timestamp()}",
            system_message="You are an EV charging assistant for Morocco. Help users find the best charging stations based on their needs. Be concise and helpful."
        )
        chat.with_model("openai", "gpt-5.2")
        
        user_query = f"""
Based on the user's location and these nearby EV charging stations:

{station_info}

User preferences: {preferences or "No specific preferences"}

Recommend the top 3 stations and explain why each would be a good choice. Consider distance, available amenities, and connector variety.
"""
        
        message = UserMessage(text=user_query)
        response = await chat.send_message(message)
        
        return {
            "recommendations": response,
            "stations": nearby[:3]
        }
        
    except Exception as e:
        logger.error(f"AI recommendation error: {str(e)}")
        # Fallback to simple distance-based recommendation
        stations = await db.stations.find({"is_active": True}, {"_id": 0}).to_list(100)
        nearby = []
        for station in stations:
            distance = calculate_distance(
                latitude, longitude,
                station["location"]["latitude"],
                station["location"]["longitude"]
            )
            if distance <= 50:
                station["distance_km"] = round(distance, 2)
                nearby.append(station)
        
        nearby.sort(key=lambda x: x["distance_km"])
        return {
            "recommendations": "Here are the nearest stations:",
            "stations": nearby[:3]
        }

@ai_router.post("/estimate-charging")
async def estimate_charging_time(
    connector_power_kw: float,
    current_battery_percent: float,
    target_battery_percent: float,
    battery_capacity_kwh: float
):
    """Estimate charging time and cost"""
    energy_needed = battery_capacity_kwh * (target_battery_percent - current_battery_percent) / 100
    
    # Account for charging curve (slower at higher percentages)
    if target_battery_percent > 80:
        efficiency = 0.7  # Slower above 80%
    else:
        efficiency = 0.9
    
    charging_time_hours = energy_needed / (connector_power_kw * efficiency)
    charging_time_minutes = round(charging_time_hours * 60)
    
    return {
        "energy_needed_kwh": round(energy_needed, 2),
        "estimated_time_minutes": charging_time_minutes,
        "estimated_time_formatted": f"{charging_time_minutes // 60}h {charging_time_minutes % 60}m"
    }

# ============== REFERENCE DATA ROUTES ==============
@api_router.get("/amenities")
async def get_amenities():
    """Get available amenities"""
    return [
        {"name": "WiFi", "icon": "wifi"},
        {"name": "Restaurant", "icon": "utensils"},
        {"name": "Coffee", "icon": "coffee"},
        {"name": "Restroom", "icon": "toilet"},
        {"name": "Shopping", "icon": "shopping-cart"},
        {"name": "Parking", "icon": "car"},
        {"name": "24/7", "icon": "clock"},
        {"name": "Shelter", "icon": "umbrella"},
        {"name": "Security", "icon": "shield"},
        {"name": "Accessible", "icon": "wheelchair"}
    ]

@api_router.get("/connector-types")
async def get_connector_types():
    """Get available connector types"""
    return [
        {"type": ct.value, "name": ct.value} for ct in ConnectorType
    ]

@api_router.get("/payment-methods")
async def get_payment_methods():
    """Get available payment methods"""
    return [
        {"method": pm.value, "name": pm.value.replace("_", " ").title()} for pm in PaymentMethod
    ]

# ============== OCPP / CITRINEOS ROUTES ==============
CITRINEOS_URL = os.environ.get('CITRINEOS_URL', 'http://localhost:8080')

class OCPPMessage(BaseModel):
    action: str
    payload: Dict[str, Any]
    charger_id: str

class ChargerRegistration(BaseModel):
    charger_id: str
    vendor: str
    model: str
    serial_number: str
    firmware_version: Optional[str] = None

@ocpp_router.post("/boot-notification")
async def handle_boot_notification(charger: ChargerRegistration):
    """Handle OCPP BootNotification from charger via CitrineOS"""
    logger.info(f"BootNotification from charger: {charger.charger_id}")
    
    # Store charger info
    charger_data = {
        "charger_id": charger.charger_id,
        "vendor": charger.vendor,
        "model": charger.model,
        "serial_number": charger.serial_number,
        "firmware_version": charger.firmware_version,
        "status": "online",
        "last_heartbeat": datetime.now(timezone.utc).isoformat(),
        "registered_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.chargers.update_one(
        {"charger_id": charger.charger_id},
        {"$set": charger_data},
        upsert=True
    )
    
    return {
        "status": "Accepted",
        "currentTime": datetime.now(timezone.utc).isoformat(),
        "interval": 300  # Heartbeat interval in seconds
    }

class StatusNotificationRequest(BaseModel):
    charger_id: str
    connector_id: int
    status: str
    evse_id: Optional[int] = None
    timestamp: Optional[str] = None
    error_code: Optional[str] = None

@ocpp_router.post("/status-notification")
async def handle_status_notification(request: StatusNotificationRequest):
    """Handle OCPP StatusNotification from charger"""
    logger.info(f"StatusNotification: charger={request.charger_id}, connector={request.connector_id}, status={request.status}")
    
    # Map OCPP status to our status
    status_map = {
        "Available": "available",
        "Preparing": "busy",
        "Charging": "charging",
        "SuspendedEVSE": "busy",
        "SuspendedEV": "busy",
        "Finishing": "busy",
        "Reserved": "busy",
        "Unavailable": "offline",
        "Faulted": "faulted"
    }
    
    mapped_status = status_map.get(request.status, "offline")
    
    # Update connector status in station
    # Find station with matching charger_id and update connector
    await db.chargers.update_one(
        {"charger_id": request.charger_id},
        {"$set": {
            "status": mapped_status,
            "last_status_update": datetime.now(timezone.utc).isoformat(),
            "error_code": request.error_code
        }}
    )
    
    return {"status": "Accepted"}

class HeartbeatRequest(BaseModel):
    charger_id: str

@ocpp_router.post("/heartbeat")
async def handle_heartbeat(request: HeartbeatRequest):
    """Handle OCPP Heartbeat from charger"""
    await db.chargers.update_one(
        {"charger_id": request.charger_id},
        {"$set": {"last_heartbeat": datetime.now(timezone.utc).isoformat()}}
    )
    return {"currentTime": datetime.now(timezone.utc).isoformat()}

@ocpp_router.post("/authorize")
async def handle_authorize(id_tag: str, charger_id: str):
    """Handle OCPP Authorize request"""
    # Check if user has valid subscription or balance
    user = await db.users.find_one({"id": id_tag})
    
    if user and user.get("subscription_active"):
        return {"idTagInfo": {"status": "Accepted"}}
    
    # Check for valid QR token
    qr_token = await db.qr_tokens.find_one({"token": id_tag, "used": False})
    if qr_token:
        return {"idTagInfo": {"status": "Accepted"}}
    
    return {"idTagInfo": {"status": "Invalid"}}

@ocpp_router.post("/start-transaction")
async def handle_start_transaction(
    charger_id: str,
    connector_id: int,
    id_tag: str,
    meter_start: int,
    timestamp: str
):
    """Handle OCPP StartTransaction from charger"""
    transaction_id = str(uuid.uuid4())
    
    session_data = {
        "id": transaction_id,
        "charger_id": charger_id,
        "connector_id": str(connector_id),
        "user_id": id_tag,
        "meter_start": meter_start,
        "start_time": timestamp,
        "status": "charging",
        "ocpp_transaction": True,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.sessions.insert_one(session_data)
    
    return {"transactionId": transaction_id, "idTagInfo": {"status": "Accepted"}}

@ocpp_router.post("/stop-transaction")
async def handle_stop_transaction(
    transaction_id: str,
    meter_stop: int,
    timestamp: str,
    reason: Optional[str] = None
):
    """Handle OCPP StopTransaction from charger"""
    session = await db.sessions.find_one({"id": transaction_id})
    
    if session:
        meter_start = session.get("meter_start", 0)
        energy_kwh = (meter_stop - meter_start) / 1000  # Convert Wh to kWh
        
        await db.sessions.update_one(
            {"id": transaction_id},
            {"$set": {
                "meter_stop": meter_stop,
                "end_time": timestamp,
                "energy_delivered_kwh": energy_kwh,
                "status": "completed",
                "stop_reason": reason
            }}
        )
    
    return {"idTagInfo": {"status": "Accepted"}}

@ocpp_router.post("/meter-values")
async def handle_meter_values(
    transaction_id: str,
    meter_value: float,
    timestamp: str
):
    """Handle OCPP MeterValues from charger"""
    await db.meter_values.insert_one({
        "transaction_id": transaction_id,
        "value": meter_value,
        "timestamp": timestamp,
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    return {"status": "Accepted"}

@ocpp_router.post("/remote-start/{charger_id}/{connector_id}")
async def remote_start_transaction(
    charger_id: str,
    connector_id: int,
    id_tag: str,
    current_user: dict = Depends(get_current_user)
):
    """Send RemoteStartTransaction to charger via CitrineOS"""
    logger.info(f"RemoteStart: charger={charger_id}, connector={connector_id}, user={id_tag}")
    
    # In production, this would call CitrineOS API
    # For now, return success and create pending session
    session_id = str(uuid.uuid4())
    
    session_data = {
        "id": session_id,
        "charger_id": charger_id,
        "connector_id": str(connector_id),
        "user_id": current_user["id"],
        "status": "pending",
        "remote_start": True,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.sessions.insert_one(session_data)
    
    return {
        "status": "Accepted",
        "session_id": session_id,
        "message": "Remote start command sent to charger"
    }

@ocpp_router.post("/remote-stop/{transaction_id}")
async def remote_stop_transaction(
    transaction_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Send RemoteStopTransaction to charger via CitrineOS"""
    session = await db.sessions.find_one({"id": transaction_id})
    
    if not session:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    # In production, this would call CitrineOS API
    return {
        "status": "Accepted",
        "message": "Remote stop command sent to charger"
    }

@ocpp_router.get("/chargers")
async def get_connected_chargers(current_user: dict = Depends(get_current_user)):
    """Get list of all connected chargers"""
    if current_user["role"] not in [UserRole.ADMIN.value, UserRole.OPERATOR.value]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    chargers = await db.chargers.find({}, {"_id": 0}).to_list(1000)
    return chargers

# ============== WEBHOOKS ROUTES ==============
class WebhookConfig(BaseModel):
    name: str
    url: str
    events: List[str]
    active: bool = True
    secret: Optional[str] = None

@webhooks_router.get("")
async def get_webhooks(current_user: dict = Depends(get_current_user)):
    """Get all configured webhooks"""
    if current_user["role"] not in [UserRole.ADMIN.value, UserRole.OPERATOR.value]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    webhooks = await db.webhooks.find({}, {"_id": 0}).to_list(100)
    return webhooks

@webhooks_router.post("")
async def create_webhook(webhook: WebhookConfig, current_user: dict = Depends(get_current_user)):
    """Create a new webhook configuration"""
    if current_user["role"] != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    webhook_data = {
        "id": str(uuid.uuid4()),
        **webhook.model_dump(),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "created_by": current_user["id"]
    }
    
    await db.webhooks.insert_one(webhook_data)
    return {"message": "Webhook created", "id": webhook_data["id"]}

@webhooks_router.delete("/{webhook_id}")
async def delete_webhook(webhook_id: str, current_user: dict = Depends(get_current_user)):
    """Delete a webhook"""
    if current_user["role"] != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.webhooks.delete_one({"id": webhook_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Webhook not found")
    
    return {"message": "Webhook deleted"}

async def trigger_webhooks(event_type: str, payload: Dict[str, Any]):
    """Trigger all webhooks subscribed to an event type"""
    webhooks = await db.webhooks.find({"active": True, "events": event_type}, {"_id": 0}).to_list(100)
    
    import httpx
    
    for webhook in webhooks:
        try:
            async with httpx.AsyncClient() as client:
                await client.post(
                    webhook["url"],
                    json={
                        "event": event_type,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "payload": payload
                    },
                    timeout=10.0
                )
                logger.info(f"Webhook triggered: {webhook['name']} for event {event_type}")
        except Exception as e:
            logger.error(f"Webhook failed: {webhook['name']} - {str(e)}")

@webhooks_router.post("/test/{webhook_id}")
async def test_webhook(webhook_id: str, current_user: dict = Depends(get_current_user)):
    """Test a webhook by sending a test event"""
    if current_user["role"] != UserRole.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    webhook = await db.webhooks.find_one({"id": webhook_id}, {"_id": 0})
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    
    import httpx
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                webhook["url"],
                json={
                    "event": "webhook.test",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "payload": {"test": True, "message": "This is a test webhook from WATTSC"}
                },
                timeout=10.0
            )
            return {
                "success": True,
                "status_code": response.status_code,
                "message": "Test webhook sent successfully"
            }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to send test webhook"
        }

# Health check
@api_router.get("/health")
async def health_check():
    return {"status": "healthy", "service": "wattsc-ev-cpms"}

# Include all routers
api_router.include_router(auth_router)
api_router.include_router(stations_router)
api_router.include_router(sessions_router)
api_router.include_router(payments_router)
api_router.include_router(subscriptions_router)
api_router.include_router(users_router)
api_router.include_router(admin_router)
api_router.include_router(ai_router)
api_router.include_router(qr_router)
api_router.include_router(reservations_router)
api_router.include_router(ocpp_router)
api_router.include_router(webhooks_router)

# Import CitrineOS integration
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
try:
    from citrineos import citrineos_router, get_ocpp_server
    api_router.include_router(citrineos_router)
    CITRINEOS_ENABLED = True
    logger.info("CitrineOS OCPP module loaded successfully")
except ImportError as e:
    logger.warning(f"CitrineOS module not available: {e}")
    CITRINEOS_ENABLED = False

# Import OCPI roaming module
try:
    from citrineos.ocpi import ocpi_router
    api_router.include_router(ocpi_router)
    logger.info("OCPI roaming module loaded successfully")
except ImportError as e:
    logger.warning(f"OCPI module not available: {e}")

# Import Plug & Charge module
try:
    from citrineos.plug_and_charge import pnc_router
    api_router.include_router(pnc_router)
    logger.info("Plug & Charge module loaded successfully")
except ImportError as e:
    logger.warning(f"Plug & Charge module not available: {e}")

# Import Dynamic Pricing module
try:
    from citrineos.dynamic_pricing import pricing_router
    api_router.include_router(pricing_router)
    logger.info("Dynamic Pricing module loaded successfully")
except ImportError as e:
    logger.warning(f"Dynamic Pricing module not available: {e}")

# Import Real-time Notifications module
try:
    from citrineos.notifications import notifications_router, notify_session_started, notify_session_completed, notify_payment_success
    api_router.include_router(notifications_router)
    logger.info("Real-time Notifications module loaded successfully")
except ImportError as e:
    logger.warning(f"Notifications module not available: {e}")

# Import Email Notifications module
try:
    from citrineos.email_notifications import email_router, send_welcome_notification, send_session_complete_notification
    api_router.include_router(email_router)
    logger.info("Email Notifications module loaded successfully")
except ImportError as e:
    logger.warning(f"Email module not available: {e}")

# Import Advanced Analytics module
try:
    from citrineos.analytics import analytics_router
    api_router.include_router(analytics_router)
    logger.info("Advanced Analytics module loaded successfully")
except ImportError as e:
    logger.warning(f"Analytics module not available: {e}")

app.include_router(api_router)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Seed demo data on startup
@app.on_event("startup")
async def seed_demo_data():
    """Seed demo stations if database is empty"""
    stations_count = await db.stations.count_documents({})
    if stations_count == 0:
        logger.info("Seeding demo stations...")
        demo_stations = [
            {
                "id": str(uuid.uuid4()),
                "name": "WATTSC Station Casablanca - Morocco Mall",
                "location": {
                    "latitude": 33.5715,
                    "longitude": -7.6471,
                    "address": "Morocco Mall, Boulevard de l'Ocean",
                    "city": "Casablanca",
                    "country": "Morocco"
                },
                "connectors": [
                    {"id": str(uuid.uuid4()), "connector_type": "CCS2", "power_kw": 150, "status": "available", "price_per_kwh": 3.5},
                    {"id": str(uuid.uuid4()), "connector_type": "Type2", "power_kw": 22, "status": "available", "price_per_kwh": 2.5},
                    {"id": str(uuid.uuid4()), "connector_type": "CHAdeMO", "power_kw": 50, "status": "charging", "price_per_kwh": 3.0}
                ],
                "amenities": ["WiFi", "Restaurant", "Shopping", "Parking", "Restroom"],
                "payment_methods": ["stripe", "cmi", "subscription"],
                "is_active": True,
                "opening_hours": "08:00-22:00",
                "description": "Fast charging station at Morocco Mall with shopping and dining options",
                "images": ["https://images.unsplash.com/photo-1760538978585-f82dc257ec15?w=800"],
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "id": str(uuid.uuid4()),
                "name": "WATTSC Station Rabat - Agdal",
                "location": {
                    "latitude": 33.9911,
                    "longitude": -6.8498,
                    "address": "Avenue Mohammed V, Agdal",
                    "city": "Rabat",
                    "country": "Morocco"
                },
                "connectors": [
                    {"id": str(uuid.uuid4()), "connector_type": "CCS2", "power_kw": 100, "status": "available", "price_per_kwh": 3.2},
                    {"id": str(uuid.uuid4()), "connector_type": "Type2", "power_kw": 22, "status": "available", "price_per_kwh": 2.3}
                ],
                "amenities": ["WiFi", "Coffee", "Parking", "24/7"],
                "payment_methods": ["stripe", "cmi"],
                "is_active": True,
                "opening_hours": "24/7",
                "description": "24/7 charging station in the heart of Rabat",
                "images": [],
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "id": str(uuid.uuid4()),
                "name": "WATTSC Station Marrakech - Gueliz",
                "location": {
                    "latitude": 31.6340,
                    "longitude": -8.0030,
                    "address": "Avenue Mohammed V, Gueliz",
                    "city": "Marrakech",
                    "country": "Morocco"
                },
                "connectors": [
                    {"id": str(uuid.uuid4()), "connector_type": "CCS2", "power_kw": 120, "status": "available", "price_per_kwh": 3.3},
                    {"id": str(uuid.uuid4()), "connector_type": "Type2", "power_kw": 11, "status": "busy", "price_per_kwh": 2.0},
                    {"id": str(uuid.uuid4()), "connector_type": "Type2", "power_kw": 22, "status": "available", "price_per_kwh": 2.5}
                ],
                "amenities": ["WiFi", "Restaurant", "Coffee", "Parking", "Shelter"],
                "payment_methods": ["stripe", "subscription"],
                "is_active": True,
                "opening_hours": "06:00-23:00",
                "description": "Modern charging hub in Marrakech with local cuisine nearby",
                "images": [],
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "id": str(uuid.uuid4()),
                "name": "WATTSC Station Tangier - Port",
                "location": {
                    "latitude": 35.7595,
                    "longitude": -5.8340,
                    "address": "Boulevard Mohammed VI, Port Area",
                    "city": "Tangier",
                    "country": "Morocco"
                },
                "connectors": [
                    {"id": str(uuid.uuid4()), "connector_type": "CCS2", "power_kw": 150, "status": "available", "price_per_kwh": 3.4},
                    {"id": str(uuid.uuid4()), "connector_type": "CHAdeMO", "power_kw": 50, "status": "available", "price_per_kwh": 2.8}
                ],
                "amenities": ["WiFi", "Parking", "Security", "24/7"],
                "payment_methods": ["stripe", "cmi", "qr_pay"],
                "is_active": True,
                "opening_hours": "24/7",
                "description": "Strategic charging point near Tangier port",
                "images": [],
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "id": str(uuid.uuid4()),
                "name": "WATTSC Station Fes - Medina",
                "location": {
                    "latitude": 34.0331,
                    "longitude": -5.0003,
                    "address": "Place R'cif, Near Medina",
                    "city": "Fes",
                    "country": "Morocco"
                },
                "connectors": [
                    {"id": str(uuid.uuid4()), "connector_type": "Type2", "power_kw": 22, "status": "available", "price_per_kwh": 2.2},
                    {"id": str(uuid.uuid4()), "connector_type": "Type2", "power_kw": 11, "status": "offline", "price_per_kwh": 1.8}
                ],
                "amenities": ["Parking", "Restroom", "Accessible"],
                "payment_methods": ["stripe", "at_station"],
                "is_active": True,
                "opening_hours": "07:00-21:00",
                "description": "Convenient charging near Fes Medina entrance",
                "images": [],
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            },
            {
                "id": str(uuid.uuid4()),
                "name": "WATTSC Station Agadir - Beach",
                "location": {
                    "latitude": 30.4278,
                    "longitude": -9.5981,
                    "address": "Boulevard du 20 Août, Beach Area",
                    "city": "Agadir",
                    "country": "Morocco"
                },
                "connectors": [
                    {"id": str(uuid.uuid4()), "connector_type": "CCS2", "power_kw": 100, "status": "available", "price_per_kwh": 3.0},
                    {"id": str(uuid.uuid4()), "connector_type": "Type2", "power_kw": 22, "status": "charging", "price_per_kwh": 2.4}
                ],
                "amenities": ["WiFi", "Restaurant", "Coffee", "Parking", "Shelter"],
                "payment_methods": ["stripe", "cmi", "subscription"],
                "is_active": True,
                "opening_hours": "06:00-00:00",
                "description": "Beachfront charging station with ocean views",
                "images": [],
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        ]
        
        await db.stations.insert_many(demo_stations)
        logger.info(f"Seeded {len(demo_stations)} demo stations")
    
    # Create admin user if not exists
    admin_exists = await db.users.find_one({"email": "admin@wattsc.ma"})
    if not admin_exists:
        admin_user = {
            "id": str(uuid.uuid4()),
            "email": "admin@wattsc.ma",
            "full_name": "WATTSC Admin",
            "phone": "+212600000000",
            "role": UserRole.ADMIN.value,
            "password": get_password_hash("admin123"),
            "subscription_plan": SubscriptionPlan.ENTERPRISE.value,
            "subscription_active": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "avatar_url": "https://api.dicebear.com/7.x/avataaars/svg?seed=admin"
        }
        await db.users.insert_one(admin_user)
        logger.info("Created admin user: admin@wattsc.ma / admin123")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

# Start CitrineOS OCPP Server in background
@app.on_event("startup")
async def start_citrineos():
    """Start CitrineOS OCPP WebSocket server"""
    if CITRINEOS_ENABLED:
        import asyncio
        try:
            server = get_ocpp_server()
            # Start in background without awaiting
            asyncio.create_task(server.start())
            logger.info("CitrineOS OCPP WebSocket server starting on ws://0.0.0.0:9000")
        except Exception as e:
            logger.error(f"Failed to start CitrineOS: {e}")

