"""
Test Principal Feedback Analytics Dashboard API
Tests the new GET /api/feedback/principal-analytics endpoint and role-based access
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials from test_credentials.md
PRINCIPAL_EMAIL = "principal@sginstitute.in"
PRINCIPAL_PASSWORD = "qld3LfFMwCN@"
SUPER_ADMIN_EMAIL = "admin@sginstitute.in"
SUPER_ADMIN_PASSWORD = "Sgi@6811#@!"
STUDENT_PRN = "23068111242003"
STUDENT_PASSWORD = "Sgi@123"
LECTURER_EMAIL = "amit.kulkarni@sginstitute.in"
LECTURER_PASSWORD = "password"


class TestPrincipalAnalyticsAPI:
    """Tests for GET /api/feedback/principal-analytics endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
    
    def login(self, email, password, role):
        """Helper to login and get token"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": email,
            "password": password,
            "role": role
        })
        if response.status_code == 200:
            token = response.json().get("access_token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
            return token
        return None
    
    # ============ PRINCIPAL ACCESS TESTS ============
    
    def test_principal_can_access_analytics(self):
        """Principal role should be able to access principal-analytics endpoint"""
        token = self.login(PRINCIPAL_EMAIL, PRINCIPAL_PASSWORD, "principal")
        if not token:
            pytest.skip("Principal login failed - check credentials")
        
        response = self.session.get(f"{BASE_URL}/api/feedback/principal-analytics")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        # Verify response structure
        assert "departments" in data, "Response should have 'departments' key"
        assert "lecturers" in data, "Response should have 'lecturers' key"
        assert "questions" in data, "Response should have 'questions' key"
        assert "top_performers" in data, "Response should have 'top_performers' key"
        assert "needs_improvement" in data, "Response should have 'needs_improvement' key"
        assert "total_responses" in data, "Response should have 'total_responses' key"
        print(f"✓ Principal can access analytics - {data['total_responses']} total responses")
    
    def test_principal_analytics_returns_department_data(self):
        """Principal analytics should return department-wise aggregated data"""
        token = self.login(PRINCIPAL_EMAIL, PRINCIPAL_PASSWORD, "principal")
        if not token:
            pytest.skip("Principal login failed")
        
        response = self.session.get(f"{BASE_URL}/api/feedback/principal-analytics")
        assert response.status_code == 200
        
        data = response.json()
        departments = data.get("departments", [])
        
        if len(departments) > 0:
            dept = departments[0]
            assert "department" in dept, "Department should have 'department' name"
            assert "average_rating" in dept, "Department should have 'average_rating'"
            assert "total_responses" in dept, "Department should have 'total_responses'"
            assert "lecturer_count" in dept, "Department should have 'lecturer_count'"
            print(f"✓ Department data structure correct - {len(departments)} departments found")
            for d in departments:
                print(f"  - {d['department']}: avg={d['average_rating']}, responses={d['total_responses']}, lecturers={d['lecturer_count']}")
        else:
            print("✓ No departments found (empty data case)")
    
    def test_principal_analytics_with_branch_filter(self):
        """Principal analytics should filter by branch when provided"""
        token = self.login(PRINCIPAL_EMAIL, PRINCIPAL_PASSWORD, "principal")
        if not token:
            pytest.skip("Principal login failed")
        
        # First get all data
        response_all = self.session.get(f"{BASE_URL}/api/feedback/principal-analytics")
        assert response_all.status_code == 200
        all_data = response_all.json()
        
        # Then filter by Mechanical
        response_filtered = self.session.get(f"{BASE_URL}/api/feedback/principal-analytics?branch=Mechanical")
        assert response_filtered.status_code == 200
        filtered_data = response_filtered.json()
        
        # Filtered should have <= total responses
        assert filtered_data["total_responses"] <= all_data["total_responses"], \
            "Filtered responses should be <= total responses"
        
        # If Mechanical data exists, verify it's filtered correctly
        if filtered_data["total_responses"] > 0:
            for dept in filtered_data.get("departments", []):
                assert dept["department"] == "Mechanical", f"Expected only Mechanical, got {dept['department']}"
            print(f"✓ Branch filter works - Mechanical: {filtered_data['total_responses']} responses")
        else:
            print("✓ Branch filter works - No Mechanical data found")
    
    def test_principal_analytics_returns_lecturer_data(self):
        """Principal analytics should return lecturer-wise data with subject breakdown"""
        token = self.login(PRINCIPAL_EMAIL, PRINCIPAL_PASSWORD, "principal")
        if not token:
            pytest.skip("Principal login failed")
        
        response = self.session.get(f"{BASE_URL}/api/feedback/principal-analytics")
        assert response.status_code == 200
        
        data = response.json()
        lecturers = data.get("lecturers", [])
        
        if len(lecturers) > 0:
            lect = lecturers[0]
            assert "lecturer_id" in lect, "Lecturer should have 'lecturer_id'"
            assert "lecturer_name" in lect, "Lecturer should have 'lecturer_name'"
            assert "department" in lect, "Lecturer should have 'department'"
            assert "subject_id" in lect, "Lecturer should have 'subject_id'"
            assert "subject_name" in lect, "Lecturer should have 'subject_name'"
            assert "total_responses" in lect, "Lecturer should have 'total_responses'"
            assert "question_averages" in lect, "Lecturer should have 'question_averages'"
            assert "overall_average" in lect, "Lecturer should have 'overall_average'"
            print(f"✓ Lecturer data structure correct - {len(lecturers)} lecturer-subject entries")
        else:
            print("✓ No lecturer data found (empty data case)")
    
    def test_principal_analytics_returns_top_performers(self):
        """Principal analytics should return top performers list"""
        token = self.login(PRINCIPAL_EMAIL, PRINCIPAL_PASSWORD, "principal")
        if not token:
            pytest.skip("Principal login failed")
        
        response = self.session.get(f"{BASE_URL}/api/feedback/principal-analytics")
        assert response.status_code == 200
        
        data = response.json()
        top_performers = data.get("top_performers", [])
        
        if len(top_performers) > 0:
            tp = top_performers[0]
            assert "lecturer_id" in tp, "Top performer should have 'lecturer_id'"
            assert "lecturer_name" in tp, "Top performer should have 'lecturer_name'"
            assert "department" in tp, "Top performer should have 'department'"
            assert "overall_average" in tp, "Top performer should have 'overall_average'"
            assert "total_responses" in tp, "Top performer should have 'total_responses'"
            
            # Verify sorted by rating (descending)
            for i in range(len(top_performers) - 1):
                assert top_performers[i]["overall_average"] >= top_performers[i+1]["overall_average"], \
                    "Top performers should be sorted by rating descending"
            print(f"✓ Top performers list correct - {len(top_performers)} performers")
        else:
            print("✓ No top performers (not enough data)")
    
    def test_principal_analytics_empty_gracefully(self):
        """Principal analytics should return empty data gracefully when no feedback exists"""
        token = self.login(PRINCIPAL_EMAIL, PRINCIPAL_PASSWORD, "principal")
        if not token:
            pytest.skip("Principal login failed")
        
        # Filter by non-existent branch to get empty result
        response = self.session.get(f"{BASE_URL}/api/feedback/principal-analytics?branch=NonExistentBranch")
        assert response.status_code == 200
        
        data = response.json()
        assert data["departments"] == [], "Empty departments should be empty list"
        assert data["lecturers"] == [], "Empty lecturers should be empty list"
        assert data["total_responses"] == 0, "Empty total_responses should be 0"
        print("✓ Empty data handled gracefully")
    
    # ============ SUPER ADMIN ACCESS TESTS ============
    
    def test_super_admin_can_access_analytics(self):
        """Super Admin should also be able to access principal-analytics endpoint"""
        token = self.login(SUPER_ADMIN_EMAIL, SUPER_ADMIN_PASSWORD, "principal")  # Super admin logs in via principal tab
        if not token:
            pytest.skip("Super Admin login failed")
        
        response = self.session.get(f"{BASE_URL}/api/feedback/principal-analytics")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "departments" in data
        assert "lecturers" in data
        print(f"✓ Super Admin can access analytics - {data['total_responses']} total responses")
    
    # ============ ROLE RESTRICTION TESTS ============
    
    def test_student_cannot_access_principal_analytics(self):
        """Student role should NOT be able to access principal-analytics endpoint"""
        token = self.login(STUDENT_PRN, STUDENT_PASSWORD, "student")
        if not token:
            pytest.skip("Student login failed")
        
        response = self.session.get(f"{BASE_URL}/api/feedback/principal-analytics")
        assert response.status_code in [401, 403], f"Expected 401/403 for student, got {response.status_code}"
        print("✓ Student correctly blocked from principal analytics")
    
    def test_lecturer_cannot_access_principal_analytics(self):
        """Lecturer role should NOT be able to access principal-analytics endpoint"""
        token = self.login(LECTURER_EMAIL, LECTURER_PASSWORD, "lecturer")
        if not token:
            pytest.skip("Lecturer login failed")
        
        response = self.session.get(f"{BASE_URL}/api/feedback/principal-analytics")
        assert response.status_code in [401, 403], f"Expected 401/403 for lecturer, got {response.status_code}"
        print("✓ Lecturer correctly blocked from principal analytics")
    
    # ============ EXISTING ANALYTICS ENDPOINT TEST ============
    
    def test_principal_can_access_existing_analytics(self):
        """Principal should also be able to access the existing /api/feedback/analytics endpoint"""
        token = self.login(PRINCIPAL_EMAIL, PRINCIPAL_PASSWORD, "principal")
        if not token:
            pytest.skip("Principal login failed")
        
        response = self.session.get(f"{BASE_URL}/api/feedback/analytics")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "analytics" in data, "Response should have 'analytics' key"
        assert "questions" in data, "Response should have 'questions' key"
        print(f"✓ Principal can access existing analytics endpoint - {len(data.get('analytics', []))} entries")


class TestPrincipalLogin:
    """Tests for Principal login functionality"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
    
    def test_principal_login_success(self):
        """Principal should be able to login with correct credentials"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": PRINCIPAL_EMAIL,
            "password": PRINCIPAL_PASSWORD,
            "role": "principal"
        })
        
        assert response.status_code == 200, f"Principal login failed: {response.text}"
        data = response.json()
        assert "access_token" in data, "Response should have access_token"
        assert data.get("user", {}).get("role") == "principal", "User role should be principal"
        print(f"✓ Principal login successful - {data.get('user', {}).get('name')}")
    
    def test_principal_login_wrong_password(self):
        """Principal login should fail with wrong password"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": PRINCIPAL_EMAIL,
            "password": "wrongpassword",
            "role": "principal"
        })
        
        assert response.status_code in [400, 401], f"Expected 400/401, got {response.status_code}"
        print("✓ Principal login correctly rejects wrong password")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
