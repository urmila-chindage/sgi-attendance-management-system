"""
Test suite for new features:
1. Persistent login (JWT 30-day expiry)
2. Grid view for attendance marking
3. PWA manifest verification
"""
import pytest
import requests
import os
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials from iteration_25.json
LECTURER_EMAIL = "sagar.chavan@sginstitute.in"
LECTURER_PASSWORD = "password"
STUDENT_EMAIL = "test.student.1@student.sgi.edu"
STUDENT_PASSWORD = "9876543210"


class TestPWAManifest:
    """PWA manifest.json verification tests"""
    
    def test_manifest_accessible(self):
        """Test that manifest.json is accessible"""
        response = requests.get(f"{BASE_URL}/manifest.json")
        assert response.status_code == 200, f"Manifest not accessible: {response.status_code}"
        print("PASS: manifest.json is accessible")
    
    def test_manifest_content(self):
        """Test manifest.json has correct SGI branding"""
        response = requests.get(f"{BASE_URL}/manifest.json")
        assert response.status_code == 200
        
        data = response.json()
        assert data.get("name") == "SGI Attendance", f"Expected 'SGI Attendance', got {data.get('name')}"
        assert data.get("short_name") == "SGI Attend", f"Expected 'SGI Attend', got {data.get('short_name')}"
        assert "icons" in data, "Icons missing from manifest"
        assert len(data["icons"]) >= 2, "Expected at least 2 icons"
        print("PASS: manifest.json has correct SGI branding")


class TestPersistentLogin:
    """Persistent login tests - JWT token with 30-day expiry"""
    
    def test_lecturer_login_returns_token(self):
        """Test lecturer login returns access_token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": LECTURER_EMAIL,
            "password": LECTURER_PASSWORD,
            "role": "lecturer"
        })
        assert response.status_code == 200, f"Login failed: {response.status_code} - {response.text}"
        
        data = response.json()
        assert "access_token" in data, "access_token missing from response"
        assert "user" in data, "user data missing from response"
        assert len(data["access_token"]) > 50, "Token seems too short"
        print(f"PASS: Lecturer login returns token (length: {len(data['access_token'])})")
        return data["access_token"]
    
    def test_token_works_for_authenticated_requests(self):
        """Test that token can be used for authenticated API calls"""
        # First login
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": LECTURER_EMAIL,
            "password": LECTURER_PASSWORD,
            "role": "lecturer"
        })
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        
        # Use token for /api/auth/me
        me_response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert me_response.status_code == 200, f"Auth/me failed: {me_response.status_code}"
        
        user_data = me_response.json()
        assert user_data.get("email") == LECTURER_EMAIL
        print("PASS: Token works for authenticated requests")
    
    def test_student_login_returns_token(self):
        """Test student login returns access_token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": STUDENT_EMAIL,
            "password": STUDENT_PASSWORD,
            "role": "student"
        })
        assert response.status_code == 200, f"Student login failed: {response.status_code} - {response.text}"
        
        data = response.json()
        assert "access_token" in data, "access_token missing from response"
        print("PASS: Student login returns token")


