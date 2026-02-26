"""
CitrineOS OCPP Integration Tests
Tests for CitrineOS status, stations, and dashboard endpoints
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@wattsc.ma"
ADMIN_PASSWORD = "admin123"

class TestCitrineOSStatus:
    """Tests for CitrineOS OCPP server status endpoint"""
    
    def test_citrineos_status_endpoint(self):
        """Test that /api/citrineos/status returns server status"""
        response = requests.get(f"{BASE_URL}/api/citrineos/status")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "status" in data, "Response should contain 'status' field"
        assert "connected_stations" in data, "Response should contain 'connected_stations' field"
        assert "total_stations" in data, "Response should contain 'total_stations' field"
        assert "ocpp_version" in data, "Response should contain 'ocpp_version' field"
        assert data["ocpp_version"] == "2.0.1", f"Expected OCPP version 2.0.1, got {data['ocpp_version']}"
        print(f"PASS: CitrineOS status endpoint - status: {data['status']}, connected_stations: {data['connected_stations']}")


class TestCitrineOSStations:
    """Tests for CitrineOS stations listing endpoint"""
    
    def test_citrineos_stations_list(self):
        """Test that /api/citrineos/stations returns list of stations"""
        response = requests.get(f"{BASE_URL}/api/citrineos/stations")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert isinstance(data, list), "Response should be a list"
        
        # If there are stations, validate their structure
        if len(data) > 0:
            station = data[0]
            assert "station_id" in station, "Station should have 'station_id'"
            assert "status" in station, "Station should have 'status'"
            assert "is_connected" in station, "Station should have 'is_connected'"
            assert "connectors" in station, "Station should have 'connectors'"
            print(f"PASS: CitrineOS stations list - {len(data)} station(s) found")
            print(f"  First station: {station['station_id']} - Status: {station['status']} - Connected: {station['is_connected']}")
        else:
            print("PASS: CitrineOS stations list - empty list (no stations connected)")


class TestCitrineOSDashboard:
    """Tests for CitrineOS dashboard statistics endpoint"""
    
    def test_citrineos_dashboard_stats(self):
        """Test that /api/citrineos/dashboard/stats returns dashboard statistics"""
        response = requests.get(f"{BASE_URL}/api/citrineos/dashboard/stats")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "total_stations" in data, "Response should contain 'total_stations'"
        assert "online_stations" in data, "Response should contain 'online_stations'"
        assert "offline_stations" in data, "Response should contain 'offline_stations'"
        assert "total_connectors" in data, "Response should contain 'total_connectors'"
        assert "connector_status" in data, "Response should contain 'connector_status'"
        assert "ocpp_version" in data, "Response should contain 'ocpp_version'"
        
        # Validate connector_status structure
        connector_status = data["connector_status"]
        expected_statuses = ["Available", "Occupied", "Reserved", "Unavailable", "Faulted"]
        for status in expected_statuses:
            assert status in connector_status, f"connector_status should contain '{status}'"
        
        print(f"PASS: CitrineOS dashboard stats - total: {data['total_stations']}, online: {data['online_stations']}, offline: {data['offline_stations']}")


class TestAuthenticationFlow:
    """Tests for authentication to access backoffice"""
    
    def test_login_admin_user(self):
        """Test admin login to access backoffice"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        assert response.status_code == 200, f"Admin login failed with status {response.status_code}"
        
        data = response.json()
        assert "access_token" in data, "Login response should contain 'access_token'"
        assert "user" in data, "Login response should contain 'user'"
        assert data["user"]["role"] in ["admin", "operator", "cpo"], "User should have backoffice role"
        
        print(f"PASS: Admin login successful - role: {data['user']['role']}")
        return data["access_token"]


class TestBackofficeWithAuth:
    """Tests for authenticated backoffice endpoints"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Authentication failed - skipping authenticated tests")
    
    def test_admin_dashboard_kpis(self, auth_token):
        """Test that /api/admin/dashboard returns KPIs with auth"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/admin/dashboard", headers=headers)
        assert response.status_code == 200, f"Dashboard KPIs failed with status {response.status_code}"
        
        data = response.json()
        assert "total_stations" in data
        assert "total_connectors" in data
        assert "active_sessions" in data
        assert "total_revenue" in data
        
        print(f"PASS: Admin dashboard KPIs - stations: {data['total_stations']}, connectors: {data['total_connectors']}")
    
    def test_stations_list(self, auth_token):
        """Test that /api/stations returns stations list"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/stations", headers=headers)
        assert response.status_code == 200, f"Stations list failed with status {response.status_code}"
        
        data = response.json()
        assert isinstance(data, list)
        print(f"PASS: Stations list - {len(data)} station(s)")
    
    def test_recent_sessions(self, auth_token):
        """Test that /api/admin/sessions/recent returns recent sessions"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/admin/sessions/recent", headers=headers)
        assert response.status_code == 200, f"Recent sessions failed with status {response.status_code}"
        
        data = response.json()
        assert isinstance(data, list)
        print(f"PASS: Recent sessions - {len(data)} session(s)")


class TestOCPPWebSocketEndpoints:
    """Tests for OCPP webhook/callback endpoints"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Authentication failed")
    
    def test_ocpp_chargers_list(self, auth_token):
        """Test that /api/ocpp/chargers returns chargers list"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.get(f"{BASE_URL}/api/ocpp/chargers", headers=headers)
        assert response.status_code == 200, f"OCPP chargers list failed with status {response.status_code}"
        
        data = response.json()
        assert isinstance(data, list)
        print(f"PASS: OCPP chargers list - {len(data)} charger(s)")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
