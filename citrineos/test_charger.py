"""
OCPP 2.0.1 Charger Simulator for Testing
=========================================
This script simulates an OCPP 2.0.1 charging station connecting to the CitrineOS server.
"""

import asyncio
import json
import uuid
from datetime import datetime, timezone
from websockets.asyncio.client import connect

OCPP_SERVER = "ws://localhost:9000/ocpp"
CHARGER_ID = "WATTSC-TEST-001"

async def send_message(ws, action, payload):
    """Send OCPP CALL message and wait for response"""
    message_id = str(uuid.uuid4())
    message = [2, message_id, action, payload]
    
    print(f">>> Sending {action}: {json.dumps(payload)[:100]}")
    await ws.send(json.dumps(message))
    
    response = await ws.recv()
    response_data = json.loads(response)
    print(f"<<< Response: {json.dumps(response_data)[:100]}")
    
    return response_data

async def simulate_charger():
    """Simulate a complete charging station workflow"""
    uri = f"{OCPP_SERVER}/{CHARGER_ID}"
    print(f"Connecting to {uri}...")
    
    try:
        async with connect(uri, subprotocols=["ocpp2.0.1"]) as ws:
            print(f"Connected! Protocol: {ws.subprotocol}")
            
            # 1. Boot Notification
            boot_response = await send_message(ws, "BootNotification", {
                "chargingStation": {
                    "vendorName": "WATTSC",
                    "model": "WS-DC-150",
                    "serialNumber": "WS001234",
                    "firmwareVersion": "1.0.0"
                },
                "reason": "PowerUp"
            })
            print(f"Boot Status: {boot_response[2].get('status')}")
            
            # 2. Status Notification
            await send_message(ws, "StatusNotification", {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "connectorStatus": "Available",
                "evseId": 1,
                "connectorId": 1
            })
            
            # 3. Heartbeat
            heartbeat_response = await send_message(ws, "Heartbeat", {})
            print(f"Server Time: {heartbeat_response[2].get('currentTime')}")
            
            # 4. Simulate waiting for commands
            print("\nCharger is now online. Listening for commands...")
            print("Press Ctrl+C to disconnect\n")
            
            # Keep connection alive with periodic heartbeats
            while True:
                await asyncio.sleep(30)  # Heartbeat every 30 seconds
                await send_message(ws, "Heartbeat", {})
                
    except KeyboardInterrupt:
        print("\nDisconnecting...")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(simulate_charger())
