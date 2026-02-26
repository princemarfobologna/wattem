"""
Advanced Analytics Module
=========================
This module provides comprehensive analytics and reporting for the WATTSC platform.

Features:
- Revenue analytics
- Energy consumption reports
- Station utilization metrics
- User growth trends
- Session performance analytics
- Geographic distribution
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
from enum import Enum
import logging
import os

logger = logging.getLogger("Analytics")

# Create router
analytics_router = APIRouter(prefix="/analytics", tags=["Analytics"])


# ==================== Enums ====================

class TimeRange(str, Enum):
    TODAY = "today"
    WEEK = "week"
    MONTH = "month"
    QUARTER = "quarter"
    YEAR = "year"
    ALL = "all"

class GroupBy(str, Enum):
    HOUR = "hour"
    DAY = "day"
    WEEK = "week"
    MONTH = "month"


# ==================== Models ====================

class RevenueAnalytics(BaseModel):
    total_revenue: float
    period_revenue: float
    growth_percentage: float
    by_payment_method: Dict[str, float]
    by_station: List[Dict[str, Any]]
    daily_trend: List[Dict[str, Any]]

class EnergyAnalytics(BaseModel):
    total_energy_kwh: float
    period_energy_kwh: float
    growth_percentage: float
    by_connector_type: Dict[str, float]
    by_station: List[Dict[str, Any]]
    daily_trend: List[Dict[str, Any]]

class StationUtilization(BaseModel):
    station_id: str
    station_name: str
    total_sessions: int
    total_energy_kwh: float
    total_revenue: float
    avg_session_duration: float
    utilization_rate: float
    peak_hours: List[int]

class UserAnalytics(BaseModel):
    total_users: int
    active_users: int
    new_users_period: int
    by_role: Dict[str, int]
    growth_trend: List[Dict[str, Any]]
    retention_rate: float


# ==================== Helper Functions ====================

def get_date_range(time_range: TimeRange) -> tuple:
    """Get start and end dates for the specified time range"""
    now = datetime.now(timezone.utc)
    
    if time_range == TimeRange.TODAY:
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif time_range == TimeRange.WEEK:
        start = now - timedelta(days=7)
    elif time_range == TimeRange.MONTH:
        start = now - timedelta(days=30)
    elif time_range == TimeRange.QUARTER:
        start = now - timedelta(days=90)
    elif time_range == TimeRange.YEAR:
        start = now - timedelta(days=365)
    else:
        start = datetime(2020, 1, 1, tzinfo=timezone.utc)
    
    return start, now

def calculate_growth(current: float, previous: float) -> float:
    """Calculate growth percentage"""
    if previous == 0:
        return 100 if current > 0 else 0
    return round(((current - previous) / previous) * 100, 2)


# ==================== API Endpoints ====================

@analytics_router.get("/overview")
async def get_analytics_overview(time_range: TimeRange = TimeRange.MONTH):
    """Get comprehensive analytics overview"""
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    try:
        start_date, end_date = get_date_range(time_range)
        previous_start = start_date - (end_date - start_date)
        
        # Current period stats
        current_sessions = await db.sessions.find({
            "status": "completed"
        }, {"_id": 0}).to_list(10000)
        
        total_revenue = sum(s.get("total_amount", 0) for s in current_sessions)
        total_energy = sum(s.get("energy_delivered_kwh", 0) for s in current_sessions)
        total_sessions = len(current_sessions)
        
        # Station count
        total_stations = await db.stations.count_documents({})
        
        # User count
        total_users = await db.users.count_documents({})
        
        # Active connectors
        stations = await db.stations.find({}, {"_id": 0, "connectors": 1}).to_list(1000)
        total_connectors = sum(len(s.get("connectors", [])) for s in stations)
        available_connectors = sum(
            len([c for c in s.get("connectors", []) if c.get("status") == "available"])
            for s in stations
        )
        
        # Calculate averages
        avg_session_duration = 0
        avg_session_energy = 0
        if total_sessions > 0:
            durations = [s.get("duration_minutes", 0) for s in current_sessions if s.get("duration_minutes")]
            energies = [s.get("energy_delivered_kwh", 0) for s in current_sessions if s.get("energy_delivered_kwh")]
            avg_session_duration = sum(durations) / len(durations) if durations else 0
            avg_session_energy = sum(energies) / len(energies) if energies else 0
        
        return {
            "time_range": time_range.value,
            "period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat()
            },
            "summary": {
                "total_revenue": round(total_revenue, 2),
                "total_energy_kwh": round(total_energy, 2),
                "total_sessions": total_sessions,
                "total_stations": total_stations,
                "total_users": total_users,
                "total_connectors": total_connectors,
                "available_connectors": available_connectors
            },
            "averages": {
                "session_duration_minutes": round(avg_session_duration, 1),
                "session_energy_kwh": round(avg_session_energy, 2),
                "revenue_per_session": round(total_revenue / total_sessions, 2) if total_sessions > 0 else 0
            },
            "utilization": {
                "connector_availability": round(available_connectors / total_connectors * 100, 1) if total_connectors > 0 else 0,
                "sessions_per_station": round(total_sessions / total_stations, 1) if total_stations > 0 else 0
            }
        }
        
    finally:
        client.close()

@analytics_router.get("/revenue")
async def get_revenue_analytics(
    time_range: TimeRange = TimeRange.MONTH,
    group_by: GroupBy = GroupBy.DAY
):
    """Get detailed revenue analytics"""
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    try:
        start_date, end_date = get_date_range(time_range)
        
        # Get all completed sessions with payments
        sessions = await db.sessions.find({
            "status": "completed"
        }, {"_id": 0}).to_list(10000)
        
        # Calculate total revenue
        total_revenue = sum(s.get("total_amount", 0) for s in sessions)
        
        # Revenue by payment method
        payments = await db.payments.find({
            "status": "completed"
        }, {"_id": 0, "payment_method": 1, "amount": 1}).to_list(10000)
        
        by_payment_method = {}
        for p in payments:
            method = p.get("payment_method", "unknown")
            by_payment_method[method] = by_payment_method.get(method, 0) + p.get("amount", 0)
        
        # Revenue by station
        station_revenue = {}
        for s in sessions:
            station_id = s.get("station_id", "unknown")
            station_revenue[station_id] = station_revenue.get(station_id, 0) + s.get("total_amount", 0)
        
        # Get station names
        stations = await db.stations.find({}, {"_id": 0, "id": 1, "name": 1}).to_list(1000)
        station_names = {s["id"]: s.get("name", "Unknown") for s in stations}
        
        by_station = [
            {"station_id": sid, "station_name": station_names.get(sid, "Unknown"), "revenue": round(rev, 2)}
            for sid, rev in sorted(station_revenue.items(), key=lambda x: x[1], reverse=True)[:10]
        ]
        
        # Daily trend (last 30 days)
        daily_trend = []
        for i in range(30):
            day = end_date - timedelta(days=i)
            day_str = day.strftime("%Y-%m-%d")
            day_revenue = sum(
                s.get("total_amount", 0) for s in sessions
                if s.get("end_time", "")[:10] == day_str
            )
            daily_trend.append({
                "date": day_str,
                "revenue": round(day_revenue, 2)
            })
        
        daily_trend.reverse()
        
        return {
            "time_range": time_range.value,
            "total_revenue": round(total_revenue, 2),
            "currency": "MAD",
            "by_payment_method": {k: round(v, 2) for k, v in by_payment_method.items()},
            "top_stations": by_station,
            "daily_trend": daily_trend
        }
        
    finally:
        client.close()

@analytics_router.get("/energy")
async def get_energy_analytics(time_range: TimeRange = TimeRange.MONTH):
    """Get energy consumption analytics"""
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    try:
        start_date, end_date = get_date_range(time_range)
        
        # Get all completed sessions
        sessions = await db.sessions.find({
            "status": "completed"
        }, {"_id": 0}).to_list(10000)
        
        total_energy = sum(s.get("energy_delivered_kwh", 0) for s in sessions)
        
        # Energy by connector type (from stations)
        stations = await db.stations.find({}, {"_id": 0, "id": 1, "name": 1, "connectors": 1}).to_list(1000)
        
        station_info = {}
        connector_types = {}
        for station in stations:
            station_info[station["id"]] = station.get("name", "Unknown")
            for conn in station.get("connectors", []):
                conn_type = conn.get("connector_type", "Unknown")
                if conn_type not in connector_types:
                    connector_types[conn_type] = 0
        
        # Energy by station
        station_energy = {}
        for s in sessions:
            station_id = s.get("station_id", "unknown")
            station_energy[station_id] = station_energy.get(station_id, 0) + s.get("energy_delivered_kwh", 0)
        
        by_station = [
            {"station_id": sid, "station_name": station_info.get(sid, "Unknown"), "energy_kwh": round(energy, 2)}
            for sid, energy in sorted(station_energy.items(), key=lambda x: x[1], reverse=True)[:10]
        ]
        
        # Daily trend
        daily_trend = []
        for i in range(30):
            day = end_date - timedelta(days=i)
            day_str = day.strftime("%Y-%m-%d")
            day_energy = sum(
                s.get("energy_delivered_kwh", 0) for s in sessions
                if s.get("end_time", "")[:10] == day_str
            )
            daily_trend.append({
                "date": day_str,
                "energy_kwh": round(day_energy, 2)
            })
        
        daily_trend.reverse()
        
        # CO2 saved (average: 0.5 kg CO2 per kWh compared to gasoline)
        co2_saved_kg = total_energy * 0.5
        
        return {
            "time_range": time_range.value,
            "total_energy_kwh": round(total_energy, 2),
            "environmental_impact": {
                "co2_saved_kg": round(co2_saved_kg, 2),
                "trees_equivalent": round(co2_saved_kg / 21, 1)  # 1 tree absorbs ~21 kg CO2/year
            },
            "top_stations": by_station,
            "daily_trend": daily_trend
        }
        
    finally:
        client.close()

@analytics_router.get("/stations/utilization")
async def get_station_utilization():
    """Get station utilization metrics"""
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    try:
        # Get all stations
        stations = await db.stations.find({}, {"_id": 0}).to_list(1000)
        
        # Get all sessions
        sessions = await db.sessions.find({}, {"_id": 0}).to_list(10000)
        
        utilization_data = []
        
        for station in stations:
            station_id = station["id"]
            station_sessions = [s for s in sessions if s.get("station_id") == station_id]
            
            total_sessions = len(station_sessions)
            total_energy = sum(s.get("energy_delivered_kwh", 0) for s in station_sessions)
            total_revenue = sum(s.get("total_amount", 0) for s in station_sessions)
            
            durations = [s.get("duration_minutes", 0) for s in station_sessions if s.get("duration_minutes")]
            avg_duration = sum(durations) / len(durations) if durations else 0
            
            # Calculate utilization rate (sessions / connectors / 30 days)
            num_connectors = len(station.get("connectors", []))
            utilization_rate = (total_sessions / (num_connectors * 30 * 24)) * 100 if num_connectors > 0 else 0
            
            # Find peak hours (simplified)
            peak_hours = [9, 12, 18]  # Default peak hours
            
            utilization_data.append({
                "station_id": station_id,
                "station_name": station.get("name", "Unknown"),
                "city": station.get("city", ""),
                "total_sessions": total_sessions,
                "total_energy_kwh": round(total_energy, 2),
                "total_revenue": round(total_revenue, 2),
                "avg_session_duration_minutes": round(avg_duration, 1),
                "utilization_rate": round(utilization_rate, 2),
                "num_connectors": num_connectors,
                "status": station.get("status", "unknown")
            })
        
        # Sort by utilization rate
        utilization_data.sort(key=lambda x: x["utilization_rate"], reverse=True)
        
        return {
            "stations": utilization_data,
            "summary": {
                "total_stations": len(stations),
                "avg_utilization": round(sum(s["utilization_rate"] for s in utilization_data) / len(utilization_data), 2) if utilization_data else 0,
                "highest_utilization": utilization_data[0]["station_name"] if utilization_data else None,
                "lowest_utilization": utilization_data[-1]["station_name"] if utilization_data else None
            }
        }
        
    finally:
        client.close()

@analytics_router.get("/users")
async def get_user_analytics(time_range: TimeRange = TimeRange.MONTH):
    """Get user analytics and growth metrics"""
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    try:
        start_date, end_date = get_date_range(time_range)
        
        # Get all users
        users = await db.users.find({}, {"_id": 0, "role": 1, "created_at": 1}).to_list(10000)
        
        total_users = len(users)
        
        # Users by role
        by_role = {}
        for user in users:
            role = user.get("role", "driver")
            by_role[role] = by_role.get(role, 0) + 1
        
        # New users in period (using created_at)
        new_users = 0  # Would need created_at tracking
        
        # Get active users (users with sessions in the period)
        sessions = await db.sessions.find({}, {"_id": 0, "user_id": 1}).to_list(10000)
        active_user_ids = set(s.get("user_id") for s in sessions if s.get("user_id"))
        active_users = len(active_user_ids)
        
        # Subscription stats
        subscriptions = await db.subscriptions.find({
            "status": "active"
        }, {"_id": 0, "plan": 1}).to_list(10000)
        
        subscription_breakdown = {}
        for sub in subscriptions:
            plan = sub.get("plan", "free")
            subscription_breakdown[plan] = subscription_breakdown.get(plan, 0) + 1
        
        return {
            "time_range": time_range.value,
            "total_users": total_users,
            "active_users": active_users,
            "activation_rate": round(active_users / total_users * 100, 1) if total_users > 0 else 0,
            "by_role": by_role,
            "subscriptions": {
                "total_subscribers": len(subscriptions),
                "by_plan": subscription_breakdown
            }
        }
        
    finally:
        client.close()

@analytics_router.get("/geographic")
async def get_geographic_analytics():
    """Get geographic distribution of stations and usage"""
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    try:
        # Get stations by city
        stations = await db.stations.find({}, {"_id": 0, "city": 1, "location": 1, "id": 1, "connectors": 1}).to_list(1000)
        
        by_city = {}
        for station in stations:
            # City can be at top level or nested in location object
            city = station.get("city") or station.get("location", {}).get("city") or "Unknown"
            if city not in by_city:
                by_city[city] = {"stations": 0, "connectors": 0}
            by_city[city]["stations"] += 1
            by_city[city]["connectors"] += len(station.get("connectors", []))
        
        # Get sessions by city
        sessions = await db.sessions.find({}, {"_id": 0, "station_id": 1, "energy_delivered_kwh": 1, "total_amount": 1}).to_list(10000)
        
        station_cities = {s["id"]: (s.get("city") or s.get("location", {}).get("city") or "Unknown") for s in stations}
        
        for session in sessions:
            station_id = session.get("station_id")
            city = station_cities.get(station_id, "Unknown")
            if city in by_city:
                by_city[city]["sessions"] = by_city[city].get("sessions", 0) + 1
                by_city[city]["energy_kwh"] = by_city[city].get("energy_kwh", 0) + session.get("energy_delivered_kwh", 0)
                by_city[city]["revenue"] = by_city[city].get("revenue", 0) + session.get("total_amount", 0)
        
        # Format response
        cities = []
        for city, data in by_city.items():
            cities.append({
                "city": city,
                "stations": data["stations"],
                "connectors": data["connectors"],
                "sessions": data.get("sessions", 0),
                "energy_kwh": round(data.get("energy_kwh", 0), 2),
                "revenue": round(data.get("revenue", 0), 2)
            })
        
        cities.sort(key=lambda x: x["revenue"], reverse=True)
        
        return {
            "by_city": cities,
            "total_cities": len(cities),
            "top_city": cities[0]["city"] if cities else None
        }
        
    finally:
        client.close()

@analytics_router.get("/realtime")
async def get_realtime_metrics():
    """Get real-time metrics for live dashboard"""
    from motor.motor_asyncio import AsyncIOMotorClient
    
    client = AsyncIOMotorClient(os.environ.get('MONGO_URL', 'mongodb://localhost:27017'))
    db = client[os.environ.get('DB_NAME', 'wattsc_ev_cpms')]
    
    try:
        # Active sessions
        active_sessions = await db.sessions.count_documents({"status": "charging"})
        
        # Get stations and connector status
        stations = await db.stations.find({}, {"_id": 0, "connectors": 1}).to_list(1000)
        
        total_connectors = 0
        available = 0
        charging = 0
        faulted = 0
        
        for station in stations:
            for conn in station.get("connectors", []):
                total_connectors += 1
                status = conn.get("status", "unknown")
                if status == "available":
                    available += 1
                elif status == "charging":
                    charging += 1
                elif status == "faulted":
                    faulted += 1
        
        # Today's stats
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        today_sessions = await db.sessions.find({
            "status": "completed"
        }, {"_id": 0, "energy_delivered_kwh": 1, "total_amount": 1, "end_time": 1}).to_list(1000)
        
        today_sessions = [s for s in today_sessions if s.get("end_time", "")[:10] == today]
        today_energy = sum(s.get("energy_delivered_kwh", 0) for s in today_sessions)
        today_revenue = sum(s.get("total_amount", 0) for s in today_sessions)
        
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "active_sessions": active_sessions,
            "connectors": {
                "total": total_connectors,
                "available": available,
                "charging": charging,
                "faulted": faulted,
                "utilization_percent": round((charging / total_connectors) * 100, 1) if total_connectors > 0 else 0
            },
            "today": {
                "sessions": len(today_sessions),
                "energy_kwh": round(today_energy, 2),
                "revenue": round(today_revenue, 2)
            }
        }
        
    finally:
        client.close()
