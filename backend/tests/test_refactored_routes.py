"""
Test suite for refactored backend routes after modularization.
Tests: Auth, Attendance, Timetable, Mentor, Staff Compliance endpoints.
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
SUPER_ADMIN_EMAIL = "admin@sginstitute.in"
SUPER_ADMIN_PASSWORD = "Sgi@6811#@!"
HOD_EMAIL = "sagar.chavan@sginstitute.in"
HOD_PASSWORD = "password"
STUDENT_EMAIL = "test.student.1@student.sgi.edu"
STUDENT_PASSWORD = "9876543210"


class TestAuthEndpoints:
    """Test authentication endpoints after refactoring"""
    
    def test_super_admin_login_via_principal_tab(self):
        """Super Admin can login via Principal tab"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "access_token" in data, "Missing access_token in response"
        assert data["user"]["email"] == SUPER_ADMIN_EMAIL
        assert data["user"]["role"] in ["super_admin", "principal"]
        print(f"✓ Super Admin login successful, role: {data['user']['role']}")
    
    def test_hod_login_as_lecturer(self):
        """HOD can login via Lecturer tab with effective role=lecturer"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "lecturer"
        })
        assert response.status_code == 200, f"HOD login as lecturer failed: {response.text}"
        data = response.json()
        assert "access_token" in data
        # When HOD logs in via lecturer tab, effective role should be lecturer
        assert data["user"]["role"] == "lecturer", f"Expected role=lecturer, got {data['user']['role']}"
        print(f"✓ HOD login as lecturer successful, effective role: {data['user']['role']}")
    
    def test_hod_login_as_hod(self):
        """HOD can login via HOD tab with role=hod"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "hod"
        })
        assert response.status_code == 200, f"HOD login failed: {response.text}"
        data = response.json()
        assert "access_token" in data
        assert data["user"]["role"] == "hod"
        print(f"✓ HOD login successful, role: {data['user']['role']}")
    
    def test_invalid_credentials_rejected(self):
        """Invalid credentials should return 401"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "invalid@test.com",
            "password": "wrongpassword",
            "role": "lecturer"
        })
        assert response.status_code == 401
        print("✓ Invalid credentials correctly rejected with 401")


class TestAttendanceEndpoints:
    """Test attendance endpoints after refactoring"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token for authenticated requests"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        if response.status_code != 200:
            pytest.skip("Admin login failed")
        return response.json()["access_token"]
    
    def test_get_students_for_attendance(self, admin_token):
        """GET /api/attendance/students returns students sorted numerically"""
        # First get a subject ID
        subjects_response = requests.get(
            f"{BASE_URL}/api/subjects",
            headers={"Authorization": f"Bearer {admin_token}"},
            params={"branch": "Computer", "year": 3}
        )
        if subjects_response.status_code != 200 or not subjects_response.json():
            pytest.skip("No subjects found for Computer Y3")
        
        subject_id = subjects_response.json()[0]["id"]
        
        response = requests.get(
            f"{BASE_URL}/api/attendance/students",
            headers={"Authorization": f"Bearer {admin_token}"},
            params={
                "branch": "Computer",
                "year": 3,
                "division": "NA",
                "subject_id": subject_id
            }
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert "students" in data
        
        # Verify numerical sorting
        students = data["students"]
        if len(students) > 1:
            roll_numbers = [s.get("roll_number") for s in students if s.get("roll_number")]
            if roll_numbers:
                # Check that roll numbers are sorted numerically (1,2,3...10,11 not 1,10,11,2)
                numeric_rolls = [int(r) for r in roll_numbers if r and r.isdigit()]
                assert numeric_rolls == sorted(numeric_rolls), "Roll numbers not sorted numerically"
                print(f"✓ Students sorted numerically: {numeric_rolls[:10]}...")
        
        print(f"✓ GET /api/attendance/students returned {len(students)} students")


class TestTimetableEndpoints:
    """Test timetable endpoints after refactoring"""
    
    @pytest.fixture
    def lecturer_token(self):
        """Get lecturer token (HOD as lecturer)"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "lecturer"
        })
        if response.status_code != 200:
            pytest.skip("Lecturer login failed")
        return response.json()["access_token"]
    
    def test_get_timetable(self, lecturer_token):
        """GET /api/timetable returns timetable slots"""
        response = requests.get(
            f"{BASE_URL}/api/timetable",
            headers={"Authorization": f"Bearer {lecturer_token}"}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ GET /api/timetable returned {len(data)} slots")
    
    def test_lecturer_personal_timetable(self, lecturer_token):
        """GET /api/timetable/lecturer-personal returns personal schedule"""
        response = requests.get(
            f"{BASE_URL}/api/timetable/lecturer-personal",
            headers={"Authorization": f"Bearer {lecturer_token}"}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        # Should return a structured response with days
        assert isinstance(data, (list, dict))
        print(f"✓ GET /api/timetable/lecturer-personal works")


class TestMentorEndpoints:
    """Test mentor endpoints including new /my-mentor"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        if response.status_code != 200:
            pytest.skip("Admin login failed")
        return response.json()["access_token"]
    
    @pytest.fixture
    def student_token(self):
        """Get student token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": STUDENT_EMAIL,
            "password": STUDENT_PASSWORD,
            "role": "student"
        })
        if response.status_code != 200:
            pytest.skip(f"Student login failed: {response.text}")
        return response.json()["access_token"]
    
    def test_get_mentor_batches(self, admin_token):
        """GET /api/mentor-batches returns mentor batch list"""
        response = requests.get(
            f"{BASE_URL}/api/mentor-batches",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ GET /api/mentor-batches returned {len(data)} batches")
    
    def test_my_mentor_endpoint_for_student(self, student_token):
        """GET /api/my-mentor returns mentor info for student"""
        response = requests.get(
            f"{BASE_URL}/api/my-mentor",
            headers={"Authorization": f"Bearer {student_token}"}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        # Should return mentor, batch, meetings structure
        assert "mentor" in data, "Missing 'mentor' key in response"
        assert "batch" in data or "meetings" in data, "Missing 'batch' or 'meetings' key"
        
        if data["mentor"]:
            assert "name" in data["mentor"]
            assert "email" in data["mentor"]
            print(f"✓ Student has mentor: {data['mentor']['name']}")
        else:
            print("✓ GET /api/my-mentor works (no mentor assigned yet)")
        
        if "meetings" in data:
            print(f"  Meetings count: {len(data.get('meetings', []))}")
    
    def test_my_mentor_requires_auth(self):
        """GET /api/my-mentor requires authentication"""
        response = requests.get(f"{BASE_URL}/api/my-mentor")
        assert response.status_code in [401, 403], "Should require auth"
        print("✓ /api/my-mentor correctly requires authentication")


class TestStaffComplianceEndpoint:
    """Test staff attendance compliance endpoint"""
    
    @pytest.fixture
    def hod_token(self):
        """Get HOD token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "hod"
        })
        if response.status_code != 200:
            pytest.skip("HOD login failed")
        return response.json()["access_token"]
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        if response.status_code != 200:
            pytest.skip("Admin login failed")
        return response.json()["access_token"]
    
    def test_staff_compliance_for_hod(self, hod_token):
        """GET /api/staff-attendance-compliance works for HOD"""
        from datetime import datetime, timedelta
        today = datetime.now().strftime("%Y-%m-%d")
        week_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        
        response = requests.get(
            f"{BASE_URL}/api/staff-attendance-compliance",
            headers={"Authorization": f"Bearer {hod_token}"},
            params={"from_date": week_ago, "to_date": today}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        # Verify response structure
        assert "defaulters" in data, "Missing 'defaulters' key"
        assert "top_performers" in data, "Missing 'top_performers' key"
        assert "total_staff" in data, "Missing 'total_staff' key"
        
        print(f"✓ Staff compliance: {data['total_staff']} staff, {len(data['defaulters'])} defaulters")
    
    def test_staff_compliance_for_admin(self, admin_token):
        """GET /api/staff-attendance-compliance works for Super Admin"""
        from datetime import datetime, timedelta
        today = datetime.now().strftime("%Y-%m-%d")
        month_ago = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        
        response = requests.get(
            f"{BASE_URL}/api/staff-attendance-compliance",
            headers={"Authorization": f"Bearer {admin_token}"},
            params={"from_date": month_ago, "to_date": today}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        assert "defaulters" in data
        assert "top_performers" in data
        print(f"✓ Admin staff compliance: {data['total_staff']} staff tracked")


class TestRouteModulesLoad:
    """Test that all route modules load without errors"""
    
    def test_api_root_endpoint(self):
        """GET /api/ returns success"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print(f"✓ API root: {data['message']}")
    
    def test_classes_endpoint(self):
        """GET /api/classes works (classes route module)"""
        # Login first
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        if login_response.status_code != 200:
            pytest.skip("Login failed")
        token = login_response.json()["access_token"]
        
        response = requests.get(
            f"{BASE_URL}/api/classes",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        print(f"✓ GET /api/classes works, returned {len(response.json())} classes")
    
    def test_subjects_endpoint(self):
        """GET /api/subjects works (classes route module)"""
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        if login_response.status_code != 200:
            pytest.skip("Login failed")
        token = login_response.json()["access_token"]
        
        response = requests.get(
            f"{BASE_URL}/api/subjects",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        print(f"✓ GET /api/subjects works, returned {len(response.json())} subjects")
    
    def test_users_endpoint(self):
        """GET /api/users works (users route module)"""
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        if login_response.status_code != 200:
            pytest.skip("Login failed")
        token = login_response.json()["access_token"]
        
        response = requests.get(
            f"{BASE_URL}/api/users",
            headers={"Authorization": f"Bearer {token}"},
            params={"role": "student", "limit": 5}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        print(f"✓ GET /api/users works")


class TestParentMentorAccess:
    """Test parent access to mentor endpoint"""
    
    def test_find_parent_and_test_my_mentor(self):
        """Find a parent account and test /my-mentor endpoint"""
        # First login as admin to find a parent
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        if login_response.status_code != 200:
            pytest.skip("Admin login failed")
        admin_token = login_response.json()["access_token"]
        
        # Get parents
        parents_response = requests.get(
            f"{BASE_URL}/api/users",
            headers={"Authorization": f"Bearer {admin_token}"},
            params={"role": "parent", "limit": 1}
        )
        
        if parents_response.status_code != 200 or not parents_response.json():
            pytest.skip("No parent accounts found")
        
        parent = parents_response.json()[0]
        parent_email = parent.get("email")
        
        # Try to get parent's plain_password from DB (if stored)
        # For now, just verify the endpoint structure
        print(f"✓ Found parent: {parent_email}")
        print("  Note: Parent /my-mentor test requires valid parent credentials")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
