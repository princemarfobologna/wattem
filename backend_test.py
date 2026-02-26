#!/usr/bin/env python3
"""
WATTSC EV CPMS Backend API Testing Suite
Tests all critical API endpoints for the EV charging management system
"""

import requests
import sys
import json
from datetime import datetime
from typing import Dict, Any, Optional

class WATTSCAPITester:
    def __init__(self, base_url: str = "https://ocpp-station-hub.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.token = None
        self.admin_user = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []
        
        # Test credentials
        self.admin_email = "admin@wattsc.ma"
        self.admin_password = "admin123"
        
        print(f"🚀 WATTSC EV CPMS API Testing Suite")
        print(f"📡 Backend URL: {self.base_url}")
        print(f"🔗 API Base: {self.api_url}")
        print("=" * 60)

    def log_test(self, name: str, success: bool, details: str = "", response_data: Any = None):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            
        result = {
            "test_name": name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat(),
            "response_data": response_data
        }
        self.test_results.append(result)
        
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {name}")
        if details:
            print(f"    {details}")
        if not success and response_data:
            print(f"    Response: {response_data}")

    def make_request(self, method: str, endpoint: str, data: Dict = None, 
                    expected_status: int = 200, auth_required: bool = True) -> tuple:
        """Make HTTP request with proper headers"""
        url = f"{self.api_url}/{endpoint.lstrip('/')}"
        headers = {'Content-Type': 'application/json'}
        
        if auth_required and self.token:
            headers['Authorization'] = f'Bearer {self.token}'
        
        try:
            if method.upper() == 'GET':
                response = requests.get(url, headers=headers, timeout=30)
            elif method.upper() == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=30)
            elif method.upper() == 'PUT':
                response = requests.put(url, json=data, headers=headers, timeout=30)
            elif method.upper() == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=30)
            else:
                return False, {"error": f"Unsupported method: {method}"}
            
            success = response.status_code == expected_status
            try:
                response_data = response.json()
            except:
                response_data = {"status_code": response.status_code, "text": response.text[:200]}
            
            return success, response_data
            
        except requests.exceptions.RequestException as e:
            return False, {"error": str(e)}

    def test_health_check(self):
        """Test health check endpoint"""
        success, data = self.make_request('GET', '/health', auth_required=False)
        
        if success and data.get('status') == 'healthy':
            self.log_test("Health Check", True, f"Service: {data.get('service', 'N/A')}")
        else:
            self.log_test("Health Check", False, "Health endpoint failed", data)
        
        return success

    def test_admin_login(self):
        """Test admin login"""
        login_data = {
            "email": self.admin_email,
            "password": self.admin_password
        }
        
        success, data = self.make_request('POST', '/auth/login', login_data, auth_required=False)
        
        if success and 'access_token' in data:
            self.token = data['access_token']
            self.admin_user = data.get('user', {})
            user_role = self.admin_user.get('role', 'unknown')
            self.log_test("Admin Login", True, f"Role: {user_role}, Token received")
        else:
            self.log_test("Admin Login", False, "Login failed", data)
        
        return success

    def test_stations_endpoint(self):
        """Test stations listing"""
        success, data = self.make_request('GET', '/stations', auth_required=False)
        
        if success and isinstance(data, list):
            station_count = len(data)
            cities = set(s.get('location', {}).get('city') for s in data if s.get('location', {}).get('city'))
            self.log_test("Stations List", True, f"Found {station_count} stations in {len(cities)} cities")
            
            # Test individual station details
            if data:
                station_id = data[0].get('id')
                if station_id:
                    success2, station_data = self.make_request('GET', f'/stations/{station_id}', auth_required=False)
                    if success2:
                        connectors = len(station_data.get('connectors', []))
                        self.log_test("Station Details", True, f"Station has {connectors} connectors")
                    else:
                        self.log_test("Station Details", False, "Failed to get station details", station_data)
        else:
            self.log_test("Stations List", False, "Failed to get stations", data)
        
        return success

    def test_admin_dashboard(self):
        """Test admin dashboard KPIs"""
        if not self.token:
            self.log_test("Admin Dashboard", False, "No auth token available")
            return False
        
        success, data = self.make_request('GET', '/admin/dashboard')
        
        if success and isinstance(data, dict):
            kpis = {
                'total_stations': data.get('total_stations', 0),
                'total_connectors': data.get('total_connectors', 0),
                'active_sessions': data.get('active_sessions', 0),
                'total_revenue': data.get('total_revenue', 0),
                'total_energy_kwh': data.get('total_energy_kwh', 0)
            }
            
            details = f"Stations: {kpis['total_stations']}, Connectors: {kpis['total_connectors']}, Revenue: {kpis['total_revenue']} MAD"
            self.log_test("Admin Dashboard KPIs", True, details)
        else:
            self.log_test("Admin Dashboard KPIs", False, "Failed to get dashboard data", data)
        
        return success

    def test_recent_sessions(self):
        """Test recent sessions endpoint"""
        if not self.token:
            self.log_test("Recent Sessions", False, "No auth token available")
            return False
        
        success, data = self.make_request('GET', '/admin/sessions/recent')
        
        if success and isinstance(data, list):
            self.log_test("Recent Sessions", True, f"Found {len(data)} recent sessions")
        else:
            self.log_test("Recent Sessions", False, "Failed to get recent sessions", data)
        
        return success

    def test_user_profile(self):
        """Test user profile endpoint"""
        if not self.token:
            self.log_test("User Profile", False, "No auth token available")
            return False
        
        success, data = self.make_request('GET', '/auth/me')
        
        if success and data.get('email') == self.admin_email:
            role = data.get('role', 'unknown')
            name = data.get('full_name', 'N/A')
            self.log_test("User Profile", True, f"Name: {name}, Role: {role}")
        else:
            self.log_test("User Profile", False, "Failed to get user profile", data)
        
        return success

    def test_amenities_and_reference_data(self):
        """Test reference data endpoints"""
        endpoints = [
            ('/amenities', 'Amenities'),
            ('/connector-types', 'Connector Types'),
            ('/payment-methods', 'Payment Methods')
        ]
        
        all_success = True
        for endpoint, name in endpoints:
            success, data = self.make_request('GET', endpoint, auth_required=False)
            if success and isinstance(data, list) and len(data) > 0:
                self.log_test(f"Reference Data - {name}", True, f"Found {len(data)} items")
            else:
                self.log_test(f"Reference Data - {name}", False, f"Failed to get {name.lower()}", data)
                all_success = False
        
        return all_success

    def test_subscription_plans(self):
        """Test subscription plans endpoint"""
        success, data = self.make_request('GET', '/subscriptions/plans', auth_required=False)
        
        if success and isinstance(data, list):
            plans = [p.get('plan') for p in data]
            self.log_test("Subscription Plans", True, f"Available plans: {', '.join(plans)}")
        else:
            self.log_test("Subscription Plans", False, "Failed to get subscription plans", data)
        
        return success

    def run_all_tests(self):
        """Run comprehensive API test suite"""
        print("\n🧪 Starting Backend API Tests...\n")
        
        # Core API tests
        tests = [
            ("Health Check", self.test_health_check),
            ("Admin Login", self.test_admin_login),
            ("Stations API", self.test_stations_endpoint),
            ("Admin Dashboard", self.test_admin_dashboard),
            ("Recent Sessions", self.test_recent_sessions),
            ("User Profile", self.test_user_profile),
            ("Reference Data", self.test_amenities_and_reference_data),
            ("Subscription Plans", self.test_subscription_plans),
        ]
        
        for test_name, test_func in tests:
            try:
                test_func()
            except Exception as e:
                self.log_test(test_name, False, f"Exception: {str(e)}")
            print()  # Add spacing between tests
        
        # Print summary
        print("=" * 60)
        print(f"📊 TEST SUMMARY")
        print(f"Total Tests: {self.tests_run}")
        print(f"Passed: {self.tests_passed}")
        print(f"Failed: {self.tests_run - self.tests_passed}")
        print(f"Success Rate: {(self.tests_passed/self.tests_run*100):.1f}%" if self.tests_run > 0 else "0%")
        
        # Identify critical failures
        critical_failures = []
        for result in self.test_results:
            if not result['success'] and result['test_name'] in ['Health Check', 'Admin Login', 'Stations API']:
                critical_failures.append(result['test_name'])
        
        if critical_failures:
            print(f"\n🚨 CRITICAL FAILURES: {', '.join(critical_failures)}")
            return False
        
        return self.tests_passed == self.tests_run

def main():
    """Main test execution"""
    tester = WATTSCAPITester()
    
    try:
        success = tester.run_all_tests()
        
        # Save detailed results
        with open('/app/backend_test_results.json', 'w') as f:
            json.dump({
                'timestamp': datetime.now().isoformat(),
                'summary': {
                    'total_tests': tester.tests_run,
                    'passed': tester.tests_passed,
                    'failed': tester.tests_run - tester.tests_passed,
                    'success_rate': (tester.tests_passed/tester.tests_run*100) if tester.tests_run > 0 else 0
                },
                'results': tester.test_results
            }, f, indent=2)
        
        print(f"\n📄 Detailed results saved to: /app/backend_test_results.json")
        
        return 0 if success else 1
        
    except KeyboardInterrupt:
        print("\n⏹️  Tests interrupted by user")
        return 1
    except Exception as e:
        print(f"\n💥 Unexpected error: {str(e)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())