# WATTSC EV CPMS - Product Requirements Document

## Original Problem Statement
Build an industrial-grade EV Charging Point Operator Management System (CPMS) for WATTSC Morocco, inspired by EVESTO, WEVO, and AMPECO platforms.

## Architecture

### Backend Stack
- **Framework**: FastAPI (Python)
- **Database**: MongoDB with Motor async driver
- **Authentication**: JWT with role-based access
- **OCPP**: CitrineOS-compatible WebSocket server (port 9000)

### Frontend Stack
- **Framework**: React with React Router
- **Styling**: TailwindCSS + shadcn/ui
- **Maps**: OpenStreetMap with Leaflet.js

### Key Modules
```
/app/citrineos/
├── __init__.py           # Package initialization
├── ocpp_server.py        # OCPP 2.0.1 WebSocket server
├── api.py                # CitrineOS REST API
├── ocpi.py               # OCPI 2.2.1 roaming protocol
├── plug_and_charge.py    # ISO 15118 Plug & Charge
├── dynamic_pricing.py    # Time-of-day pricing engine
└── test_charger.py       # OCPP charger simulator
```

## What's Been Implemented (February 2026)

### ✅ Phase 1 - Core Platform
- [x] JWT Authentication with role-based access (Driver, CPO, Admin, Operator)
- [x] MongoDB models for Users, Stations, Connectors, Sessions, Payments
- [x] Station CRUD with GeoJSON locations, connectors, amenities
- [x] Charging session start/stop flow
- [x] Demo data seeding (8 stations across Morocco)

### ✅ Phase 2 - Payment Integration
- [x] Stripe checkout integration (via emergentintegrations)
- [x] CMI Morocco payment gateway (demo mode - ready for production with credentials)
- [x] Pre-authorization flow
- [x] Subscription plans (Free, Basic, Premium, Enterprise)

### ✅ Phase 3 - Driver Experience
- [x] Station search with filters (connector type, power, price, amenities)
- [x] OpenStreetMap/Leaflet integration
- [x] Real-time connector status display
- [x] QR code generation for guest charging

### ✅ Phase 4 - Backoffice Dashboard
- [x] KPI cards (stations, sessions, revenue, energy)
- [x] Morocco network map with station markers
- [x] Station management CRUD
- [x] Sessions tracking table

### ✅ Phase 5 - CitrineOS OCPP Integration (Feb 25, 2026)
- [x] OCPP 2.0.1 WebSocket server on port 9000
- [x] BootNotification, Heartbeat, StatusNotification
- [x] TransactionEvent (Start/Stop/Update)
- [x] MeterValues handling
- [x] Remote Start/Stop Transaction commands
- [x] Reset, ChangeAvailability, UnlockConnector
- [x] OCPP Dashboard in backoffice

### ✅ Phase 6 - Reservation System (Feb 25, 2026)
- [x] Create/cancel reservations
- [x] Available time slots API
- [x] Station reservations management
- [x] Reservations page in backoffice

### ✅ Phase 7 - CMI Payment (Demo Mode) (Feb 25, 2026)
- [x] CMI payment initiation with hash generation
- [x] CMI callback handling
- [x] Demo checkout page for testing
- [x] Payment status tracking

### ✅ Phase 8 - OCPI 2.2.1 Roaming (Feb 25, 2026)
- [x] Versions endpoint
- [x] Credentials exchange
- [x] Locations (CPO module)
- [x] Sessions tracking
- [x] Tariffs information
- [x] Tokens authorization
- [x] CDRs (Charge Detail Records)
- [x] Remote start/stop commands

### ✅ Phase 9 - Plug & Charge (Feb 25, 2026)
- [x] ISO 15118 certificate management
- [x] EMAID generation
- [x] EV authorization flow
- [x] Certificate registration/revocation
- [x] PnC status dashboard

### ✅ Phase 10 - Dynamic Pricing (Feb 25, 2026)
- [x] Time-of-day pricing (economy, standard, peak, premium)
- [x] Utilization-based adjustments
- [x] Subscription tier discounts
- [x] Price calculation API
- [x] 24-hour pricing schedule
- [x] Current pricing tier endpoint

## API Endpoints Summary

### Core APIs
- `POST /api/auth/login` - User authentication
- `GET /api/stations` - List all stations
- `GET /api/sessions` - List charging sessions
- `GET /api/reservations` - List reservations
- `GET /api/reservations/available-slots/{station_id}/{connector_id}` - Get available time slots

### Payment APIs
- `POST /api/payments/stripe/create-session` - Create Stripe checkout
- `POST /api/payments/cmi/initiate` - Initiate CMI payment (DEMO MODE)
- `POST /api/payments/cmi/callback` - CMI webhook callback

### CitrineOS APIs
- `GET /api/citrineos/status` - OCPP server status
- `GET /api/citrineos/stations` - Connected chargers
- `POST /api/citrineos/stations/{id}/start` - Remote start

### OCPI 2.2.1 APIs
- `GET /api/ocpi/versions` - Supported versions
- `GET /api/ocpi/2.2.1` - Endpoint details
- `GET /api/ocpi/2.2.1/locations` - Locations data
- `GET /api/ocpi/2.2.1/sessions` - Sessions data
- `GET /api/ocpi/2.2.1/tariffs` - Tariff information

### Plug & Charge APIs
- `GET /api/pnc/status` - PnC service status
- `POST /api/pnc/authorize` - Authorize EV
- `POST /api/pnc/register` - Register certificate

### Dynamic Pricing APIs
- `GET /api/pricing/current` - Current pricing tier
- `GET /api/pricing/tiers` - All pricing tiers
- `GET /api/pricing/calculate/{station_id}` - Calculate dynamic price
- `GET /api/pricing/schedule/{station_id}` - 24-hour schedule

## Demo Credentials
- **Admin**: admin@wattsc.ma / admin123

## OCPP WebSocket Endpoint
- `ws://server:9000/ocpp/YOUR_CHARGER_ID`
- Protocol: OCPP 2.0.1

## Future Backlog

### P2 - Medium Priority
- [ ] Email notifications (registration, session completion)
- [ ] Mobile-responsive optimizations
- [ ] Advanced analytics dashboard

### P3 - Low Priority
- [ ] Mobile Apps (iOS/Android)
- [ ] Multi-tenant support
- [ ] Vehicle-to-Grid (V2G) support

### Refactoring
- [ ] Split monolithic server.py into modular files
- [ ] Add comprehensive test coverage
- [ ] Documentation improvements

## Technology Stack Summary
| Component | Technology |
|-----------|------------|
| Backend | FastAPI, Python 3.11 |
| Database | MongoDB |
| Frontend | React, TailwindCSS |
| OCPP | WebSockets, OCPP 2.0.1 |
| OCPI | REST API, OCPI 2.2.1 |
| Maps | OpenStreetMap, Leaflet.js |
| Payments | Stripe (live), CMI (demo) |
| Auth | JWT |