class TestAttendanceEndpoints:
    """Test attendance-related endpoints for grid view functionality"""
    
    @pytest.fixture
    def lecturer_token(self):
        """Get lecturer auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": LECTURER_EMAIL,
            "password": LECTURER_PASSWORD,
            "role": "lecturer"
        })
        if response.status_code != 200:
            pytest.skip("Lecturer login failed")
        return response.json()["access_token"]
    
    def test_lecturer_today_schedule(self, lecturer_token):
        """Test lecturer can get today's schedule"""
        response = requests.get(
            f"{BASE_URL}/api/lecturer/today-schedule",
            headers={"Authorization": f"Bearer {lecturer_token}"}
        )
        assert response.status_code == 200, f"Today schedule failed: {response.status_code}"
        
        data = response.json()
        assert "today_schedule" in data, "today_schedule missing"
        assert "is_timetable_locked" in data, "is_timetable_locked missing"
        assert "day_name" in data, "day_name missing"
        print(f"PASS: Today schedule returned - {len(data.get('today_schedule', []))} classes, locked: {data.get('is_timetable_locked')}")
    
    def test_lecturer_current_class(self, lecturer_token):
        """Test lecturer can get current class"""
        response = requests.get(
            f"{BASE_URL}/api/lecturer/current-class",
            headers={"Authorization": f"Bearer {lecturer_token}"}
        )
        assert response.status_code == 200, f"Current class failed: {response.status_code}"
        
        data = response.json()
        # current_class can be null if no class is currently scheduled
        print(f"PASS: Current class endpoint works - current_class: {data.get('current_class')}")
    
    def test_get_subjects_for_branch_year(self, lecturer_token):
        """Test getting subjects for a branch and year"""
        response = requests.get(
            f"{BASE_URL}/api/subjects",
            params={"branch": "Computer", "year": 1},
            headers={"Authorization": f"Bearer {lecturer_token}"}
        )
        assert response.status_code == 200, f"Get subjects failed: {response.status_code}"
        
        subjects = response.json()
        print(f"PASS: Got {len(subjects)} subjects for Computer Year 1")
        return subjects
    
    def test_get_students_for_attendance(self, lecturer_token):
        """Test getting students for attendance marking"""
        # First get subjects
        subjects_response = requests.get(
            f"{BASE_URL}/api/subjects",
            params={"branch": "Computer", "year": 1},
            headers={"Authorization": f"Bearer {lecturer_token}"}
        )
        
        if subjects_response.status_code != 200 or not subjects_response.json():
            pytest.skip("No subjects found for Computer Year 1")
        
        subjects = subjects_response.json()
        subject_id = subjects[0]["id"]
        
        # Get students for attendance
        today = datetime.now().strftime("%Y-%m-%d")
        response = requests.get(
            f"{BASE_URL}/api/attendance/students",
            params={
                "branch": "Computer",
                "year": 1,
                "division": "A",
                "subject_id": subject_id,
                "date": today,
                "slot_number": 1
            },
            headers={"Authorization": f"Bearer {lecturer_token}"}
        )
        assert response.status_code == 200, f"Get students failed: {response.status_code} - {response.text}"
        
        data = response.json()
        students = data.get("students", data) if isinstance(data, dict) else data
        print(f"PASS: Got {len(students)} students for attendance")
        
        # Verify student data structure for grid view
        if students:
            student = students[0]
            assert "id" in student, "Student missing id"
            assert "name" in student, "Student missing name"
            # roll_number may be optional
            print(f"PASS: Student data structure valid - has id, name, roll_number: {'roll_number' in student}")


class TestJWTConfiguration:
    """Test JWT configuration for 30-day expiry"""
    
    def test_config_has_30_day_expiry(self):
        """Verify config.py has 30-day token expiry"""
        # This is a code review test - we already verified in the file view
        # ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 30  # 30 days
        expected_minutes = 60 * 24 * 30  # 43200 minutes
        
        # Read config.py to verify
        config_path = "/app/backend/config.py"
        try:
            with open(config_path, 'r') as f:
                content = f.read()
                assert "ACCESS_TOKEN_EXPIRE_MINUTES" in content
                assert "60 * 24 * 30" in content or "43200" in content
                print(f"PASS: config.py has 30-day token expiry (60 * 24 * 30 = {expected_minutes} minutes)")
        except FileNotFoundError:
            pytest.skip("config.py not found - running in different environment")


class TestAuthContextPersistence:
    """Test AuthContext localStorage persistence"""
    
    def test_auth_context_uses_correct_keys(self):
        """Verify AuthContext.js uses sgi_token and sgi_user keys"""
        auth_context_path = "/app/frontend/src/context/AuthContext.js"
        try:
            with open(auth_context_path, 'r') as f:
                content = f.read()
                assert "sgi_token" in content, "sgi_token key not found in AuthContext"
                assert "sgi_user" in content, "sgi_user key not found in AuthContext"
                assert "localStorage.setItem('sgi_token'" in content, "Token not being saved to localStorage"
                assert "localStorage.setItem('sgi_user'" in content, "User not being saved to localStorage"
                print("PASS: AuthContext uses sgi_token and sgi_user localStorage keys")
        except FileNotFoundError:
            pytest.skip("AuthContext.js not found - running in different environment")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
