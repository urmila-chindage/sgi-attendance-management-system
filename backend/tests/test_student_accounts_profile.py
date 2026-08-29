"""
Test suite for Student Accounts and Profile Completion feature
- HOD generates accounts for students using PRN as username and Sgi@123 as default password
- Student/Parent login with PRN
- Profile completion flow
- HOD tracks profile completion status
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestStudentAccountsGeneration:
    """Test HOD generate-accounts endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as HOD before each test"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as HOD
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "sagar.chavan@sginstitute.in",
            "password": "password",
            "role": "hod"
        })
        assert response.status_code == 200, f"HOD login failed: {response.text}"
        token = response.json()["access_token"]
        self.session.headers.update({"Authorization": f"Bearer {token}"})
        self.hod_user = response.json()["user"]
    
    def test_generate_accounts_endpoint_exists(self):
        """Test POST /api/hod/generate-accounts endpoint exists and works"""
        response = self.session.post(f"{BASE_URL}/api/hod/generate-accounts", json={
            "year": 3,
            "division": "NA"
        })
        # Should return 200 (success) or already generated
        assert response.status_code == 200, f"Generate accounts failed: {response.text}"
        data = response.json()
        assert "message" in data
        assert "students_created" in data or "skipped" in data
        print(f"Generate accounts response: {data}")
    
    def test_generate_accounts_requires_year_division(self):
        """Test that year and division are required"""
        response = self.session.post(f"{BASE_URL}/api/hod/generate-accounts", json={})
        assert response.status_code == 400
        assert "Year and division are required" in response.json().get("detail", "")
    
    def test_accounts_status_endpoint(self):
        """Test GET /api/hod/accounts-status returns student list with account_created and profile_completed"""
        response = self.session.get(f"{BASE_URL}/api/hod/accounts-status", params={
            "year": 3,
            "division": "NA"
        })
        assert response.status_code == 200, f"Accounts status failed: {response.text}"
        data = response.json()
        assert isinstance(data, list)
        
        if len(data) > 0:
            student = data[0]
            assert "student_id" in student
            assert "name" in student
            assert "enrollment_no" in student
            assert "account_created" in student
            assert "profile_completed" in student
            print(f"Sample student status: {student}")


class TestStudentLoginWithPRN:
    """Test student login with PRN as username"""
    
    def test_student_login_with_prn(self):
        """Test POST /api/auth/login with PRN as email and Sgi@123 as password for student role"""
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        
        # PRN 23068111242003 has Sgi@123 password (generated via generate-accounts)
        response = session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "23068111242003",  # PRN number
            "password": "Sgi@123",
            "role": "student"
        })
        
        assert response.status_code == 200, f"Student PRN login failed: {response.text}"
        data = response.json()
        assert "access_token" in data
        assert "user" in data
        assert data["user"]["role"] == "student"
        assert "profile_completed" in data["user"]
        print(f"Student login successful: {data['user']['name']}, profile_completed: {data['user']['profile_completed']}")
    
    def test_student_login_with_wrong_password(self):
        """Test student login fails with wrong password"""
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        
        response = session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "23068111242003",
            "password": "wrongpassword",
            "role": "student"
        })
        
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"


class TestParentLoginWithStudentPRN:
    """Test parent login with student's PRN"""
    
    def test_parent_login_with_student_prn(self):
        """Test POST /api/auth/login with student PRN for parent role"""
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        
        # PRN 23068111242003 has Sgi@123 password (generated via generate-accounts)
        response = session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "23068111242003",  # Student's PRN
            "password": "Sgi@123",
            "role": "parent"
        })
        
        assert response.status_code == 200, f"Parent login with student PRN failed: {response.text}"
        data = response.json()
        assert "access_token" in data
        assert "user" in data
        assert data["user"]["role"] == "parent"
        assert "ward_id" in data["user"]
        print(f"Parent login successful: {data['user']['name']}, ward_id: {data['user']['ward_id']}")


class TestProfileCompletion:
    """Test profile completion flow"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as student before each test"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as student with PRN 23068111242003 (has Sgi@123 password)
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "23068111242003",
            "password": "Sgi@123",
            "role": "student"
        })
        assert response.status_code == 200, f"Student login failed: {response.text}"
        token = response.json()["access_token"]
        self.session.headers.update({"Authorization": f"Bearer {token}"})
        self.student_user = response.json()["user"]
    
    def test_complete_profile_endpoint(self):
        """Test POST /api/auth/complete-profile sets profile_completed=true"""
        response = self.session.post(f"{BASE_URL}/api/auth/complete-profile", json={
            "name": "Test Student Name",
            "contact1": "9876543210",
            "contact2": "9876543211",
            "address": "123 Test Street, Test City",
            "email": "teststudent@example.com"
        })
        
        assert response.status_code == 200, f"Complete profile failed: {response.text}"
        data = response.json()
        assert data.get("profile_completed") == True
        assert "message" in data
        print(f"Profile completion response: {data}")
    
    def test_complete_profile_requires_fields(self):
        """Test that required fields are validated"""
        response = self.session.post(f"{BASE_URL}/api/auth/complete-profile", json={
            "name": "Test",
            # Missing contact1, address, email
        })
        
        assert response.status_code == 400
        assert "required" in response.json().get("detail", "").lower()
    
    def test_get_me_returns_profile_completed(self):
        """Test GET /api/auth/me returns profile_completed field"""
        response = self.session.get(f"{BASE_URL}/api/auth/me")
        
        assert response.status_code == 200
        data = response.json()
        assert "profile_completed" in data
        print(f"Auth/me response: profile_completed={data['profile_completed']}")


class TestHODAccountsStatusTracking:
    """Test HOD can track which students completed their profile"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as HOD"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "sagar.chavan@sginstitute.in",
            "password": "password",
            "role": "hod"
        })
        assert response.status_code == 200
        token = response.json()["access_token"]
        self.session.headers.update({"Authorization": f"Bearer {token}"})
    
    def test_accounts_status_shows_profile_completion(self):
        """Test accounts-status endpoint shows profile_completed for each student"""
        response = self.session.get(f"{BASE_URL}/api/hod/accounts-status", params={
            "year": 3,
            "division": "NA"
        })
        
        assert response.status_code == 200
        data = response.json()
        
        # Find students with accounts created
        students_with_accounts = [s for s in data if s.get("account_created")]
        print(f"Total students: {len(data)}, with accounts: {len(students_with_accounts)}")
        
        if students_with_accounts:
            # Check that profile_completed field exists
            for student in students_with_accounts[:3]:  # Check first 3
                assert "profile_completed" in student
                assert "has_parent_account" in student
                print(f"  - {student['name']}: account_created={student['account_created']}, profile_completed={student['profile_completed']}")


class TestLoginPagePRNSupport:
    """Test that login accepts PRN (not just email) for student/parent"""
    
    def test_login_schema_accepts_string_email(self):
        """Test that UserLogin.email accepts string (not just EmailStr)"""
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        
        # PRN is a numeric string, not an email format
        response = session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "23068111242003",  # PRN - not email format
            "password": "Sgi@123",
            "role": "student"
        })
        
        # Should not fail with validation error for email format
        assert response.status_code != 422, "Login should accept PRN (non-email format)"
        # Should either succeed (200) or fail with invalid credentials (401)
        assert response.status_code in [200, 401], f"Unexpected status: {response.status_code}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
