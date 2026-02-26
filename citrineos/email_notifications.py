"""
Email Notifications Module
==========================
This module handles all email notifications for the WATTSC platform.

Email Types:
- Registration confirmation
- Session started/completed
- Payment receipts
- Reservation confirmations
- Password reset
- System alerts
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime, timezone
import asyncio
import logging
import os
import resend
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("EmailNotifications")

# Configuration
RESEND_API_KEY = os.environ.get("RESEND_API_KEY", "")
SENDER_EMAIL = os.environ.get("SENDER_EMAIL", "noreply@wattsc.ma")
COMPANY_NAME = "WATTSC Morocco"
SUPPORT_EMAIL = "support@wattsc.ma"

# Initialize Resend
if RESEND_API_KEY:
    resend.api_key = RESEND_API_KEY
    EMAIL_ENABLED = True
    logger.info("Email service initialized with Resend")
else:
    EMAIL_ENABLED = False
    logger.warning("Email service disabled - RESEND_API_KEY not configured")

# Create router
email_router = APIRouter(prefix="/email", tags=["Email Notifications"])


# ==================== Models ====================

class EmailRequest(BaseModel):
    recipient_email: EmailStr
    subject: str
    html_content: str

class WelcomeEmailRequest(BaseModel):
    recipient_email: EmailStr
    user_name: str

class SessionCompleteEmailRequest(BaseModel):
    recipient_email: EmailStr
    user_name: str
    station_name: str
    energy_kwh: float
    duration_minutes: int
    total_cost: float
    session_id: str

class PaymentReceiptRequest(BaseModel):
    recipient_email: EmailStr
    user_name: str
    amount: float
    payment_method: str
    payment_id: str
    description: str

class ReservationEmailRequest(BaseModel):
    recipient_email: EmailStr
    user_name: str
    station_name: str
    station_address: str
    start_time: str
    duration_minutes: int
    reservation_id: str


# ==================== Email Templates ====================

def get_base_template(content: str, title: str = "WATTSC Notification") -> str:
    """Base HTML email template with styling"""
    return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
</head>
<body style="margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #1e293b;">
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color: #1e293b; padding: 40px 20px;">
        <tr>
            <td align="center">
                <table role="presentation" width="600" cellspacing="0" cellpadding="0" style="background-color: #334155; border-radius: 16px; overflow: hidden;">
                    <!-- Header -->
                    <tr>
                        <td style="background: linear-gradient(135deg, #7c3aed 0%, #4f46e5 100%); padding: 30px; text-align: center;">
                            <h1 style="color: white; margin: 0; font-size: 28px; font-weight: bold;">⚡ WATTSC</h1>
                            <p style="color: rgba(255,255,255,0.8); margin: 8px 0 0 0; font-size: 14px;">Morocco's EV Charging Network</p>
                        </td>
                    </tr>
                    
                    <!-- Content -->
                    <tr>
                        <td style="padding: 40px 30px;">
                            {content}
                        </td>
                    </tr>
                    
                    <!-- Footer -->
                    <tr>
                        <td style="background-color: #1e293b; padding: 25px 30px; text-align: center;">
                            <p style="color: #94a3b8; margin: 0 0 10px 0; font-size: 12px;">
                                © 2026 {COMPANY_NAME}. All rights reserved.
                            </p>
                            <p style="color: #64748b; margin: 0; font-size: 11px;">
                                Questions? Contact us at <a href="mailto:{SUPPORT_EMAIL}" style="color: #818cf8;">{SUPPORT_EMAIL}</a>
                            </p>
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
"""

