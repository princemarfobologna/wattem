"""
CitrineOS Integration Package
=============================
This package provides OCPP 2.0.1 integration for the WATTSC EV CPMS platform.

Modules:
- ocpp_server: WebSocket server for OCPP 2.0.1 charging station connections
- api: FastAPI router for REST API access to OCPP functionality

Usage:
    from citrineos import citrineos_router, start_ocpp_server

    # Add router to FastAPI app
    app.include_router(citrineos_router)

    # Start OCPP server in background
    asyncio.create_task(start_ocpp_server())
"""

from .ocpp_server import OCPPServer, get_ocpp_server
from .api import citrineos_router

__all__ = [
    "OCPPServer",
    "get_ocpp_server", 
    "citrineos_router"
]


async def start_ocpp_server():
    """Start the OCPP WebSocket server"""
    server = get_ocpp_server()
    await server.start()
