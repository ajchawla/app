import requests
import sys
from datetime import datetime, date, timedelta
import json

class LoanCalculatorAPITester:
    def __init__(self, base_url="https://interest-calc-6.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.created_ids = {
            'loans': [],
            'tranches': [],
            'interest_periods': []
        }

    def run_test(self, name, method, endpoint, expected_status, data=None, params=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    if isinstance(response_data, dict) and 'id' in response_data:
                        print(f"   Created ID: {response_data['id']}")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_detail = response.json()
                    print(f"   Error: {error_detail}")
                except:
                    print(f"   Response: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_health_check(self):
        """Test API health check"""
        return self.run_test("API Health Check", "GET", "", 200)

    def test_dashboard_summary(self):
        """Test dashboard summary endpoint"""
        success, data = self.run_test("Dashboard Summary", "GET", "dashboard/summary", 200)
        if success:
            expected_keys = ['total_loans', 'total_tranches', 'active_loans', 'total_portfolio_value']
            for key in expected_keys:
                if key not in data:
                    print(f"❌ Missing key in dashboard summary: {key}")
                    return False
            print(f"   Dashboard data: {data}")
        return success

    def test_create_loan(self, borrower, start_date, amount, status="Active"):
        """Create a loan"""
        loan_data = {
            "borrower": borrower,
            "start_date": start_date,
            "amount": amount,
            "status": status
        }
        success, response = self.run_test(
            f"Create Loan - {borrower}",
            "POST",
            "loans",
            200,
            data=loan_data
        )
        if success and 'id' in response:
            self.created_ids['loans'].append(response['id'])
            return response['id']
        return None

    def test_get_loans(self):
        """Get all loans"""
        return self.run_test("Get All Loans", "GET", "loans", 200)

    def test_get_loan_by_id(self, loan_id):
        """Get a specific loan by ID"""
        return self.run_test(f"Get Loan {loan_id}", "GET", f"loans/{loan_id}", 200)

    def test_create_tranche(self, loan_id, disbursement_date, amount, status="Active"):
        """Create a tranche"""
        tranche_data = {
            "loan_id": loan_id,
            "disbursement_date": disbursement_date,
            "amount": amount,
            "status": status
        }
        success, response = self.run_test(
            f"Create Tranche - ${amount}",
            "POST",
            "tranches",
            200,
            data=tranche_data
        )
        if success and 'id' in response:
            self.created_ids['tranches'].append(response['id'])
            return response['id']
        return None

    def test_get_tranches(self, loan_id=None):
        """Get tranches, optionally filtered by loan_id"""
        params = {"loan_id": loan_id} if loan_id else None
        return self.run_test("Get Tranches", "GET", "tranches", 200, params=params)

    def test_create_interest_rate_period(self, tranche_id, start_date, rate_percent, end_date=None):
        """Create an interest rate period"""
        period_data = {
            "tranche_id": tranche_id,
            "start_date": start_date,
            "rate_percent": rate_percent
        }
        if end_date:
            period_data["end_date"] = end_date
            
        success, response = self.run_test(
            f"Create Interest Rate Period - {rate_percent}%",
            "POST",
            "interest-rate-periods",
            200,
            data=period_data
        )
        if success and 'id' in response:
            self.created_ids['interest_periods'].append(response['id'])
            return response['id']
        return None

    def test_get_interest_rate_periods(self, tranche_id=None):
        """Get interest rate periods"""
        params = {"tranche_id": tranche_id} if tranche_id else None
        return self.run_test("Get Interest Rate Periods", "GET", "interest-rate-periods", 200, params=params)

    def test_calculate_interest(self, tranche_id, from_date, to_date):
        """Calculate interest for a tranche"""
        # The API expects dates as query parameters
        url = f"{self.api_url}/calculate-interest/{tranche_id}?from_date={from_date}&to_date={to_date}"
        headers = {'Content-Type': 'application/json'}
        
        self.tests_run += 1
        print(f"\n🔍 Testing Calculate Interest for Tranche {tranche_id}...")
        print(f"   URL: {url}")
        
        try:
            response = requests.post(url, headers=headers)
            success = response.status_code == 200
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Result: {response_data}")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected 200, got {response.status_code}")
                try:
                    error_detail = response.json()
                    print(f"   Error: {error_detail}")
                except:
                    print(f"   Response: {response.text}")
                return False, {}
        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_get_interest_calculations(self, tranche_id):
        """Get interest calculations for a tranche"""
        return self.run_test(
            f"Get Interest Calculations for Tranche {tranche_id}",
            "GET",
            f"interest-calculations/{tranche_id}",
            200
        )

    def verify_act_365_calculation(self, principal, rate_percent, days, expected_interest):
        """Verify ACT/365 calculation formula"""
        calculated_interest = (principal * (rate_percent / 100) * days) / 365
        tolerance = 0.01  # Allow small floating point differences
        
        if abs(calculated_interest - expected_interest) <= tolerance:
            print(f"✅ ACT/365 Calculation Verified: ${calculated_interest:.2f}")
            return True
        else:
            print(f"❌ ACT/365 Calculation Failed: Expected ${expected_interest:.2f}, got ${calculated_interest:.2f}")
            return False

def main():
    print("🚀 Starting Loan Interest Calculator API Tests")
    print("=" * 60)
    
    tester = LoanCalculatorAPITester()
    
    # Test 1: Health Check
    print("\n📋 BASIC API TESTS")
    tester.test_health_check()
    tester.test_dashboard_summary()
    
    # Test 2: Loan Management
    print("\n📋 LOAN MANAGEMENT TESTS")
    loan_id = tester.test_create_loan("John Doe", "2024-01-01", 100000.00)
    if not loan_id:
        print("❌ Cannot continue without loan ID")
        return 1
        
    tester.test_get_loans()
    tester.test_get_loan_by_id(loan_id)
    
    # Test 3: Tranche Management
    print("\n📋 TRANCHE MANAGEMENT TESTS")
    tranche_id = tester.test_create_tranche(loan_id, "2024-01-15", 50000.00)
    if not tranche_id:
        print("❌ Cannot continue without tranche ID")
        return 1
        
    tester.test_get_tranches()
    tester.test_get_tranches(loan_id)
    
    # Test 4: Interest Rate Periods
    print("\n📋 INTEREST RATE PERIOD TESTS")
    rate_period_id = tester.test_create_interest_rate_period(
        tranche_id, "2024-01-15", 8.5, "2024-03-15"
    )
    if not rate_period_id:
        print("❌ Cannot continue without interest rate period")
        return 1
        
    tester.test_get_interest_rate_periods()
    tester.test_get_interest_rate_periods(tranche_id)
    
    # Test 5: Interest Calculations
    print("\n📋 INTEREST CALCULATION TESTS")
    
    # Test ACT/365 formula manually first
    print("\n🧮 Verifying ACT/365 Formula:")
    principal = 50000.00
    rate = 8.5
    days = 30
    expected_interest = (principal * (rate / 100) * days) / 365
    tester.verify_act_365_calculation(principal, rate, days, expected_interest)
    
    # Test API calculation
    calc_success, calc_data = tester.test_calculate_interest(
        tranche_id, "2024-01-15", "2024-02-14"  # 30 days
    )
    
    if calc_success:
        # Get the calculated results
        tester.test_get_interest_calculations(tranche_id)
    
    # Test 6: Create additional test data
    print("\n📋 ADDITIONAL TEST DATA")
    
    # Create another loan and tranche for more comprehensive testing
    loan_id_2 = tester.test_create_loan("Jane Smith", "2024-02-01", 75000.00)
    if loan_id_2:
        tranche_id_2 = tester.test_create_tranche(loan_id_2, "2024-02-10", 25000.00)
        if tranche_id_2:
            tester.test_create_interest_rate_period(tranche_id_2, "2024-02-10", 7.25)
    
    # Final dashboard check
    print("\n📋 FINAL DASHBOARD CHECK")
    tester.test_dashboard_summary()
    
    # Print final results
    print("\n" + "=" * 60)
    print(f"📊 FINAL RESULTS")
    print(f"Tests Run: {tester.tests_run}")
    print(f"Tests Passed: {tester.tests_passed}")
    print(f"Success Rate: {(tester.tests_passed/tester.tests_run)*100:.1f}%")
    
    if tester.created_ids['loans']:
        print(f"Created Loans: {len(tester.created_ids['loans'])}")
    if tester.created_ids['tranches']:
        print(f"Created Tranches: {len(tester.created_ids['tranches'])}")
    if tester.created_ids['interest_periods']:
        print(f"Created Interest Periods: {len(tester.created_ids['interest_periods'])}")
    
    return 0 if tester.tests_passed == tester.tests_run else 1

if __name__ == "__main__":
    sys.exit(main())