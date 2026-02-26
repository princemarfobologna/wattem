"""
Test suite for P1 & P2 Features:
- Reservations System
- CMI Payment (Demo Mode)
- OCPI 2.2.1 Roaming
- Plug & Charge
- Dynamic Pricing
"""

import pytest
import requests
import os
from datetime import datetime, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://ocpp-station-hub.preview.emergentagent.com')

# Test credentials
ADMIN_EMAIL = "admin@wattsc.ma"
ADMIN_PASSWORD = "admin123"
TEST_USER_ID = "7fbc097e-6770-42cf-b760-d14ae7b73db2"

@pytest.fixture(scope="module")
def api_client():
    """Shared requests session"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session

@pytest.fixture(scope="module")
def auth_token(api_client):
    """Get authentication token"""
    response = api_client.post(f"{BASE_URL}/api/auth/login", json={
        "email": ADMIN_EMAIL,
        "password": ADMIN_PASSWORD
    })
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip(f"Authentication failed - {response.status_code}: {response.text}")

@pytest.fixture(scope="module")
def authenticated_client(api_client, auth_token):
    """Session with auth header"""
    api_client.headers.update({"Authorization": f"Bearer {auth_token}"})
    return api_client

@pytest.fixture(scope="module")
def ocpi_token():
    """OCPI authorization token - 32+ char token"""
    return "wattsc-ocpi-test-token-abcdef1234567890"


# ============== RESERVATIONS TESTS ==============

class TestReservations:
    """Reservation system endpoint tests"""
    
    def test_get_reservations(self, authenticated_client):
        """GET /api/reservations - Get user's reservations"""
        response = authenticated_client.get(f"{BASE_URL}/api/reservations")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"Found {len(data)} reservations")
    
    def test_get_available_slots_requires_date(self, api_client):
        """GET /api/reservations/available-slots/{station_id}/{connector_id} - requires date param"""
        # First get a station with connectors
        stations_response = api_client.get(f"{BASE_URL}/api/stations")
        assert stations_response.status_code == 200
        stations = stations_response.json()
        
        if len(stations) == 0:
            pytest.skip("No stations available")
        
        station = stations[0]
        station_id = station["id"]
        connector_id = station["connectors"][0]["id"] if station.get("connectors") else None
        
        if not connector_id:
            pytest.skip("No connectors available")
        
        # Test without date - should fail with 422
        response = api_client.get(f"{BASE_URL}/api/reservations/available-slots/{station_id}/{connector_id}")
        assert response.status_code == 422
        print("Correctly requires date parameter")
    
    def test_get_available_slots_with_date(self, api_client):
        """GET /api/reservations/available-slots/{station_id}/{connector_id} - with date"""
        # Get a station
        stations_response = api_client.get(f"{BASE_URL}/api/stations")
        stations = stations_response.json()
        
        if len(stations) == 0:
            pytest.skip("No stations available")
        
        station = stations[0]
        station_id = station["id"]
        connector_id = station["connectors"][0]["id"] if station.get("connectors") else None
        
        if not connector_id:
            pytest.skip("No connectors available")
        
        # Test with date parameter
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        response = api_client.get(
            f"{BASE_URL}/api/reservations/available-slots/{station_id}/{connector_id}",
            params={"date": tomorrow}
        )
        assert response.status_code == 200
        data = response.json()
        assert "slots" in data
        assert "station_id" in data
        assert "connector_id" in data
        assert "date" in data
        print(f"Found {len(data['slots'])} available slots for {tomorrow}")


# ============== CMI PAYMENT TESTS ==============

