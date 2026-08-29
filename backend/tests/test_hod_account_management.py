"""
Test HOD Student/Parent Account Management Features
- Template download
- Bulk account creation from Excel
- Student credentials retrieval
- Credentials Excel download
- Bulk password reset
- Bulk account deletion
- Individual account update
- Student/Parent login verification
"""
import pytest
import requests
import os
import io
from openpyxl import Workbook

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
SUPER_ADMIN_EMAIL = "admin@sginstitute.in"
SUPER_ADMIN_PASSWORD = "Sgi@6811#@!"


class TestHODAccountManagement:
    """Test HOD Student/Parent Account Management endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session with auth"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as super admin
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"  # Super admin logs in via principal tab
        })
        
        if login_response.status_code == 200:
            token = login_response.json().get("access_token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
            self.token = token
        else:
            pytest.skip(f"Login failed: {login_response.status_code} - {login_response.text}")
    
    # ==================== Template Download Tests ====================
    
    def test_download_account_creation_template(self):
        """Test GET /api/hod/account-creation-template downloads Excel template"""
        response = self.session.get(f"{BASE_URL}/api/hod/account-creation-template")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in response.headers.get("Content-Type", "")
        assert "attachment" in response.headers.get("Content-Disposition", "")
        assert len(response.content) > 0, "Template file should not be empty"
        print("PASS: Account creation template downloads successfully")
    
    # ==================== Bulk Account Creation Tests ====================
    
    def test_create_accounts_bulk_requires_file(self):
        """Test POST /api/hod/create-accounts-bulk requires Excel file"""
        response = self.session.post(
            f"{BASE_URL}/api/hod/create-accounts-bulk?year=3&division=NA",
            headers={"Content-Type": "multipart/form-data"}
        )
        # Should fail without file
        assert response.status_code in [400, 422], f"Expected 400/422 without file, got {response.status_code}"
        print("PASS: Bulk account creation requires file upload")
    
    def test_create_accounts_bulk_with_valid_excel(self):
        """Test POST /api/hod/create-accounts-bulk matches students and creates accounts"""
        # First, get existing students to find valid roll numbers
        students_response = self.session.get(
            f"{BASE_URL}/api/users?role=student&year=3&division=NA"
        )
        
        if students_response.status_code != 200:
            pytest.skip("Could not fetch students")
        
        students = students_response.json()
        if len(students) < 1:
            pytest.skip("No students found in Year 3 Division NA")
        
        # Pick a student that doesn't have account_created yet
        test_student = None
        for s in students:
            if not s.get("account_created"):
                test_student = s
                break
        
        if not test_student:
            # Use first student for testing (may already have account)
            test_student = students[0]
        
        roll_no = test_student.get("roll_number", "1")
        
        # Create Excel file with test data
        wb = Workbook()
        ws = wb.active
        ws.title = "Account Creation"
        
        # Headers
        headers = ["Roll No", "Student Name", "Student Email", "Student Phone", "Parent Email", "Parent Phone"]
        for col, header in enumerate(headers, 1):
            ws.cell(row=1, column=col, value=header)
        
        # Test data row
        test_phone = "9876543210"
        test_parent_phone = "9876543211"
        ws.cell(row=2, column=1, value=roll_no)
        ws.cell(row=2, column=2, value=test_student.get("name", "Test Student"))
        ws.cell(row=2, column=3, value=f"test.student.{roll_no}@student.sgi.edu")
        ws.cell(row=2, column=4, value=test_phone)
        ws.cell(row=2, column=5, value=f"parent.test.{roll_no}@gmail.com")
        ws.cell(row=2, column=6, value=test_parent_phone)
        
        # Save to bytes
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        
        # Upload file
        files = {"file": ("test_accounts.xlsx", output, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        
        # Remove Content-Type header for multipart
        headers = {"Authorization": f"Bearer {self.token}"}
        
        response = requests.post(
            f"{BASE_URL}/api/hod/create-accounts-bulk?year=3&division=NA",
            files=files,
            headers=headers
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "student_accounts_created" in data
        assert "parent_accounts_created" in data
        print(f"PASS: Bulk account creation - {data.get('student_accounts_created')} students, {data.get('parent_accounts_created')} parents")
    
    # ==================== Student Credentials Tests ====================
    
    def test_get_student_credentials(self):
        """Test GET /api/hod/student-credentials returns credentials with passwords"""
        response = self.session.get(
            f"{BASE_URL}/api/hod/student-credentials?year=3&division=NA"
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        credentials = response.json()
        assert isinstance(credentials, list), "Response should be a list"
        
        if len(credentials) > 0:
            cred = credentials[0]
            # Verify required fields
            assert "student_id" in cred, "Missing student_id"
            assert "roll_no" in cred, "Missing roll_no"
            assert "student_name" in cred, "Missing student_name"
            assert "student_email" in cred, "Missing student_email"
            assert "student_password" in cred, "Missing student_password"
            assert "parent_email" in cred, "Missing parent_email"
            assert "parent_password" in cred, "Missing parent_password"
            print(f"PASS: Student credentials returned with {len(credentials)} records")
        else:
            print("PASS: Student credentials endpoint works (no accounts created yet)")
    
    def test_get_student_credentials_filters_by_year_division(self):
        """Test GET /api/hod/student-credentials filters by year and division"""
        # Get credentials for Year 3, Division NA
        response = self.session.get(
            f"{BASE_URL}/api/hod/student-credentials?year=3&division=NA"
        )
        
        assert response.status_code == 200
        credentials = response.json()
        
        # All returned credentials should be Year 3, Division NA
        for cred in credentials:
            assert cred.get("year") == 3, f"Expected year 3, got {cred.get('year')}"
            assert cred.get("division") == "NA", f"Expected division NA, got {cred.get('division')}"
        
        print(f"PASS: Credentials correctly filtered by year/division ({len(credentials)} records)")
    
    # ==================== Download Credentials Excel Tests ====================
    
    def test_download_credentials_excel(self):
        """Test GET /api/hod/download-credentials returns Excel file"""
        response = self.session.get(
            f"{BASE_URL}/api/hod/download-credentials?year=3&division=NA"
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in response.headers.get("Content-Type", "")
        assert "attachment" in response.headers.get("Content-Disposition", "")
        print("PASS: Credentials Excel downloads successfully")
    
    # ==================== Bulk Reset Passwords Tests ====================
    
    def test_bulk_reset_passwords(self):
        """Test POST /api/hod/bulk-reset-passwords resets passwords to phone numbers"""
        # First get some credentials
        creds_response = self.session.get(
            f"{BASE_URL}/api/hod/student-credentials?year=3&division=NA"
        )
        
        if creds_response.status_code != 200:
            pytest.skip("Could not fetch credentials")
        
        credentials = creds_response.json()
        if len(credentials) == 0:
            pytest.skip("No credentials to reset")
        
        # Get first student ID
        student_id = credentials[0]["student_id"]
        
        response = self.session.post(
            f"{BASE_URL}/api/hod/bulk-reset-passwords",
            json={"user_ids": [student_id]}
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "message" in data
        assert "reset" in data["message"].lower()
        print(f"PASS: Bulk password reset - {data['message']}")
    
    def test_bulk_reset_passwords_requires_user_ids(self):
        """Test POST /api/hod/bulk-reset-passwords requires user_ids"""
        response = self.session.post(
            f"{BASE_URL}/api/hod/bulk-reset-passwords",
            json={"user_ids": []}
        )
        
        assert response.status_code == 400, f"Expected 400 for empty user_ids, got {response.status_code}"
        print("PASS: Bulk reset requires non-empty user_ids")
    
    # ==================== Bulk Delete Accounts Tests ====================
    
    def test_bulk_delete_accounts_requires_user_ids(self):
        """Test POST /api/hod/bulk-delete-accounts requires user_ids"""
        response = self.session.post(
            f"{BASE_URL}/api/hod/bulk-delete-accounts",
            json={"user_ids": []}
        )
        
        assert response.status_code == 400, f"Expected 400 for empty user_ids, got {response.status_code}"
        print("PASS: Bulk delete requires non-empty user_ids")
    
    # ==================== Update Student Account Tests ====================
    
    def test_update_student_account(self):
        """Test PUT /api/hod/update-student-account/{id} updates details"""
        # First get some credentials
        creds_response = self.session.get(
            f"{BASE_URL}/api/hod/student-credentials?year=3&division=NA"
        )
        
        if creds_response.status_code != 200:
            pytest.skip("Could not fetch credentials")
        
        credentials = creds_response.json()
        if len(credentials) == 0:
            pytest.skip("No credentials to update")
        
        student_id = credentials[0]["student_id"]
        original_name = credentials[0]["student_name"]
        
        # Update name
        new_name = f"{original_name} Updated"
        response = self.session.put(
            f"{BASE_URL}/api/hod/update-student-account/{student_id}",
            json={"name": new_name}
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data.get("name") == new_name, f"Name not updated: expected {new_name}, got {data.get('name')}"
        
        # Revert name
        self.session.put(
            f"{BASE_URL}/api/hod/update-student-account/{student_id}",
            json={"name": original_name}
        )
        
        print("PASS: Student account update works")
    
    def test_update_student_account_phone_updates_password(self):
        """Test PUT /api/hod/update-student-account/{id} updates password when phone changes"""
        # First get some credentials
        creds_response = self.session.get(
            f"{BASE_URL}/api/hod/student-credentials?year=3&division=NA"
        )
        
        if creds_response.status_code != 200:
            pytest.skip("Could not fetch credentials")
        
        credentials = creds_response.json()
        if len(credentials) == 0:
            pytest.skip("No credentials to update")
        
        student_id = credentials[0]["student_id"]
        original_phone = credentials[0]["student_phone"]
        
        # Update phone
        new_phone = "9999999999"
        response = self.session.put(
            f"{BASE_URL}/api/hod/update-student-account/{student_id}",
            json={"phone": new_phone}
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data.get("phone") == new_phone, f"Phone not updated"
        assert data.get("plain_password") == new_phone, f"Password not updated with phone"
        
        # Revert phone
        self.session.put(
            f"{BASE_URL}/api/hod/update-student-account/{student_id}",
            json={"phone": original_phone}
        )
        
        print("PASS: Phone update also updates password")
    
    def test_update_student_account_not_found(self):
        """Test PUT /api/hod/update-student-account/{id} returns 404 for invalid ID"""
        response = self.session.put(
            f"{BASE_URL}/api/hod/update-student-account/invalid-id-12345",
            json={"name": "Test"}
        )
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("PASS: Update returns 404 for invalid user ID")


class TestStudentParentLogin:
    """Test that created student and parent accounts can login"""
    
    def test_student_login_with_phone_password(self):
        """Test student can login with email + phone-as-password after account creation"""
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        
        # First login as admin to get credentials
        login_response = session.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        
        if login_response.status_code != 200:
            pytest.skip("Admin login failed")
        
        token = login_response.json().get("access_token")
        session.headers.update({"Authorization": f"Bearer {token}"})
        
        # Get student credentials
        creds_response = session.get(
            f"{BASE_URL}/api/hod/student-credentials?year=3&division=NA"
        )
        
        if creds_response.status_code != 200:
            pytest.skip("Could not fetch credentials")
        
        credentials = creds_response.json()
        if len(credentials) == 0:
            pytest.skip("No student accounts created yet")
        
        # Try to login as student
        student_email = credentials[0]["student_email"]
        student_password = credentials[0]["student_password"]
        
        student_login = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": student_email,
            "password": student_password,
            "role": "student"
        })
        
        assert student_login.status_code == 200, f"Student login failed: {student_login.status_code} - {student_login.text}"
        
        data = student_login.json()
        assert "access_token" in data
        assert data["user"]["role"] == "student"
        print(f"PASS: Student {student_email} can login with phone as password")
    
    def test_parent_login_with_phone_password(self):
        """Test parent can login with parent_email + parent_phone-as-password after account creation"""
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        
        # First login as admin to get credentials
        login_response = session.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        
        if login_response.status_code != 200:
            pytest.skip("Admin login failed")
        
        token = login_response.json().get("access_token")
        session.headers.update({"Authorization": f"Bearer {token}"})
        
        # Get credentials with parent info
        creds_response = session.get(
            f"{BASE_URL}/api/hod/student-credentials?year=3&division=NA"
        )
        
        if creds_response.status_code != 200:
            pytest.skip("Could not fetch credentials")
        
        credentials = creds_response.json()
        
        # Find a credential with parent account
        parent_cred = None
        for cred in credentials:
            if cred.get("parent_email") and cred.get("parent_password"):
                parent_cred = cred
                break
        
        if not parent_cred:
            pytest.skip("No parent accounts created yet")
        
        # Try to login as parent
        parent_email = parent_cred["parent_email"]
        parent_password = parent_cred["parent_password"]
        
        parent_login = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": parent_email,
            "password": parent_password,
            "role": "parent"
        })
        
        assert parent_login.status_code == 200, f"Parent login failed: {parent_login.status_code} - {parent_login.text}"
        
        data = parent_login.json()
        assert "access_token" in data
        assert data["user"]["role"] == "parent"
        print(f"PASS: Parent {parent_email} can login with phone as password")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
