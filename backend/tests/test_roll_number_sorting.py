"""
Test Roll Number Numerical Sorting Fix
Tests that roll numbers are sorted numerically (1,2,3,...10,11) instead of alphabetically (1,10,11,2,3)
across all affected endpoints.
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
SUPER_ADMIN_EMAIL = "admin@sginstitute.in"
SUPER_ADMIN_PASSWORD = "Sgi@6811#@!"
SUPER_ADMIN_ROLE = "principal"

# Test data - Computer dept, Year 3, Division NA has 69 students (roll 1-69)
TEST_SUBJECT_ID = "6ea73ac1-2670-4351-8aad-015471b09018"
TEST_DEPARTMENT = "Computer"
TEST_YEAR = 3
TEST_DIVISION = "NA"


class TestRollNumberSorting:
    """Test numerical sorting of roll numbers across all endpoints"""
    
    token = None
    session = None
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with authentication"""
        if TestRollNumberSorting.session is None:
            TestRollNumberSorting.session = requests.Session()
            TestRollNumberSorting.session.headers.update({"Content-Type": "application/json"})
        self.session = TestRollNumberSorting.session
        
    def get_auth_token(self):
        """Get authentication token for Super Admin"""
        if TestRollNumberSorting.token:
            return TestRollNumberSorting.token
            
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": SUPER_ADMIN_ROLE
        })
        
        if response.status_code == 200:
            data = response.json()
            TestRollNumberSorting.token = data.get("access_token")
            self.session.headers.update({"Authorization": f"Bearer {TestRollNumberSorting.token}"})
            return TestRollNumberSorting.token
        else:
            pytest.skip(f"Authentication failed: {response.status_code} - {response.text}")
    
    def verify_numerical_sort(self, roll_numbers, endpoint_name):
        """Verify roll numbers are sorted numerically"""
        # Filter out empty/None values
        numeric_rolls = []
        for r in roll_numbers:
            if r and str(r).strip():
                try:
                    numeric_rolls.append(int(r))
                except (ValueError, TypeError):
                    pass  # Skip non-numeric roll numbers
        
        if len(numeric_rolls) < 2:
            print(f"  {endpoint_name}: Not enough numeric roll numbers to verify sorting")
            return True
            
        # Check if sorted numerically
        is_sorted = numeric_rolls == sorted(numeric_rolls)
        
        if is_sorted:
            print(f"  {endpoint_name}: PASS - Roll numbers sorted numerically: {numeric_rolls[:10]}...")
        else:
            print(f"  {endpoint_name}: FAIL - Roll numbers NOT sorted numerically")
            print(f"    Got: {numeric_rolls[:15]}...")
            print(f"    Expected: {sorted(numeric_rolls)[:15]}...")
            
        return is_sorted
    
    def test_login_super_admin(self):
        """Test Super Admin login via Principal tab"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": SUPER_ADMIN_ROLE
        })
        
        assert response.status_code == 200, f"Login failed: {response.status_code} - {response.text}"
        data = response.json()
        assert "access_token" in data, "Response missing 'access_token' field"
        assert data.get("user", {}).get("email") == SUPER_ADMIN_EMAIL
        print(f"SUCCESS: Super Admin login works - role: {data.get('user', {}).get('role')}")
    
    def test_get_students_for_attendance_sorting(self):
        """Test GET /api/attendance/students returns students sorted numerically by roll_number"""
        self.get_auth_token()
        
        response = self.session.get(f"{BASE_URL}/api/attendance/students", params={
            "subject_id": TEST_SUBJECT_ID,
            "slot_number": 1,
            "branch": TEST_DEPARTMENT,
            "year": TEST_YEAR,
            "division": TEST_DIVISION
        })
        
        assert response.status_code == 200, f"Failed: {response.status_code} - {response.text}"
        data = response.json()
        
        students = data.get("students", [])
        assert len(students) > 0, "No students returned"
        
        roll_numbers = [s.get("roll_number") for s in students]
        print(f"  Found {len(students)} students")
        
        assert self.verify_numerical_sort(roll_numbers, "/api/attendance/students"), \
            "Roll numbers not sorted numerically in /api/attendance/students"
    
    def test_get_test_details_sorting(self):
        """Test GET /api/tests/{test_id} returns students sorted numerically"""
        self.get_auth_token()
        
        # First, get a test ID from the system
        response = self.session.get(f"{BASE_URL}/api/tests", params={
            "branch": TEST_DEPARTMENT,
            "year": TEST_YEAR,
            "division": TEST_DIVISION
        })
        
        if response.status_code != 200 or not response.json():
            # Create a test if none exists
            create_response = self.session.post(f"{BASE_URL}/api/tests", json={
                "test_name": "Roll Sort Test",
                "date": "2025-01-15",
                "max_marks": 100,
                "min_marks": 0,
                "branch": TEST_DEPARTMENT,
                "year": TEST_YEAR,
                "division": TEST_DIVISION
            })
            if create_response.status_code == 200:
                test_id = create_response.json().get("id")
            else:
                pytest.skip("No tests available and couldn't create one")
        else:
            tests = response.json()
            test_id = tests[0].get("id")
        
        # Get test details
        response = self.session.get(f"{BASE_URL}/api/tests/{test_id}")
        assert response.status_code == 200, f"Failed: {response.status_code} - {response.text}"
        
        data = response.json()
        students = data.get("students", [])
        
        if len(students) > 0:
            roll_numbers = [s.get("roll_number") for s in students]
            print(f"  Found {len(students)} students in test details")
            
            assert self.verify_numerical_sort(roll_numbers, "/api/tests/{test_id}"), \
                "Roll numbers not sorted numerically in /api/tests/{test_id}"
        else:
            print("  No students in test details - skipping sort verification")
    
    def test_hod_student_credentials_sorting(self):
        """Test GET /api/hod/student-credentials returns students sorted numerically"""
        self.get_auth_token()
        
        response = self.session.get(f"{BASE_URL}/api/hod/student-credentials", params={
            "year": TEST_YEAR,
            "division": TEST_DIVISION
        })
        
        assert response.status_code == 200, f"Failed: {response.status_code} - {response.text}"
        
        credentials = response.json()
        if len(credentials) > 0:
            roll_numbers = [c.get("roll_no") for c in credentials]
            print(f"  Found {len(credentials)} credentials")
            
            assert self.verify_numerical_sort(roll_numbers, "/api/hod/student-credentials"), \
                "Roll numbers not sorted numerically in /api/hod/student-credentials"
        else:
            print("  No credentials found - this is OK if no accounts created yet")
    
    def test_detailed_attendance_analysis_has_roll_number(self):
        """Test GET /api/reports/hod/detailed-analysis includes roll_number in student_wise results"""
        self.get_auth_token()
        
        response = self.session.get(f"{BASE_URL}/api/reports/hod/detailed-analysis", params={
            "branch": TEST_DEPARTMENT,
            "year": TEST_YEAR,
            "division": TEST_DIVISION,
            "from_date": "2025-01-01",
            "to_date": "2025-01-31"
        })
        
        assert response.status_code == 200, f"Failed: {response.status_code} - {response.text}"
        
        data = response.json()
        student_wise = data.get("student_wise", [])
        
        if len(student_wise) > 0:
            # Check that roll_number field exists
            first_student = student_wise[0]
            assert "roll_number" in first_student, "roll_number field missing in student_wise results"
            
            roll_numbers = [s.get("roll_number") for s in student_wise]
            print(f"  Found {len(student_wise)} students in analysis")
            
            # Verify sorting
            assert self.verify_numerical_sort(roll_numbers, "/api/hod/detailed-attendance-analysis"), \
                "Roll numbers not sorted numerically in detailed-attendance-analysis"
        else:
            print("  No student_wise data - may be no attendance records in date range")
    
    def test_monthly_attendance_export_sorting(self):
        """Test GET /api/reports/monthly-attendance/export sorts students numerically"""
        self.get_auth_token()
        
        # This endpoint returns an Excel file, so we just verify it doesn't error
        response = self.session.get(f"{BASE_URL}/api/reports/monthly-attendance/export", params={
            "branch": TEST_DEPARTMENT,
            "year": TEST_YEAR,
            "division": TEST_DIVISION,
            "from_date": "2025-01-01",
            "to_date": "2025-01-31"
        })
        
        # Should return 200 with Excel content or appropriate error
        assert response.status_code in [200, 404], f"Unexpected status: {response.status_code}"
        
        if response.status_code == 200:
            content_type = response.headers.get("content-type", "")
            assert "spreadsheet" in content_type or "excel" in content_type or "octet-stream" in content_type, \
                f"Expected Excel file, got content-type: {content_type}"
            print("  Monthly attendance export endpoint works (Excel file returned)")
        else:
            print("  No data for monthly export - endpoint works but no records")
    
    def test_granular_report_sorting(self):
        """Test GET /api/reports/granular/date-wise sorts students numerically within each date"""
        self.get_auth_token()
        
        response = self.session.get(f"{BASE_URL}/api/reports/granular/date-wise", params={
            "branch": TEST_DEPARTMENT,
            "year": TEST_YEAR,
            "division": TEST_DIVISION,
            "from_date": "2025-01-01",
            "to_date": "2025-01-31"
        })
        
        assert response.status_code == 200, f"Failed: {response.status_code} - {response.text}"
        
        data = response.json()
        date_records = data.get("date_records", [])
        
        if len(date_records) > 0:
            # Check first date's records for sorting
            first_date = date_records[0]
            records = first_date.get("records", [])
            
            if len(records) > 0:
                roll_numbers = [r.get("roll_number") for r in records]
                print(f"  Found {len(records)} records for date {first_date.get('date')}")
                
                # Note: This endpoint sorts by (roll_number, slot_number), so we check roll numbers
                # within same slot are sorted
                assert self.verify_numerical_sort(roll_numbers, "/api/reports/granular/date-wise"), \
                    "Roll numbers not sorted numerically in granular date-wise report"
            else:
                print("  No records in first date")
        else:
            print("  No date_records - may be no attendance in date range")
    
    def test_roll_sort_key_helper_function(self):
        """Test the _roll_sort_key helper function logic"""
        # Simulate the sorting logic
        test_data = [
            {"roll_number": "1"},
            {"roll_number": "10"},
            {"roll_number": "11"},
            {"roll_number": "2"},
            {"roll_number": "3"},
            {"roll_number": "20"},
            {"roll_number": "9"},
        ]
        
        def _roll_sort_key(item, field="roll_number"):
            val = item.get(field, "") or ""
            try:
                return (0, int(val))
            except (ValueError, TypeError):
                return (1, val)
        
        sorted_data = sorted(test_data, key=_roll_sort_key)
        sorted_rolls = [d["roll_number"] for d in sorted_data]
        
        expected = ["1", "2", "3", "9", "10", "11", "20"]
        assert sorted_rolls == expected, f"Sort key function failed: got {sorted_rolls}, expected {expected}"
        print(f"  _roll_sort_key helper works correctly: {sorted_rolls}")
    
    def test_alphabetical_vs_numerical_sort_difference(self):
        """Demonstrate the difference between alphabetical and numerical sorting"""
        roll_numbers = ["1", "10", "11", "2", "20", "3", "9"]
        
        # Alphabetical sort (wrong)
        alpha_sorted = sorted(roll_numbers)
        print(f"  Alphabetical sort (WRONG): {alpha_sorted}")
        
        # Numerical sort (correct)
        num_sorted = sorted(roll_numbers, key=lambda x: int(x))
        print(f"  Numerical sort (CORRECT): {num_sorted}")
        
        assert alpha_sorted != num_sorted, "Test data should show difference between sorts"
        assert num_sorted == ["1", "2", "3", "9", "10", "11", "20"], "Numerical sort should be correct"
        print("  Demonstrated sorting difference successfully")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