def welcome_email_template(user_name: str) -> str:
    """Welcome email for new registrations"""
    content = f"""
        <h2 style="color: white; margin: 0 0 20px 0; font-size: 24px;">Welcome to WATTSC! 🎉</h2>
        <p style="color: #cbd5e1; margin: 0 0 25px 0; font-size: 16px; line-height: 1.6;">
            Hi {user_name},
        </p>
        <p style="color: #cbd5e1; margin: 0 0 25px 0; font-size: 16px; line-height: 1.6;">
            Thank you for joining Morocco's leading EV charging network! Your account has been successfully created.
        </p>
        
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color: #1e293b; border-radius: 12px; margin: 25px 0;">
            <tr>
                <td style="padding: 20px;">
                    <h3 style="color: #818cf8; margin: 0 0 15px 0; font-size: 16px;">What you can do now:</h3>
                    <ul style="color: #94a3b8; margin: 0; padding-left: 20px; line-height: 2;">
                        <li>Find charging stations near you</li>
                        <li>Start charging sessions with just a tap</li>
                        <li>Reserve chargers in advance</li>
                        <li>Track your charging history</li>
                        <li>Subscribe for exclusive discounts</li>
                    </ul>
                </td>
            </tr>
        </table>
        
        <p style="color: #cbd5e1; margin: 25px 0 0 0; font-size: 16px; line-height: 1.6;">
            Drive electric, drive smart! ⚡
        </p>
    """
    return get_base_template(content, "Welcome to WATTSC")

def session_complete_template(user_name: str, station_name: str, energy_kwh: float, 
                              duration_minutes: int, total_cost: float, session_id: str) -> str:
    """Charging session completion email"""
    hours = duration_minutes // 60
    minutes = duration_minutes % 60
    duration_str = f"{hours}h {minutes}m" if hours > 0 else f"{minutes} minutes"
    
    content = f"""
        <h2 style="color: white; margin: 0 0 20px 0; font-size: 24px;">Charging Complete! ✅</h2>
        <p style="color: #cbd5e1; margin: 0 0 25px 0; font-size: 16px; line-height: 1.6;">
            Hi {user_name}, your charging session has been completed successfully.
        </p>
        
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color: #1e293b; border-radius: 12px; margin: 25px 0;">
            <tr>
                <td style="padding: 25px;">
                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
                        <tr>
                            <td style="padding: 10px 0; border-bottom: 1px solid #334155;">
                                <span style="color: #94a3b8; font-size: 14px;">Station</span><br>
                                <span style="color: white; font-size: 16px; font-weight: 500;">{station_name}</span>
                            </td>
                        </tr>
                        <tr>
                            <td style="padding: 10px 0; border-bottom: 1px solid #334155;">
                                <span style="color: #94a3b8; font-size: 14px;">Energy Delivered</span><br>
                                <span style="color: #10b981; font-size: 20px; font-weight: bold;">{energy_kwh:.2f} kWh</span>
                            </td>
                        </tr>
                        <tr>
                            <td style="padding: 10px 0; border-bottom: 1px solid #334155;">
                                <span style="color: #94a3b8; font-size: 14px;">Duration</span><br>
                                <span style="color: white; font-size: 16px;">{duration_str}</span>
                            </td>
                        </tr>
                        <tr>
                            <td style="padding: 10px 0;">
                                <span style="color: #94a3b8; font-size: 14px;">Total Cost</span><br>
                                <span style="color: #818cf8; font-size: 24px; font-weight: bold;">{total_cost:.2f} MAD</span>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
        
        <p style="color: #64748b; margin: 20px 0 0 0; font-size: 12px;">
            Session ID: {session_id}
        </p>
    """
    return get_base_template(content, "Charging Session Complete")

