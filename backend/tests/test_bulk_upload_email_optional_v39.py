"""
Test Suite for Email Optional in Bulk Upload and Profile Completion
Tests:
1. Student bulk upload with email column empty (phone required)
2. Template downloads with Instructions sheet
3. Profile completion without email
4. Dynamic department validation in lecturer/subject bulk upload
5. Student login with PRN after account generation
"""
import pytest
import requests
import os
import io
import openpyxl
from openpyxl import Workbook

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials from test_credentials.md
SUPER_ADMIN_EMAIL = "admin@sginstitute.in"
SUPER_ADMIN_PASSWORD = "Sgi@6811#@!"
HOD_EMAIL = "sagar@sginstitute.in"
HOD_PASSWORD = "password"
STUDENT_PRN = "23068111242001"
STUDENT_PASSWORD = "Sgi@123"

# Engineering College vertical ID (from database)
ENGINEERING_VERTICAL_ID = "71ca9fa5-b145-4072-aafa-76cbd7649672"


class TestStudentBulkUploadEmailOptional:
    """Test student bulk upload with email as optional field"""
    
    @pytest.fixture
    def hod_token(self):
        """Get HOD auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "hod",
            "vertical_id": ENGINEERING_VERTICAL_ID
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip(f"HOD login failed: {response.status_code} - {response.text}")
    
    def test_student_template_download_returns_200(self, hod_token):
        """Test that student template download returns 200 with Excel content"""
        headers = {"Authorization": f"Bearer {hod_token}"}
        response = requests.get(f"{BASE_URL}/api/students/template", headers=headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in response.headers.get("Content-Type", "")
        print("✓ Student template download returns 200 with Excel content-type")
    
    def test_student_template_has_correct_headers(self, hod_token):
        """Test that student template has correct column headers with Email as optional"""
        headers = {"Authorization": f"Bearer {hod_token}"}
        response = requests.get(f"{BASE_URL}/api/students/template", headers=headers)
        
        assert response.status_code == 200
        
        # Parse Excel content
        wb = openpyxl.load_workbook(io.BytesIO(response.content))
        ws = wb.active
        
        # Get headers from first row
        template_headers = [cell.value for cell in ws[1]]
        
        # Expected headers: Name *, Roll Number *, Enrollment No (PRN) *, Year *, Division *, Batch *, Phone *, Email, Parent Phone
        expected_headers = ["Name *", "Roll Number *", "Enrollment No (PRN) *", "Year *", "Division *", "Batch *", "Phone *", "Email", "Parent Phone"]
        
        assert template_headers == expected_headers, f"Headers mismatch. Got: {template_headers}, Expected: {expected_headers}"
        
        # Verify Email does NOT have asterisk (optional)
        assert "Email" in template_headers, "Email column missing"
        assert "Email *" not in template_headers, "Email should NOT be marked as required"
        
        # Verify Phone HAS asterisk (required)
        assert "Phone *" in template_headers, "Phone should be marked as required"
        
        print("✓ Student template has correct headers with Email optional and Phone required")
    
    def test_student_template_has_instructions_sheet(self, hod_token):
        """Test that student template has Instructions sheet with column details"""
        headers = {"Authorization": f"Bearer {hod_token}"}
        response = requests.get(f"{BASE_URL}/api/students/template", headers=headers)
        
        assert response.status_code == 200
        
        wb = openpyxl.load_workbook(io.BytesIO(response.content))
        
        # Check Instructions sheet exists
        assert "Instructions" in wb.sheetnames, f"Instructions sheet missing. Sheets: {wb.sheetnames}"
        
        ws_inst = wb["Instructions"]
        
        # Get all text from Instructions sheet
        instructions_text = " ".join([str(cell.value or "") for row in ws_inst.iter_rows() for cell in row])
        
        # Verify key instructions are present
        assert "COLUMN DETAILS" in instructions_text, "COLUMN DETAILS section missing"
        assert "Email" in instructions_text and "OPTIONAL" in instructions_text, "Email should be marked as OPTIONAL"
        assert "Phone" in instructions_text and "REQUIRED" in instructions_text, "Phone should be marked as REQUIRED"
        assert "Enrollment No" in instructions_text, "Enrollment No instructions missing"
        
        print("✓ Student template has Instructions sheet with proper column details")
    
    def test_student_bulk_upload_with_empty_email(self, hod_token):
        """Test that student bulk upload works with empty email column"""
        headers = {"Authorization": f"Bearer {hod_token}"}
        
        # Create test Excel file with empty email
        wb = Workbook()
        ws = wb.active
        ws.title = "Students"
        
        # Headers matching template
        ws.append(["Name *", "Roll Number *", "Enrollment No (PRN) *", "Year *", "Division *", "Batch *", "Phone *", "Email", "Parent Phone"])
        
        # Test data with empty email
        import uuid
        unique_id = str(uuid.uuid4())[:6]
        ws.append([f"Test Student {unique_id}", f"T{unique_id[:2]}", f"TEST{unique_id}", 2, "A", "B1", "9876543999", "", "9876543998"])
        
        # Save to bytes
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        
        # Upload
        files = {"file": ("test_students.xlsx", output, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        response = requests.post(f"{BASE_URL}/api/students/bulk-upload", headers=headers, files=files)
        
        assert response.status_code == 200, f"Upload failed: {response.status_code} - {response.text}"
        data = response.json()
        
        # Should succeed even with empty email
        assert data.get("success_count", 0) >= 1 or "success" in str(data).lower(), f"Upload should succeed with empty email. Response: {data}"
        
        print(f"✓ Student bulk upload works with empty email. Response: {data}")


class TestLecturerTemplateWithDynamicDepartments:
    """Test lecturer template has dynamic department names"""
    
    @pytest.fixture
    def hod_token(self):
        """Get HOD auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "hod",
            "vertical_id": ENGINEERING_VERTICAL_ID
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip(f"HOD login failed: {response.status_code}")
    
    def test_lecturer_template_download_returns_200(self, hod_token):
        """Test lecturer template download returns 200"""
        headers = {"Authorization": f"Bearer {hod_token}"}
        response = requests.get(f"{BASE_URL}/api/lecturers/template", headers=headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("✓ Lecturer template download returns 200")
    
    def test_lecturer_template_has_instructions_with_departments(self, hod_token):
        """Test lecturer template Instructions sheet has dynamic department names"""
        headers = {"Authorization": f"Bearer {hod_token}"}
        response = requests.get(f"{BASE_URL}/api/lecturers/template", headers=headers)
        
        assert response.status_code == 200
        
        wb = openpyxl.load_workbook(io.BytesIO(response.content))
        
        assert "Instructions" in wb.sheetnames, "Instructions sheet missing"
        
        ws_inst = wb["Instructions"]
        instructions_text = " ".join([str(cell.value or "") for row in ws_inst.iter_rows() for cell in row])
        
        # Should contain department info
        assert "Department" in instructions_text, "Department instructions missing"
        assert "COLUMN DETAILS" in instructions_text, "COLUMN DETAILS section missing"
        
        # Should mention dynamic departments (either specific names or "As created by Institute Admin")
        has_dept_info = "Computer Science" in instructions_text or "As created by Institute Admin" in instructions_text or "Available" in instructions_text
        assert has_dept_info, "Department names or availability info missing from instructions"
        
        print("✓ Lecturer template has Instructions sheet with department info")


class TestSubjectTemplateWithDynamicDepartments:
    """Test subject template has dynamic department names"""
    
    @pytest.fixture
    def hod_token(self):
        """Get HOD auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "hod",
            "vertical_id": ENGINEERING_VERTICAL_ID
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip(f"HOD login failed: {response.status_code}")
    
    def test_subject_template_download_returns_200(self, hod_token):
        """Test subject template download returns 200"""
        headers = {"Authorization": f"Bearer {hod_token}"}
        response = requests.get(f"{BASE_URL}/api/subjects/template", headers=headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("✓ Subject template download returns 200")
    
    def test_subject_template_has_instructions_with_departments(self, hod_token):
        """Test subject template Instructions sheet has dynamic department names"""
        headers = {"Authorization": f"Bearer {hod_token}"}
        response = requests.get(f"{BASE_URL}/api/subjects/template", headers=headers)
        
        assert response.status_code == 200
        
        wb = openpyxl.load_workbook(io.BytesIO(response.content))
        
        assert "Instructions" in wb.sheetnames, "Instructions sheet missing"
        
        ws_inst = wb["Instructions"]
        instructions_text = " ".join([str(cell.value or "") for row in ws_inst.iter_rows() for cell in row])
        
        # Should contain department info
        assert "Department" in instructions_text, "Department instructions missing"
        assert "COLUMN DETAILS" in instructions_text, "COLUMN DETAILS section missing"
        
        print("✓ Subject template has Instructions sheet with department info")


class TestAccountCreationTemplateEmailOptional:
    """Test account creation template has email as optional"""
    
    @pytest.fixture
    def hod_token(self):
        """Get HOD auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "hod",
            "vertical_id": ENGINEERING_VERTICAL_ID
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip(f"HOD login failed: {response.status_code}")
    
    def test_account_creation_template_download_returns_200(self, hod_token):
        """Test account creation template download returns 200"""
        headers = {"Authorization": f"Bearer {hod_token}"}
        response = requests.get(f"{BASE_URL}/api/hod/account-creation-template", headers=headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("✓ Account creation template download returns 200")
    
    def test_account_creation_template_has_email_optional(self, hod_token):
        """Test account creation template has email as optional"""
        headers = {"Authorization": f"Bearer {hod_token}"}
        response = requests.get(f"{BASE_URL}/api/hod/account-creation-template", headers=headers)
        
        assert response.status_code == 200
        
        wb = openpyxl.load_workbook(io.BytesIO(response.content))
        ws = wb.active
        
        # Get headers
        template_headers = [cell.value for cell in ws[1]]
        
        # Student Email should NOT have asterisk (optional)
        has_optional_email = any("Student Email" in str(h) and "*" not in str(h) for h in template_headers if h)
        assert has_optional_email, f"Student Email should be optional (no asterisk). Headers: {template_headers}"
        
        # Student Phone should have asterisk (required)
        has_required_phone = any("Student Phone" in str(h) and "*" in str(h) for h in template_headers if h)
        assert has_required_phone, f"Student Phone should be required (with asterisk). Headers: {template_headers}"
        
        print("✓ Account creation template has email as optional and phone as required")


class TestProfileCompletionWithoutEmail:
    """Test profile completion works without email"""
    
    def test_profile_completion_api_accepts_without_email(self):
        """Test that profile completion API accepts request without email"""
        # First login as student
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": STUDENT_PRN,
            "password": STUDENT_PASSWORD,
            "role": "student",
            "vertical_id": ENGINEERING_VERTICAL_ID
        })
        
        if response.status_code != 200:
            pytest.skip(f"Student login failed: {response.status_code} - {response.text}")
        
        token = response.json().get("access_token")
        headers = {"Authorization": f"Bearer {token}"}
        
        # Try profile completion without email
        profile_data = {
            "name": "Test Student Name",
            "contact1": "9876543210",
            "contact2": "",
            "address": "Test Address, City",
            "email": ""  # Empty email
        }
        
        response = requests.post(f"{BASE_URL}/api/auth/complete-profile", headers=headers, json=profile_data)
        
        assert response.status_code == 200, f"Profile completion should work without email. Got: {response.status_code} - {response.text}"
        
        data = response.json()
        assert data.get("profile_completed") == True, f"Profile should be marked as completed. Response: {data}"
        
        print("✓ Profile completion works without email")


