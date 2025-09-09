import requests
import sys
from datetime import datetime, date, timedelta
import json

class IntegrationTester:
    def __init__(self, base_url="https://interest-calc-6.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.test_results = []

    def log_result(self, test_name, success, message=""):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        self.test_results.append({
            'test': test_name,
            'success': success,
            'message': message
        })
        print(f"{status}: {test_name} - {message}")

    def test_complete_workflow(self):
        """Test complete loan → tranche → interest rate → calculation workflow"""
        print("🚀 Testing Complete Loan Interest Calculator Workflow")
        print("=" * 70)
        
        # Step 1: Create a loan
        print("\n📋 Step 1: Creating Loan")
        loan_data = {
            "borrower": "Integration Test Borrower",
            "start_date": "2024-01-01",
            "amount": 200000.00,
            "status": "Active"
        }
        
        try:
            response = requests.post(f"{self.api_url}/loans", json=loan_data)
            if response.status_code == 200:
                loan = response.json()
                loan_id = loan['id']
                self.log_result("Create Loan", True, f"Loan ID: {loan_id}")
            else:
                self.log_result("Create Loan", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_result("Create Loan", False, str(e))
            return False
        
        # Step 2: Create a tranche
        print("\n📋 Step 2: Creating Tranche")
        tranche_data = {
            "loan_id": loan_id,
            "disbursement_date": "2024-01-15",
            "amount": 100000.00,
            "status": "Active"
        }
        
        try:
            response = requests.post(f"{self.api_url}/tranches", json=tranche_data)
            if response.status_code == 200:
                tranche = response.json()
                tranche_id = tranche['id']
                self.log_result("Create Tranche", True, f"Tranche ID: {tranche_id}")
            else:
                self.log_result("Create Tranche", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_result("Create Tranche", False, str(e))
            return False
        
        # Step 3: Create interest rate period
        print("\n📋 Step 3: Creating Interest Rate Period")
        rate_data = {
            "tranche_id": tranche_id,
            "start_date": "2024-01-15",
            "end_date": "2024-03-15",
            "rate_percent": 9.5
        }
        
        try:
            response = requests.post(f"{self.api_url}/interest-rate-periods", json=rate_data)
            if response.status_code == 200:
                rate_period = response.json()
                self.log_result("Create Interest Rate Period", True, f"Rate: {rate_period['rate_percent']}%")
            else:
                self.log_result("Create Interest Rate Period", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_result("Create Interest Rate Period", False, str(e))
            return False
        
        # Step 4: Calculate interest for 60 days
        print("\n📋 Step 4: Calculating Interest (60 days)")
        from_date = "2024-01-15"
        to_date = "2024-03-15"  # 60 days
        
        try:
            url = f"{self.api_url}/calculate-interest/{tranche_id}?from_date={from_date}&to_date={to_date}"
            response = requests.post(url)
            if response.status_code == 200:
                calc_result = response.json()
                self.log_result("Calculate Interest", True, f"Calculations: {calc_result['calculations_count']}")
            else:
                self.log_result("Calculate Interest", False, f"Status: {response.status_code}")
                return False
        except Exception as e:
            self.log_result("Calculate Interest", False, str(e))
            return False
        
        # Step 5: Retrieve and verify calculations
        print("\n📋 Step 5: Retrieving Interest Calculations")
        try:
            response = requests.get(f"{self.api_url}/interest-calculations/{tranche_id}")
            if response.status_code == 200:
                calculations = response.json()
                if calculations:
                    total_interest = sum(calc['interest_amount'] for calc in calculations)
                    final_balance = calculations[-1]['closing_balance']
                    
                    # Verify ACT/365 calculation manually
                    expected_daily_interest = (100000 * (9.5 / 100)) / 365
                    expected_total_interest = expected_daily_interest * 60  # 60 days
                    
                    self.log_result("Retrieve Calculations", True, 
                                  f"Total Interest: ${total_interest:.2f}, Final Balance: ${final_balance:.2f}")
                    
                    # Verify calculation accuracy (within 1% tolerance)
                    accuracy = abs(total_interest - expected_total_interest) / expected_total_interest
                    if accuracy < 0.01:
                        self.log_result("ACT/365 Accuracy", True, 
                                      f"Expected: ${expected_total_interest:.2f}, Actual: ${total_interest:.2f}")
                    else:
                        self.log_result("ACT/365 Accuracy", False, 
                                      f"Expected: ${expected_total_interest:.2f}, Actual: ${total_interest:.2f}")
                else:
                    self.log_result("Retrieve Calculations", False, "No calculations found")
            else:
                self.log_result("Retrieve Calculations", False, f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("Retrieve Calculations", False, str(e))
        
        # Step 6: Verify dashboard updates
        print("\n📋 Step 6: Verifying Dashboard Updates")
        try:
            response = requests.get(f"{self.api_url}/dashboard/summary")
            if response.status_code == 200:
                summary = response.json()
                self.log_result("Dashboard Update", True, 
                              f"Loans: {summary['total_loans']}, Tranches: {summary['total_tranches']}, Portfolio: ${summary['total_portfolio_value']}")
            else:
                self.log_result("Dashboard Update", False, f"Status: {response.status_code}")
        except Exception as e:
            self.log_result("Dashboard Update", False, str(e))
        
        return True

    def test_edge_cases(self):
        """Test edge cases and error handling"""
        print("\n📋 Testing Edge Cases")
        
        # Test invalid loan ID for tranche
        try:
            invalid_tranche_data = {
                "loan_id": "invalid-loan-id",
                "disbursement_date": "2024-01-15",
                "amount": 50000.00
            }
            response = requests.post(f"{self.api_url}/tranches", json=invalid_tranche_data)
            if response.status_code == 404:
                self.log_result("Invalid Loan ID Handling", True, "Correctly rejected invalid loan ID")
            else:
                self.log_result("Invalid Loan ID Handling", False, f"Unexpected status: {response.status_code}")
        except Exception as e:
            self.log_result("Invalid Loan ID Handling", False, str(e))
        
        # Test invalid tranche ID for interest rate
        try:
            invalid_rate_data = {
                "tranche_id": "invalid-tranche-id",
                "start_date": "2024-01-15",
                "rate_percent": 8.0
            }
            response = requests.post(f"{self.api_url}/interest-rate-periods", json=invalid_rate_data)
            if response.status_code == 404:
                self.log_result("Invalid Tranche ID Handling", True, "Correctly rejected invalid tranche ID")
            else:
                self.log_result("Invalid Tranche ID Handling", False, f"Unexpected status: {response.status_code}")
        except Exception as e:
            self.log_result("Invalid Tranche ID Handling", False, str(e))

    def print_summary(self):
        """Print test summary"""
        print("\n" + "=" * 70)
        print("📊 INTEGRATION TEST SUMMARY")
        print("=" * 70)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result['success'])
        failed_tests = total_tests - passed_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"Passed: {passed_tests}")
        print(f"Failed: {failed_tests}")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        
        if failed_tests > 0:
            print("\n❌ FAILED TESTS:")
            for result in self.test_results:
                if not result['success']:
                    print(f"  - {result['test']}: {result['message']}")
        
        return failed_tests == 0

def main():
    tester = IntegrationTester()
    
    # Run complete workflow test
    workflow_success = tester.test_complete_workflow()
    
    # Run edge case tests
    tester.test_edge_cases()
    
    # Print summary
    all_passed = tester.print_summary()
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())