def payment_receipt_template(user_name: str, amount: float, payment_method: str, 
                             payment_id: str, description: str) -> str:
    """Payment receipt email"""
    content = f"""
        <h2 style="color: white; margin: 0 0 20px 0; font-size: 24px;">Payment Receipt 💳</h2>
        <p style="color: #cbd5e1; margin: 0 0 25px 0; font-size: 16px; line-height: 1.6;">
            Hi {user_name}, thank you for your payment.
        </p>
        
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color: #1e293b; border-radius: 12px; margin: 25px 0;">
            <tr>
                <td style="padding: 25px; text-align: center;">
                    <span style="color: #94a3b8; font-size: 14px;">Amount Paid</span><br>
                    <span style="color: #10b981; font-size: 36px; font-weight: bold;">{amount:.2f} MAD</span>
                </td>
            </tr>
        </table>
        
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin: 25px 0;">
            <tr>
                <td style="padding: 10px 0; border-bottom: 1px solid #334155;">
                    <span style="color: #94a3b8; font-size: 14px;">Description</span><br>
                    <span style="color: white; font-size: 16px;">{description}</span>
                </td>
            </tr>
            <tr>
                <td style="padding: 10px 0; border-bottom: 1px solid #334155;">
                    <span style="color: #94a3b8; font-size: 14px;">Payment Method</span><br>
                    <span style="color: white; font-size: 16px;">{payment_method.upper()}</span>
                </td>
            </tr>
            <tr>
                <td style="padding: 10px 0;">
                    <span style="color: #94a3b8; font-size: 14px;">Transaction ID</span><br>
                    <span style="color: #64748b; font-size: 14px; font-family: monospace;">{payment_id}</span>
                </td>
            </tr>
        </table>
        
        <p style="color: #94a3b8; margin: 25px 0 0 0; font-size: 14px; text-align: center;">
            This receipt has been sent to your email for your records.
        </p>
    """
    return get_base_template(content, "Payment Receipt - WATTSC")

def reservation_confirmation_template(user_name: str, station_name: str, station_address: str,
                                     start_time: str, duration_minutes: int, reservation_id: str) -> str:
    """Reservation confirmation email"""
    content = f"""
        <h2 style="color: white; margin: 0 0 20px 0; font-size: 24px;">Reservation Confirmed! 📅</h2>
        <p style="color: #cbd5e1; margin: 0 0 25px 0; font-size: 16px; line-height: 1.6;">
            Hi {user_name}, your charging reservation has been confirmed.
        </p>
        
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color: #1e293b; border-radius: 12px; margin: 25px 0;">
            <tr>
                <td style="padding: 25px;">
                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
                        <tr>
                            <td style="padding: 10px 0; border-bottom: 1px solid #334155;">
                                <span style="color: #94a3b8; font-size: 14px;">📍 Station</span><br>
                                <span style="color: white; font-size: 16px; font-weight: 500;">{station_name}</span><br>
                                <span style="color: #64748b; font-size: 14px;">{station_address}</span>
                            </td>
                        </tr>
                        <tr>
                            <td style="padding: 10px 0; border-bottom: 1px solid #334155;">
                                <span style="color: #94a3b8; font-size: 14px;">🕐 Start Time</span><br>
                                <span style="color: #818cf8; font-size: 18px; font-weight: bold;">{start_time}</span>
                            </td>
                        </tr>
                        <tr>
                            <td style="padding: 10px 0;">
                                <span style="color: #94a3b8; font-size: 14px;">⏱️ Duration</span><br>
                                <span style="color: white; font-size: 16px;">{duration_minutes} minutes</span>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
        
        <p style="color: #f59e0b; margin: 0 0 15px 0; font-size: 14px;">
            ⚠️ Please arrive on time. Your reservation will be held for 15 minutes.
        </p>
        
        <p style="color: #64748b; margin: 20px 0 0 0; font-size: 12px;">
            Reservation ID: {reservation_id}
        </p>
    """
    return get_base_template(content, "Reservation Confirmed - WATTSC")


# ==================== Email Sending Functions ====================

async def send_email_async(to: str, subject: str, html: str) -> dict:
    """Send email asynchronously using Resend"""
    if not EMAIL_ENABLED:
        logger.warning(f"Email not sent (disabled): {subject} to {to}")
        return {"status": "disabled", "message": "Email service not configured"}
    
    params = {
        "from": SENDER_EMAIL,
        "to": [to],
        "subject": subject,
        "html": html
    }
    
    try:
        email = await asyncio.to_thread(resend.Emails.send, params)
        logger.info(f"Email sent: {subject} to {to}")
        return {"status": "success", "email_id": email.get("id")}
    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return {"status": "error", "message": str(e)}


# ==================== API Endpoints ====================

