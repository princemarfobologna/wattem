"""
Dynamic Pricing Engine
======================
This module implements a dynamic pricing system for EV charging that adjusts
prices based on various factors:

- Time of day (peak/off-peak)
- Grid load and demand
- Station utilization
- Weather conditions
- Subscription tier discounts
- Special promotions

Version 1.0 - Basic time-of-day and utilization-based pricing
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
from enum import Enum
import logging
import os

logger = logging.getLogger("DynamicPricing")

# Configuration
PRICING_ENABLED = os.environ.get("DYNAMIC_PRICING_ENABLED", "true").lower() == "true"
BASE_PRICE_PER_KWH = float(os.environ.get("BASE_PRICE_PER_KWH", "2.50"))  # MAD
CURRENCY = os.environ.get("PRICING_CURRENCY", "MAD")

# Create router
pricing_router = APIRouter(prefix="/pricing", tags=["Dynamic Pricing"])


# ==================== Enums ====================

class PricingTier(str, Enum):
    ECONOMY = "economy"       # Lowest price, off-peak
    STANDARD = "standard"     # Normal pricing
    PEAK = "peak"            # High demand pricing
    PREMIUM = "premium"      # Highest price, peak + high utilization

class DayType(str, Enum):
    WEEKDAY = "weekday"
    WEEKEND = "weekend"
    HOLIDAY = "holiday"


# ==================== Models ====================

class PriceMultiplier(BaseModel):
    name: str
    factor: float
    description: str
    active: bool = True

class TimePeriod(BaseModel):
    start_hour: int
    end_hour: int
    tier: PricingTier
    multiplier: float

class DynamicPrice(BaseModel):
    station_id: str
    connector_id: Optional[str] = None
    base_price: float
    final_price: float
    currency: str
    tier: PricingTier
    multipliers_applied: List[str]
    valid_from: str
    valid_to: str
    breakdown: Dict[str, float]

class PricingRule(BaseModel):
    id: str
    name: str
    description: str
    rule_type: str  # time_of_day, utilization, grid_load, weather, promotion
    conditions: Dict[str, Any]
    multiplier: float
    active: bool = True
    priority: int = 0


# ==================== Default Pricing Rules ====================

DEFAULT_TIME_PERIODS = [
    # Night (cheap) - 22:00 to 07:00
    {"start_hour": 22, "end_hour": 7, "tier": PricingTier.ECONOMY, "multiplier": 0.7},
    # Morning off-peak - 07:00 to 09:00
    {"start_hour": 7, "end_hour": 9, "tier": PricingTier.STANDARD, "multiplier": 1.0},
    # Morning peak - 09:00 to 11:00
    {"start_hour": 9, "end_hour": 11, "tier": PricingTier.PEAK, "multiplier": 1.3},
    # Midday - 11:00 to 17:00
    {"start_hour": 11, "end_hour": 17, "tier": PricingTier.STANDARD, "multiplier": 1.0},
    # Evening peak - 17:00 to 21:00
    {"start_hour": 17, "end_hour": 21, "tier": PricingTier.PEAK, "multiplier": 1.4},
    # Late evening - 21:00 to 22:00
    {"start_hour": 21, "end_hour": 22, "tier": PricingTier.STANDARD, "multiplier": 1.1},
]

UTILIZATION_MULTIPLIERS = {
    "low": 0.9,      # < 30% utilization
    "normal": 1.0,   # 30-70% utilization
    "high": 1.2,     # 70-90% utilization
    "critical": 1.5  # > 90% utilization
}

SUBSCRIPTION_DISCOUNTS = {
    "free": 0.0,
    "basic": 0.05,      # 5% discount
    "premium": 0.15,    # 15% discount
    "enterprise": 0.25  # 25% discount
}


# ==================== Helper Functions ====================

def get_time_period_multiplier(hour: int) -> tuple:
    """Get pricing multiplier for a given hour"""
    for period in DEFAULT_TIME_PERIODS:
        start = period["start_hour"]
        end = period["end_hour"]
        
        # Handle overnight periods (e.g., 22:00 to 07:00)
        if start > end:
            if hour >= start or hour < end:
                return period["tier"], period["multiplier"]
        else:
            if start <= hour < end:
                return period["tier"], period["multiplier"]
    
    return PricingTier.STANDARD, 1.0

def get_utilization_multiplier(available: int, total: int) -> tuple:
    """Calculate utilization multiplier based on connector availability"""
    if total == 0:
        return "normal", 1.0
    
    utilization = (total - available) / total
    
    if utilization < 0.3:
        return "low", UTILIZATION_MULTIPLIERS["low"]
    elif utilization < 0.7:
        return "normal", UTILIZATION_MULTIPLIERS["normal"]
    elif utilization < 0.9:
        return "high", UTILIZATION_MULTIPLIERS["high"]
    else:
        return "critical", UTILIZATION_MULTIPLIERS["critical"]

def get_subscription_discount(subscription_plan: str) -> float:
    """Get discount based on subscription plan"""
    return SUBSCRIPTION_DISCOUNTS.get(subscription_plan.lower(), 0.0)


# ==================== API Endpoints ====================

@pricing_router.get("/calculate/{station_id}")
async def calculate_price(
    station_id: str,
    connector_id: Optional[str] = None,
    duration_minutes: int = 60,
    subscription_plan: str = "free"
) -> DynamicPrice:
    """
    Calculate dynamic price for a charging session
    
    Takes into account:
    - Time of day
    - Station utilization
    - Subscription discounts
    """
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    try:
        # Get station info
        station = await db.stations.find_one({"id": station_id}, {"_id": 0})
        if not station:
            raise HTTPException(status_code=404, detail="Station not found")
        
        # Base price from station or default
        base_price = station.get("pricing", {}).get("price_per_kwh", BASE_PRICE_PER_KWH)
        
        # Current time
        now = datetime.now(timezone.utc)
        hour = now.hour
        
        # Initialize breakdown
        breakdown = {"base_price": base_price}
        multipliers_applied = []
        final_multiplier = 1.0
        
        # 1. Time of day multiplier
        tier, time_multiplier = get_time_period_multiplier(hour)
        final_multiplier *= time_multiplier
        breakdown["time_of_day"] = time_multiplier
        multipliers_applied.append(f"time_of_day ({tier.value})")
        
        # 2. Utilization multiplier
        connectors = station.get("connectors", [])
        available = sum(1 for c in connectors if c.get("status") == "available")
        total = len(connectors)
        util_level, util_multiplier = get_utilization_multiplier(available, total)
        final_multiplier *= util_multiplier
        breakdown["utilization"] = util_multiplier
        multipliers_applied.append(f"utilization ({util_level})")
        
        # 3. Subscription discount
        discount = get_subscription_discount(subscription_plan)
        if discount > 0:
            final_multiplier *= (1 - discount)
            breakdown["subscription_discount"] = 1 - discount
            multipliers_applied.append(f"subscription ({subscription_plan})")
        
        # Calculate final price
        final_price = round(base_price * final_multiplier, 2)
        
        # Validity period
        valid_from = now.isoformat()
        valid_to = (now + timedelta(minutes=30)).isoformat()  # Price valid for 30 minutes
        
        return DynamicPrice(
            station_id=station_id,
            connector_id=connector_id,
            base_price=base_price,
            final_price=final_price,
            currency=CURRENCY,
            tier=tier,
            multipliers_applied=multipliers_applied,
            valid_from=valid_from,
            valid_to=valid_to,
            breakdown=breakdown
        )
        
    finally:
        client.close()

@pricing_router.get("/estimate")
async def estimate_session_cost(
    station_id: str,
    energy_kwh: float,
    subscription_plan: str = "free"
) -> dict:
    """
    Estimate total cost for a charging session
    """
    # Get current price
    price = await calculate_price(station_id, subscription_plan=subscription_plan)
    
    # Calculate total
    total_cost = round(price.final_price * energy_kwh, 2)
    
    return {
        "station_id": station_id,
        "energy_kwh": energy_kwh,
        "price_per_kwh": price.final_price,
        "total_cost": total_cost,
        "currency": CURRENCY,
        "tier": price.tier.value,
        "breakdown": {
            "base_cost": round(price.base_price * energy_kwh, 2),
            "after_adjustments": total_cost
        },
        "valid_until": price.valid_to
    }

@pricing_router.get("/schedule/{station_id}")
async def get_price_schedule(station_id: str) -> dict:
    """
    Get the full day's pricing schedule for a station
    """
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    try:
        station = await db.stations.find_one({"id": station_id}, {"_id": 0})
        if not station:
            raise HTTPException(status_code=404, detail="Station not found")
        
        base_price = station.get("pricing", {}).get("price_per_kwh", BASE_PRICE_PER_KWH)
        
        # Generate 24-hour schedule
        schedule = []
        for hour in range(24):
            tier, multiplier = get_time_period_multiplier(hour)
            price = round(base_price * multiplier, 2)
            
            schedule.append({
                "hour": hour,
                "time": f"{hour:02d}:00",
                "tier": tier.value,
                "multiplier": multiplier,
                "price_per_kwh": price,
                "currency": CURRENCY
            })
        
        return {
            "station_id": station_id,
            "station_name": station.get("name"),
            "base_price": base_price,
            "currency": CURRENCY,
            "schedule": schedule,
            "generated_at": datetime.now(timezone.utc).isoformat()
        }
        
    finally:
        client.close()

@pricing_router.get("/tiers")
async def get_pricing_tiers() -> dict:
    """
    Get information about pricing tiers
    """
    return {
        "tiers": [
            {
                "tier": PricingTier.ECONOMY.value,
                "description": "Off-peak hours (night)",
                "hours": "22:00 - 07:00",
                "multiplier": 0.7,
                "discount_percent": 30
            },
            {
                "tier": PricingTier.STANDARD.value,
                "description": "Normal hours",
                "hours": "07:00-09:00, 11:00-17:00, 21:00-22:00",
                "multiplier": 1.0,
                "discount_percent": 0
            },
            {
                "tier": PricingTier.PEAK.value,
                "description": "Peak demand hours",
                "hours": "09:00-11:00, 17:00-21:00",
                "multiplier": 1.3,
                "surcharge_percent": 30
            },
            {
                "tier": PricingTier.PREMIUM.value,
                "description": "High demand + High utilization",
                "multiplier": 1.5,
                "surcharge_percent": 50
            }
        ],
        "subscription_discounts": [
            {"plan": "free", "discount": "0%"},
            {"plan": "basic", "discount": "5%"},
            {"plan": "premium", "discount": "15%"},
            {"plan": "enterprise", "discount": "25%"}
        ],
        "utilization_adjustments": [
            {"level": "low (<30%)", "adjustment": "-10%"},
            {"level": "normal (30-70%)", "adjustment": "0%"},
            {"level": "high (70-90%)", "adjustment": "+20%"},
            {"level": "critical (>90%)", "adjustment": "+50%"}
        ]
    }

@pricing_router.get("/current")
async def get_current_pricing_info() -> dict:
    """
    Get current pricing tier and conditions
    """
    now = datetime.now(timezone.utc)
    hour = now.hour
    tier, multiplier = get_time_period_multiplier(hour)
    
    return {
        "current_time": now.isoformat(),
        "current_hour": hour,
        "current_tier": tier.value,
        "current_multiplier": multiplier,
        "base_price_per_kwh": BASE_PRICE_PER_KWH,
        "current_price_per_kwh": round(BASE_PRICE_PER_KWH * multiplier, 2),
        "currency": CURRENCY,
        "next_tier_change": _get_next_tier_change(hour)
    }

def _get_next_tier_change(current_hour: int) -> dict:
    """Calculate when the next pricing tier change occurs"""
    tier_boundaries = [7, 9, 11, 17, 21, 22]
    
    for boundary in tier_boundaries:
        if boundary > current_hour:
            next_tier, next_mult = get_time_period_multiplier(boundary)
            return {
                "hour": boundary,
                "time": f"{boundary:02d}:00",
                "tier": next_tier.value,
                "multiplier": next_mult
            }
    
    # After 22:00, next change is 07:00
    next_tier, next_mult = get_time_period_multiplier(7)
    return {
        "hour": 7,
        "time": "07:00 (tomorrow)",
        "tier": next_tier.value,
        "multiplier": next_mult
    }