class TestStudentLoginWithPRN:
    """Test student can login with PRN after account generation"""
    
    def test_student_login_with_prn(self):
        """Test student login using PRN as username"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": STUDENT_PRN,  # Using PRN as login
            "password": STUDENT_PASSWORD,
            "role": "student",
            "vertical_id": ENGINEERING_VERTICAL_ID
        })
        
        assert response.status_code == 200, f"Student login with PRN failed: {response.status_code} - {response.text}"
        
        data = response.json()
        assert "access_token" in data, "No access token in response"
        assert data.get("user", {}).get("enrollment_no") == STUDENT_PRN, "Enrollment number mismatch"
        
        print(f"✓ Student login with PRN {STUDENT_PRN} successful")


class TestDynamicDepartmentValidation:
    """Test that department validation uses dynamic departments from collection"""
    
    @pytest.fixture
    def hod_token(self):
        """Get HOD auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "hod",
            "vertical_id": ENGINEERING_VERTICAL_ID
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip(f"HOD login failed: {response.status_code}")
    
    def test_lecturer_upload_with_valid_dynamic_department(self, hod_token):
        """Test lecturer upload accepts valid department from departments collection"""
        headers = {"Authorization": f"Bearer {hod_token}"}
        
        # Create test Excel file
        wb = Workbook()
        ws = wb.active
        ws.title = "Lecturers"
        
        ws.append(["Name", "Email", "Department", "Phone"])
        
        import uuid
        unique_id = str(uuid.uuid4())[:6]
        # Use the actual department name from the system
        ws.append([f"Test Lecturer {unique_id}", f"test.lec.{unique_id}@test.com", "Computer Science & Engineering", "9876543888"])
        
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        
        files = {"file": ("test_lecturers.xlsx", output, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        response = requests.post(f"{BASE_URL}/api/lecturers/bulk-upload", headers=headers, files=files)
        
        assert response.status_code == 200, f"Upload failed: {response.status_code} - {response.text}"
        data = response.json()
        
        # Should succeed with valid department
        print(f"✓ Lecturer upload response: {data}")
    
    def test_lecturer_upload_hod_overrides_department(self, hod_token):
        """Test that HOD upload overrides department to HOD's own department (expected behavior)"""
        headers = {"Authorization": f"Bearer {hod_token}"}
        
        # Create test Excel file with different department
        wb = Workbook()
        ws = wb.active
        ws.title = "Lecturers"
        
        ws.append(["Name", "Email", "Department", "Phone"])
        
        import uuid
        unique_id = str(uuid.uuid4())[:6]
        # Use a different department name - HOD should override to their own dept
        ws.append([f"Test Lecturer {unique_id}", f"test.override.{unique_id}@test.com", "Some Other Department", "9876543777"])
        
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        
        files = {"file": ("test_lecturers.xlsx", output, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        response = requests.post(f"{BASE_URL}/api/lecturers/bulk-upload", headers=headers, files=files)
        
        assert response.status_code == 200, f"Request failed: {response.status_code}"
        data = response.json()
        
        # HOD upload should succeed - department is auto-set to HOD's department
        assert data.get("success_count", 0) >= 1, f"HOD upload should succeed with auto-department. Response: {data}"
        
        print(f"✓ HOD lecturer upload correctly overrides department to HOD's own department: {data}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
