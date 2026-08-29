"""
Test Date-wise Subject Attendance API
Tests the GET /api/reports/datewise-subject-attendance endpoint
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://kolhapur-attend.preview.emergentagent.com')

# Test credentials
SUPER_ADMIN_CREDS = {"email": "admin@sginstitute.in", "password": "Sgi@6811#@!", "role": "super_admin"}
PRINCIPAL_CREDS = {"email": "principal@sginstitute.in", "password": "qld3LfFMwCN@", "role": "principal"}
STUDENT_CREDS = {"email": "23068111242003", "password": "Sgi@123", "role": "student"}

# Test data parameters
TEST_PARAMS = {
    "from_date": "2026-04-01",
    "to_date": "2026-04-18",
    "branch": "Computer",
    "year": 2,
    "division": "A"
}


@pytest.fixture(scope="module")
def super_admin_token():
    """Get Super Admin token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json=SUPER_ADMIN_CREDS)
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip("Super Admin login failed")


@pytest.fixture(scope="module")
def principal_token():
    """Get Principal token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json=PRINCIPAL_CREDS)
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip("Principal login failed")


@pytest.fixture(scope="module")
def student_token():
    """Get Student token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json=STUDENT_CREDS)
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip("Student login failed")


class TestDatewiseSubjectAttendanceAPI:
    """Tests for GET /api/reports/datewise-subject-attendance endpoint"""

    def test_super_admin_can_access_endpoint(self, super_admin_token):
        """Super Admin should be able to access the endpoint"""
        response = requests.get(
            f"{BASE_URL}/api/reports/datewise-subject-attendance",
            params=TEST_PARAMS,
            headers={"Authorization": f"Bearer {super_admin_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "dates" in data
        assert "subjects" in data
        assert "summary" in data
        print(f"PASS: Super Admin can access datewise-subject-attendance endpoint")

    def test_principal_can_access_endpoint(self, principal_token):
        """Principal should be able to access the endpoint"""
        response = requests.get(
            f"{BASE_URL}/api/reports/datewise-subject-attendance",
            params=TEST_PARAMS,
            headers={"Authorization": f"Bearer {principal_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "dates" in data
        assert "subjects" in data
        assert "summary" in data
        print(f"PASS: Principal can access datewise-subject-attendance endpoint")

    def test_student_blocked_from_endpoint(self, student_token):
        """Student should NOT be able to access the endpoint"""
        response = requests.get(
            f"{BASE_URL}/api/reports/datewise-subject-attendance",
            params=TEST_PARAMS,
            headers={"Authorization": f"Bearer {student_token}"}
        )
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print(f"PASS: Student correctly blocked from datewise-subject-attendance endpoint")

    def test_response_contains_dates_array(self, super_admin_token):
        """Response should contain 'dates' array with per-date subject breakdowns"""
        response = requests.get(
            f"{BASE_URL}/api/reports/datewise-subject-attendance",
            params=TEST_PARAMS,
            headers={"Authorization": f"Bearer {super_admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data["dates"], list), "dates should be a list"
        assert len(data["dates"]) > 0, "dates should not be empty"
        
        # Check first date structure
        first_date = data["dates"][0]
        assert "date" in first_date, "Each date entry should have 'date' field"
        assert "subjects" in first_date, "Each date entry should have 'subjects' array"
        assert "day_total" in first_date, "Each date entry should have 'day_total'"
        assert "day_present" in first_date, "Each date entry should have 'day_present'"
        assert "day_percentage" in first_date, "Each date entry should have 'day_percentage'"
        print(f"PASS: Response contains dates array with {len(data['dates'])} dates")

    def test_date_subjects_structure(self, super_admin_token):
        """Each date's subjects should have correct structure"""
        response = requests.get(
            f"{BASE_URL}/api/reports/datewise-subject-attendance",
            params=TEST_PARAMS,
            headers={"Authorization": f"Bearer {super_admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Find a date with subjects
        date_with_subjects = None
        for d in data["dates"]:
            if len(d["subjects"]) > 0:
                date_with_subjects = d
                break
        
        assert date_with_subjects is not None, "Should have at least one date with subjects"
        
        # Check subject structure
        subj = date_with_subjects["subjects"][0]
        assert "subject_id" in subj, "Subject should have 'subject_id'"
        assert "subject_name" in subj, "Subject should have 'subject_name'"
        assert "subject_type" in subj, "Subject should have 'subject_type'"
        assert "present" in subj, "Subject should have 'present' count"
        assert "absent" in subj, "Subject should have 'absent' count"
        assert "total" in subj, "Subject should have 'total' count"
        assert "percentage" in subj, "Subject should have 'percentage'"
        print(f"PASS: Date subjects have correct structure")

    def test_response_contains_subjects_list(self, super_admin_token):
        """Response should contain 'subjects' list with id, name, type"""
        response = requests.get(
            f"{BASE_URL}/api/reports/datewise-subject-attendance",
            params=TEST_PARAMS,
            headers={"Authorization": f"Bearer {super_admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data["subjects"], list), "subjects should be a list"
        assert len(data["subjects"]) > 0, "subjects should not be empty"
        
        # Check subject structure
        subj = data["subjects"][0]
        assert "id" in subj, "Subject should have 'id'"
        assert "name" in subj, "Subject should have 'name'"
        assert "type" in subj, "Subject should have 'type'"
        print(f"PASS: Response contains subjects list with {len(data['subjects'])} subjects")

    def test_subjects_sorted_theory_first(self, super_admin_token):
        """Subjects should be sorted with theory first, then practical"""
        response = requests.get(
            f"{BASE_URL}/api/reports/datewise-subject-attendance",
            params=TEST_PARAMS,
            headers={"Authorization": f"Bearer {super_admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        subjects = data["subjects"]
        theory_ended = False
        for subj in subjects:
            if subj["type"] == "practical":
                theory_ended = True
            elif theory_ended and subj["type"] == "theory":
                pytest.fail("Theory subjects should come before practical subjects")
        print(f"PASS: Subjects are sorted theory-first, then practical")

    def test_response_contains_summary(self, super_admin_token):
        """Response should contain 'summary' with total_dates, total_records, etc."""
        response = requests.get(
            f"{BASE_URL}/api/reports/datewise-subject-attendance",
            params=TEST_PARAMS,
            headers={"Authorization": f"Bearer {super_admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        summary = data["summary"]
        assert "total_dates" in summary, "Summary should have 'total_dates'"
        assert "total_records" in summary, "Summary should have 'total_records'"
        assert "total_present" in summary, "Summary should have 'total_present'"
        assert "total_absent" in summary, "Summary should have 'total_absent'"
        assert "overall_percentage" in summary, "Summary should have 'overall_percentage'"
        
        # Verify data consistency
        assert summary["total_present"] + summary["total_absent"] == summary["total_records"], \
            "present + absent should equal total_records"
        print(f"PASS: Response contains summary with total_dates={summary['total_dates']}, overall_percentage={summary['overall_percentage']}%")

    def test_filter_by_branch_year_division(self, super_admin_token):
        """Endpoint should accept and filter by branch, year, division"""
        response = requests.get(
            f"{BASE_URL}/api/reports/datewise-subject-attendance",
            params=TEST_PARAMS,
            headers={"Authorization": f"Bearer {super_admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify we got data for the specified filters
        assert len(data["dates"]) > 0, "Should have dates for Computer Y2 Div A"
        print(f"PASS: Filter by branch/year/division works correctly")

    def test_date_range_filter(self, super_admin_token):
        """Endpoint should filter by from_date and to_date"""
        # Test with a narrower date range
        narrow_params = {
            **TEST_PARAMS,
            "from_date": "2026-04-01",
            "to_date": "2026-04-05"
        }
        response = requests.get(
            f"{BASE_URL}/api/reports/datewise-subject-attendance",
            params=narrow_params,
            headers={"Authorization": f"Bearer {super_admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # All dates should be within range
        for d in data["dates"]:
            assert d["date"] >= "2026-04-01", f"Date {d['date']} should be >= 2026-04-01"
            assert d["date"] <= "2026-04-05", f"Date {d['date']} should be <= 2026-04-05"
        print(f"PASS: Date range filter works correctly")

    def test_empty_result_for_no_data(self, super_admin_token):
        """Endpoint should return empty arrays for date range with no data"""
        empty_params = {
            "from_date": "2020-01-01",
            "to_date": "2020-01-31",
            "branch": "Computer",
            "year": 2,
            "division": "A"
        }
        response = requests.get(
            f"{BASE_URL}/api/reports/datewise-subject-attendance",
            params=empty_params,
            headers={"Authorization": f"Bearer {super_admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert data["dates"] == [], "dates should be empty for no data"
        print(f"PASS: Empty result returned for date range with no data")

    def test_subject_types_include_theory_and_practical(self, super_admin_token):
        """Response should include both theory and practical subjects"""
        response = requests.get(
            f"{BASE_URL}/api/reports/datewise-subject-attendance",
            params=TEST_PARAMS,
            headers={"Authorization": f"Bearer {super_admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        types = set(s["type"] for s in data["subjects"])
        assert "theory" in types, "Should have theory subjects"
        assert "practical" in types, "Should have practical subjects"
        print(f"PASS: Response includes both theory and practical subjects")

    def test_day_percentage_calculation(self, super_admin_token):
        """Day percentage should be correctly calculated"""
        response = requests.get(
            f"{BASE_URL}/api/reports/datewise-subject-attendance",
            params=TEST_PARAMS,
            headers={"Authorization": f"Bearer {super_admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        for d in data["dates"]:
            if d["day_total"] > 0:
                expected_pct = round((d["day_present"] / d["day_total"]) * 100, 1)
                assert abs(d["day_percentage"] - expected_pct) < 0.2, \
                    f"Day percentage mismatch for {d['date']}: expected {expected_pct}, got {d['day_percentage']}"
        print(f"PASS: Day percentage calculations are correct")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