class TestCMIPayment:
    """CMI Payment (Demo Mode) tests"""
    
    def test_cmi_initiate_demo_mode(self, authenticated_client):
        """POST /api/payments/cmi/initiate - Demo mode returns demo response"""
        payload = {
            "session_id": "test-session-123",
            "amount": 50.00,
            "email": "test@example.com",
            "customer_name": "Test Customer",
            "description": "EV Charging Test Payment"
        }
        response = authenticated_client.post(f"{BASE_URL}/api/payments/cmi/initiate", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        # In demo mode, should return demo_mode flag
        assert data.get("demo_mode") == True
        assert "cmi_reference" in data
        assert "payment_id" in data
        assert data.get("currency") == "MAD"
        print(f"CMI demo payment created: {data.get('cmi_reference')}")
        
        return data.get("cmi_reference")
    
    def test_cmi_demo_complete_success(self, api_client, authenticated_client):
        """POST /api/payments/cmi/demo-complete/{reference} - Simulate successful payment"""
        # First create a payment
        payload = {
            "session_id": "test-session-456",
            "amount": 25.00,
            "email": "test@example.com"
        }
        create_response = authenticated_client.post(f"{BASE_URL}/api/payments/cmi/initiate", json=payload)
        reference = create_response.json().get("cmi_reference")
        
        # Complete the demo payment
        response = api_client.post(f"{BASE_URL}/api/payments/cmi/demo-complete/{reference}?success=true")
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "completed"
        assert data.get("reference") == reference
        print(f"CMI demo payment completed successfully: {reference}")
    
    def test_cmi_demo_complete_failure(self, api_client, authenticated_client):
        """POST /api/payments/cmi/demo-complete/{reference} - Simulate failed payment"""
        # Create a payment
        payload = {
            "session_id": "test-session-789",
            "amount": 30.00,
            "email": "test@example.com"
        }
        create_response = authenticated_client.post(f"{BASE_URL}/api/payments/cmi/initiate", json=payload)
        reference = create_response.json().get("cmi_reference")
        
        # Fail the demo payment
        response = api_client.post(f"{BASE_URL}/api/payments/cmi/demo-complete/{reference}?success=false")
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "failed"
        print(f"CMI demo payment failed (as expected): {reference}")


# ============== OCPI 2.2.1 TESTS ==============

class TestOCPI:
    """OCPI 2.2.1 Roaming Protocol tests"""
    
    def test_ocpi_versions(self, api_client):
        """GET /api/ocpi/versions - Get supported OCPI versions"""
        response = api_client.get(f"{BASE_URL}/api/ocpi/versions")
        assert response.status_code == 200
        data = response.json()
        
        assert "data" in data
        assert "status_code" in data
        assert data.get("status_code") == 1000  # OCPI success code
        
        versions = data.get("data", [])
        assert len(versions) > 0
        assert any(v.get("version") == "2.2.1" for v in versions)
        print(f"OCPI versions available: {[v.get('version') for v in versions]}")
    
    def test_ocpi_version_details(self, api_client):
        """GET /api/ocpi/2.2.1 - Get OCPI 2.2.1 endpoint details"""
        response = api_client.get(f"{BASE_URL}/api/ocpi/2.2.1")
        assert response.status_code == 200
        data = response.json()
        
        assert data.get("status_code") == 1000
        version_data = data.get("data", {})
        assert version_data.get("version") == "2.2.1"
        assert "endpoints" in version_data
        
        endpoints = [e.get("identifier") for e in version_data.get("endpoints", [])]
        expected_endpoints = ["credentials", "locations", "sessions", "tariffs", "tokens", "cdrs"]
        for ep in expected_endpoints:
            assert ep in endpoints, f"Missing OCPI endpoint: {ep}"
        print(f"OCPI 2.2.1 endpoints: {endpoints}")
    
    def test_ocpi_locations_requires_auth(self, api_client):
        """GET /api/ocpi/2.2.1/locations - Requires OCPI authorization"""
        response = api_client.get(f"{BASE_URL}/api/ocpi/2.2.1/locations")
        assert response.status_code == 401
        print("OCPI locations correctly requires authorization")
    
    def test_ocpi_locations_with_auth(self, api_client, ocpi_token):
        """GET /api/ocpi/2.2.1/locations - With valid OCPI token"""
        headers = {"Authorization": f"Token {ocpi_token}"}
        response = api_client.get(f"{BASE_URL}/api/ocpi/2.2.1/locations", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        assert data.get("status_code") == 1000
        locations = data.get("data", [])
        assert isinstance(locations, list)
        print(f"OCPI returned {len(locations)} locations")
        
        if len(locations) > 0:
            loc = locations[0]
            assert "country_code" in loc
            assert "party_id" in loc
            assert "name" in loc
            assert "coordinates" in loc


# ============== PLUG & CHARGE TESTS ==============

class TestPlugAndCharge:
    """Plug & Charge (ISO 15118) tests"""
    
    def test_pnc_status(self, api_client):
        """GET /api/pnc/status - Get Plug & Charge service status"""
        response = api_client.get(f"{BASE_URL}/api/pnc/status")
        assert response.status_code == 200
        data = response.json()
        
        assert "enabled" in data
        assert "registered_vehicles" in data
        assert "active_certificates" in data
        assert "pending_requests" in data
        print(f"PnC Status - Enabled: {data.get('enabled')}, Active Certs: {data.get('active_certificates')}")
    
    def test_pnc_register(self, api_client):
        """POST /api/pnc/register - Register new PnC certificate"""
        params = {
            "user_id": TEST_USER_ID,
            "vehicle_vin": "WVW123456789TEST",
            "evcc_id": "EVCC-TEST-001"
        }
        response = api_client.post(f"{BASE_URL}/api/pnc/register", params=params)
        
        # Could be 200 or 404 (if user doesn't exist)
        assert response.status_code in [200, 404]
        
        if response.status_code == 200:
            data = response.json()
            assert "emaid" in data
            assert "valid_to" in data
            print(f"PnC certificate registered: {data.get('emaid')}")
        else:
            print("PnC register - user not found (expected if test user doesn't exist)")
    
    def test_pnc_certificates_for_user(self, api_client):
        """GET /api/pnc/certificates/{user_id} - Get user's PnC certificates"""
        response = api_client.get(f"{BASE_URL}/api/pnc/certificates/{TEST_USER_ID}")
        assert response.status_code == 200
        data = response.json()
        
        assert "user_id" in data
        assert "certificates" in data
        assert "total" in data
        print(f"User {TEST_USER_ID[:8]}... has {data.get('total')} PnC certificates")


# ============== DYNAMIC PRICING TESTS ==============

class TestDynamicPricing:
    """Dynamic Pricing Engine tests"""
    
    def test_pricing_current(self, api_client):
        """GET /api/pricing/current - Get current pricing tier"""
        response = api_client.get(f"{BASE_URL}/api/pricing/current")
        assert response.status_code == 200
        data = response.json()
        
        assert "current_tier" in data
        assert "current_multiplier" in data
        assert "base_price_per_kwh" in data
        assert "current_price_per_kwh" in data
        assert "currency" in data
        assert "next_tier_change" in data
        
        print(f"Current pricing: {data.get('current_tier')} tier, {data.get('current_price_per_kwh')} {data.get('currency')}/kWh")
    
    def test_pricing_tiers(self, api_client):
        """GET /api/pricing/tiers - Get all pricing tier information"""
        response = api_client.get(f"{BASE_URL}/api/pricing/tiers")
        assert response.status_code == 200
        data = response.json()
        
        assert "tiers" in data
        assert "subscription_discounts" in data
        assert "utilization_adjustments" in data
        
        tiers = data.get("tiers", [])
        assert len(tiers) >= 3  # economy, standard, peak at minimum
        
        tier_names = [t.get("tier") for t in tiers]
        assert "economy" in tier_names
        assert "standard" in tier_names
        assert "peak" in tier_names
        
        print(f"Pricing tiers: {tier_names}")
    
    def test_pricing_calculate_for_station(self, api_client):
        """GET /api/pricing/calculate/{station_id} - Calculate dynamic price"""
        # Get a station first
        stations_response = api_client.get(f"{BASE_URL}/api/stations")
        stations = stations_response.json()
        
        if len(stations) == 0:
            pytest.skip("No stations available")
        
        station_id = stations[0]["id"]
        
        response = api_client.get(f"{BASE_URL}/api/pricing/calculate/{station_id}")
        assert response.status_code == 200
        data = response.json()
        
        assert "station_id" in data
        assert "base_price" in data
        assert "final_price" in data
        assert "currency" in data
        assert "tier" in data
        assert "multipliers_applied" in data
        assert "breakdown" in data
        
        print(f"Calculated price for station: Base {data.get('base_price')} -> Final {data.get('final_price')} {data.get('currency')}")
        print(f"Multipliers: {data.get('multipliers_applied')}")


# ============== INTEGRATION TESTS ==============

class TestIntegration:
    """Cross-feature integration tests"""
    
    def test_admin_login_still_works(self, api_client):
        """POST /api/auth/login - Admin login functionality"""
        response = api_client.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        
        assert "access_token" in data
        assert "user" in data
        assert data["user"]["email"] == ADMIN_EMAIL
        print(f"Admin login successful: {data['user']['full_name']}")
    
    def test_dashboard_kpis_loading(self, authenticated_client):
        """GET /api/admin/dashboard - Dashboard KPIs endpoint"""
        response = authenticated_client.get(f"{BASE_URL}/api/admin/dashboard")
        assert response.status_code == 200
        data = response.json()
        
        expected_fields = ["total_stations", "total_connectors", "online_connectors", 
                          "active_sessions", "total_sessions", "total_revenue"]
        for field in expected_fields:
            assert field in data, f"Missing KPI field: {field}"
        
        print(f"Dashboard KPIs - Stations: {data.get('total_stations')}, Connectors: {data.get('total_connectors')}")
    
    def test_stations_list_endpoint(self, api_client):
        """GET /api/stations - Stations list"""
        response = api_client.get(f"{BASE_URL}/api/stations")
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        assert len(data) > 0
        
        station = data[0]
        assert "id" in station
        assert "name" in station
        assert "location" in station
        assert "connectors" in station
        print(f"Found {len(data)} stations")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