@email_router.get("/status")
async def get_email_status():
    """Get email service status"""
    return {
        "enabled": EMAIL_ENABLED,
        "sender": SENDER_EMAIL if EMAIL_ENABLED else None,
        "provider": "Resend" if EMAIL_ENABLED else None
    }

@email_router.post("/send")
async def send_custom_email(request: EmailRequest):
    """Send a custom email"""
    result = await send_email_async(
        to=request.recipient_email,
        subject=request.subject,
        html=get_base_template(f"<p style='color: #cbd5e1;'>{request.html_content}</p>")
    )
    
    if result["status"] == "error":
        raise HTTPException(status_code=500, detail=result["message"])
    
    return result

@email_router.post("/welcome")
async def send_welcome_email(request: WelcomeEmailRequest, background_tasks: BackgroundTasks):
    """Send welcome email to new user"""
    html = welcome_email_template(request.user_name)
    
    background_tasks.add_task(
        send_email_async,
        to=request.recipient_email,
        subject=f"Welcome to WATTSC, {request.user_name}! ⚡",
        html=html
    )
    
    return {"status": "queued", "message": "Welcome email queued for delivery"}

@email_router.post("/session-complete")
async def send_session_complete_email(request: SessionCompleteEmailRequest, background_tasks: BackgroundTasks):
    """Send session completion email"""
    html = session_complete_template(
        user_name=request.user_name,
        station_name=request.station_name,
        energy_kwh=request.energy_kwh,
        duration_minutes=request.duration_minutes,
        total_cost=request.total_cost,
        session_id=request.session_id
    )
    
    background_tasks.add_task(
        send_email_async,
        to=request.recipient_email,
        subject=f"Charging Complete - {request.energy_kwh:.2f} kWh ⚡",
        html=html
    )
    
    return {"status": "queued", "message": "Session completion email queued"}

@email_router.post("/payment-receipt")
async def send_payment_receipt(request: PaymentReceiptRequest, background_tasks: BackgroundTasks):
    """Send payment receipt email"""
    html = payment_receipt_template(
        user_name=request.user_name,
        amount=request.amount,
        payment_method=request.payment_method,
        payment_id=request.payment_id,
        description=request.description
    )
    
    background_tasks.add_task(
        send_email_async,
        to=request.recipient_email,
        subject=f"Payment Receipt - {request.amount:.2f} MAD",
        html=html
    )
    
    return {"status": "queued", "message": "Payment receipt email queued"}

@email_router.post("/reservation-confirmed")
async def send_reservation_email(request: ReservationEmailRequest, background_tasks: BackgroundTasks):
    """Send reservation confirmation email"""
    html = reservation_confirmation_template(
        user_name=request.user_name,
        station_name=request.station_name,
        station_address=request.station_address,
        start_time=request.start_time,
        duration_minutes=request.duration_minutes,
        reservation_id=request.reservation_id
    )
    
    background_tasks.add_task(
        send_email_async,
        to=request.recipient_email,
        subject=f"Reservation Confirmed at {request.station_name} 📅",
        html=html
    )
    
    return {"status": "queued", "message": "Reservation confirmation email queued"}


# ==================== Helper Functions for Internal Use ====================

async def send_welcome_notification(email: str, name: str):
    """Helper to send welcome email from other modules"""
    html = welcome_email_template(name)
    return await send_email_async(email, f"Welcome to WATTSC, {name}! ⚡", html)

async def send_session_complete_notification(email: str, name: str, station: str, 
                                             energy: float, duration: int, cost: float, session_id: str):
    """Helper to send session complete email from other modules"""
    html = session_complete_template(name, station, energy, duration, cost, session_id)
    return await send_email_async(email, f"Charging Complete - {energy:.2f} kWh ⚡", html)

async def send_payment_notification(email: str, name: str, amount: float, 
                                    method: str, payment_id: str, description: str):
    """Helper to send payment receipt from other modules"""
    html = payment_receipt_template(name, amount, method, payment_id, description)
    return await send_email_async(email, f"Payment Receipt - {amount:.2f} MAD", html)
