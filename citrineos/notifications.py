"""
Real-time WebSocket Notifications System
=========================================
This module provides real-time notifications to drivers and operators via WebSocket.

Features:
- Session status updates (started, charging, completed)
- Charger availability alerts
- Payment confirmations
- Reservation reminders
- System alerts
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException
from typing import Dict, Set, Optional, List, Any
from datetime import datetime, timezone
from enum import Enum
import json
import asyncio
import logging
import uuid

logger = logging.getLogger("Notifications")

# Create router
notifications_router = APIRouter(prefix="/notifications", tags=["Notifications"])


# ==================== Enums ====================

class NotificationType(str, Enum):
    # Session notifications
    SESSION_STARTED = "session_started"
    SESSION_CHARGING = "session_charging"
    SESSION_COMPLETED = "session_completed"
    SESSION_ERROR = "session_error"
    
    # Charger notifications
    CHARGER_AVAILABLE = "charger_available"
    CHARGER_OFFLINE = "charger_offline"
    CHARGER_FAULTED = "charger_faulted"
    
    # Payment notifications
    PAYMENT_SUCCESS = "payment_success"
    PAYMENT_FAILED = "payment_failed"
    PAYMENT_REQUIRED = "payment_required"
    
    # Reservation notifications
    RESERVATION_CONFIRMED = "reservation_confirmed"
    RESERVATION_REMINDER = "reservation_reminder"
    RESERVATION_STARTING = "reservation_starting"
    RESERVATION_CANCELLED = "reservation_cancelled"
    
    # System notifications
    SYSTEM_ALERT = "system_alert"
    PRICE_CHANGE = "price_change"
    PROMOTION = "promotion"


class NotificationPriority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


# ==================== Connection Manager ====================

class ConnectionManager:
    """Manages WebSocket connections for real-time notifications"""
    
    def __init__(self):
        # user_id -> set of WebSocket connections
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        # station_id -> set of operator WebSocket connections
        self.station_subscribers: Dict[str, Set[WebSocket]] = {}
        # All operator connections for broadcast
        self.operator_connections: Set[WebSocket] = set()
        # Connection metadata
        self.connection_info: Dict[WebSocket, Dict] = {}
        
    async def connect(self, websocket: WebSocket, user_id: str, user_role: str = "driver"):
        """Accept a new WebSocket connection"""
        await websocket.accept()
        
        # Add to user connections
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        self.active_connections[user_id].add(websocket)
        
        # Store connection metadata
        self.connection_info[websocket] = {
            "user_id": user_id,
            "user_role": user_role,
            "connected_at": datetime.now(timezone.utc).isoformat()
        }
        
        # Add operators to operator pool
        if user_role in ["admin", "operator", "cpo"]:
            self.operator_connections.add(websocket)
        
        logger.info(f"WebSocket connected: user={user_id}, role={user_role}")
        
        # Send welcome message
        await self.send_personal(user_id, {
            "type": "connection_established",
            "message": "Connected to WATTSC real-time notifications",
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
    def disconnect(self, websocket: WebSocket):
        """Handle WebSocket disconnection"""
        info = self.connection_info.get(websocket, {})
        user_id = info.get("user_id")
        
        if user_id and user_id in self.active_connections:
            self.active_connections[user_id].discard(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
        
        # Remove from operator pool
        self.operator_connections.discard(websocket)
        
        # Remove from station subscribers
        for station_id in list(self.station_subscribers.keys()):
            self.station_subscribers[station_id].discard(websocket)
            if not self.station_subscribers[station_id]:
                del self.station_subscribers[station_id]
        
        # Clean up metadata
        if websocket in self.connection_info:
            del self.connection_info[websocket]
            
        logger.info(f"WebSocket disconnected: user={user_id}")
        
    async def subscribe_to_station(self, websocket: WebSocket, station_id: str):
        """Subscribe to updates for a specific station"""
        if station_id not in self.station_subscribers:
            self.station_subscribers[station_id] = set()
        self.station_subscribers[station_id].add(websocket)
        
    async def send_personal(self, user_id: str, message: dict):
        """Send message to a specific user (all their connections)"""
        if user_id in self.active_connections:
            disconnected = set()
            for connection in self.active_connections[user_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Failed to send to user {user_id}: {e}")
                    disconnected.add(connection)
            
            # Clean up disconnected
            for conn in disconnected:
                self.disconnect(conn)
                
    async def send_to_station_subscribers(self, station_id: str, message: dict):
        """Send message to all subscribers of a station"""
        if station_id in self.station_subscribers:
            disconnected = set()
            for connection in self.station_subscribers[station_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Failed to send to station subscriber: {e}")
                    disconnected.add(connection)
            
            for conn in disconnected:
                self.disconnect(conn)
                
    async def broadcast_to_operators(self, message: dict):
        """Broadcast message to all operators"""
        disconnected = set()
        for connection in self.operator_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Failed to broadcast to operator: {e}")
                disconnected.add(connection)
        
        for conn in disconnected:
            self.disconnect(conn)
            
    async def broadcast_all(self, message: dict):
        """Broadcast message to all connected users"""
        all_websockets = set()
        for connections in self.active_connections.values():
            all_websockets.update(connections)
        
        disconnected = set()
        for connection in all_websockets:
            try:
                await connection.send_json(message)
            except Exception as e:
                disconnected.add(connection)
        
        for conn in disconnected:
            self.disconnect(conn)
            
    def get_stats(self) -> dict:
        """Get connection statistics"""
        return {
            "total_users": len(self.active_connections),
            "total_connections": sum(len(conns) for conns in self.active_connections.values()),
            "operator_connections": len(self.operator_connections),
            "station_subscriptions": len(self.station_subscribers)
        }


# Global connection manager
manager = ConnectionManager()


# ==================== Notification Builder ====================

class NotificationBuilder:
    """Helper class to build notification messages"""
    
    @staticmethod
    def session_started(session_id: str, station_name: str, connector_type: str) -> dict:
        return {
            "type": NotificationType.SESSION_STARTED.value,
            "priority": NotificationPriority.HIGH.value,
            "title": "Charging Started",
            "message": f"Your charging session has started at {station_name}",
            "data": {
                "session_id": session_id,
                "station_name": station_name,
                "connector_type": connector_type
            },
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    @staticmethod
    def session_progress(session_id: str, energy_kwh: float, duration_minutes: int, cost: float) -> dict:
        return {
            "type": NotificationType.SESSION_CHARGING.value,
            "priority": NotificationPriority.NORMAL.value,
            "title": "Charging Progress",
            "message": f"Delivered {energy_kwh:.2f} kWh in {duration_minutes} minutes",
            "data": {
                "session_id": session_id,
                "energy_kwh": energy_kwh,
                "duration_minutes": duration_minutes,
                "current_cost": cost
            },
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    @staticmethod
    def session_completed(session_id: str, energy_kwh: float, total_cost: float, duration_minutes: int) -> dict:
        return {
            "type": NotificationType.SESSION_COMPLETED.value,
            "priority": NotificationPriority.HIGH.value,
            "title": "Charging Complete",
            "message": f"Session complete! {energy_kwh:.2f} kWh delivered. Total: {total_cost:.2f} MAD",
            "data": {
                "session_id": session_id,
                "energy_kwh": energy_kwh,
                "total_cost": total_cost,
                "duration_minutes": duration_minutes
            },
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    @staticmethod
    def charger_available(station_id: str, station_name: str, connector_type: str) -> dict:
        return {
            "type": NotificationType.CHARGER_AVAILABLE.value,
            "priority": NotificationPriority.NORMAL.value,
            "title": "Charger Available",
            "message": f"A {connector_type} charger is now available at {station_name}",
            "data": {
                "station_id": station_id,
                "station_name": station_name,
                "connector_type": connector_type
            },
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    @staticmethod
    def payment_success(payment_id: str, amount: float, currency: str = "MAD") -> dict:
        return {
            "type": NotificationType.PAYMENT_SUCCESS.value,
            "priority": NotificationPriority.HIGH.value,
            "title": "Payment Successful",
            "message": f"Payment of {amount:.2f} {currency} has been processed",
            "data": {
                "payment_id": payment_id,
                "amount": amount,
                "currency": currency
            },
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    @staticmethod
    def reservation_reminder(reservation_id: str, station_name: str, start_time: str, minutes_until: int) -> dict:
        return {
            "type": NotificationType.RESERVATION_REMINDER.value,
            "priority": NotificationPriority.HIGH.value,
            "title": "Reservation Reminder",
            "message": f"Your reservation at {station_name} starts in {minutes_until} minutes",
            "data": {
                "reservation_id": reservation_id,
                "station_name": station_name,
                "start_time": start_time,
                "minutes_until": minutes_until
            },
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    @staticmethod
    def price_change(station_id: str, station_name: str, old_price: float, new_price: float, tier: str) -> dict:
        direction = "decreased" if new_price < old_price else "increased"
        return {
            "type": NotificationType.PRICE_CHANGE.value,
            "priority": NotificationPriority.LOW.value,
            "title": f"Price {direction.capitalize()}",
            "message": f"Price at {station_name} has {direction} to {new_price:.2f} MAD/kWh ({tier})",
            "data": {
                "station_id": station_id,
                "station_name": station_name,
                "old_price": old_price,
                "new_price": new_price,
                "tier": tier
            },
            "timestamp": datetime.now(timezone.utc).isoformat()
        }


# ==================== WebSocket Endpoints ====================

@notifications_router.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str, role: str = "driver"):
    """
    WebSocket endpoint for real-time notifications
    
    Connect: ws://server/api/notifications/ws/{user_id}?role=driver
    """
    await manager.connect(websocket, user_id, role)
    
    try:
        while True:
            # Receive messages from client
            data = await websocket.receive_json()
            
            # Handle different message types
            if data.get("action") == "subscribe_station":
                station_id = data.get("station_id")
                if station_id:
                    await manager.subscribe_to_station(websocket, station_id)
                    await websocket.send_json({
                        "type": "subscription_confirmed",
                        "station_id": station_id
                    })
                    
            elif data.get("action") == "ping":
                await websocket.send_json({
                    "type": "pong",
                    "timestamp": datetime.now(timezone.utc).isoformat()
                })
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)


# ==================== REST Endpoints for Sending Notifications ====================

@notifications_router.get("/stats")
async def get_notification_stats():
    """Get notification system statistics"""
    return {
        "status": "active",
        **manager.get_stats(),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@notifications_router.post("/send/{user_id}")
async def send_notification(
    user_id: str,
    notification_type: NotificationType,
    title: str,
    message: str,
    data: Optional[dict] = None,
    priority: NotificationPriority = NotificationPriority.NORMAL
):
    """Send a notification to a specific user"""
    notification = {
        "type": notification_type.value,
        "priority": priority.value,
        "title": title,
        "message": message,
        "data": data or {},
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    
    await manager.send_personal(user_id, notification)
    
    return {"status": "sent", "user_id": user_id, "notification": notification}

@notifications_router.post("/broadcast/operators")
async def broadcast_to_operators(
    title: str,
    message: str,
    notification_type: NotificationType = NotificationType.SYSTEM_ALERT,
    data: Optional[dict] = None
):
    """Broadcast notification to all operators"""
    notification = {
        "type": notification_type.value,
        "priority": NotificationPriority.HIGH.value,
        "title": title,
        "message": message,
        "data": data or {},
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    
    await manager.broadcast_to_operators(notification)
    
    return {"status": "broadcast", "recipients": len(manager.operator_connections)}

@notifications_router.post("/broadcast/all")
async def broadcast_to_all(
    title: str,
    message: str,
    notification_type: NotificationType = NotificationType.SYSTEM_ALERT
):
    """Broadcast notification to all connected users"""
    notification = {
        "type": notification_type.value,
        "priority": NotificationPriority.NORMAL.value,
        "title": title,
        "message": message,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    
    await manager.broadcast_all(notification)
    
    return {"status": "broadcast", "recipients": manager.get_stats()["total_connections"]}


# ==================== Notification Triggers (for internal use) ====================

async def notify_session_started(user_id: str, session_id: str, station_name: str, connector_type: str):
    """Trigger session started notification"""
    notification = NotificationBuilder.session_started(session_id, station_name, connector_type)
    await manager.send_personal(user_id, notification)

async def notify_session_progress(user_id: str, session_id: str, energy_kwh: float, duration_minutes: int, cost: float):
    """Trigger session progress update"""
    notification = NotificationBuilder.session_progress(session_id, energy_kwh, duration_minutes, cost)
    await manager.send_personal(user_id, notification)

async def notify_session_completed(user_id: str, session_id: str, energy_kwh: float, total_cost: float, duration_minutes: int):
    """Trigger session completed notification"""
    notification = NotificationBuilder.session_completed(session_id, energy_kwh, total_cost, duration_minutes)
    await manager.send_personal(user_id, notification)

async def notify_charger_available(station_id: str, station_name: str, connector_type: str):
    """Trigger charger available notification to station subscribers"""
    notification = NotificationBuilder.charger_available(station_id, station_name, connector_type)
    await manager.send_to_station_subscribers(station_id, notification)

async def notify_payment_success(user_id: str, payment_id: str, amount: float):
    """Trigger payment success notification"""
    notification = NotificationBuilder.payment_success(payment_id, amount)
    await manager.send_personal(user_id, notification)

async def notify_reservation_reminder(user_id: str, reservation_id: str, station_name: str, start_time: str, minutes_until: int):
    """Trigger reservation reminder"""
    notification = NotificationBuilder.reservation_reminder(reservation_id, station_name, start_time, minutes_until)
    await manager.send_personal(user_id, notification)
