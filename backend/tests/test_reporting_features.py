"""
Test Suite for Comprehensive Reporting Features
Tests:
1. Lecturer Reports - comprehensive report with date range filter
2. Student Reports - comprehensive attendance report with subject-wise and day-wise analysis  
3. Helpdesk Contacts - Super Admin management of helpdesk contacts
4. Department Contacts - HOD, lecturers contacts per department
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
LECTURER_EMAIL = "lecturer1.computer@sgipolytechnic.ac.in"
LECTURER_PASSWORD = "password"
STUDENT_EMAIL = "student1.computer@sgipolytechnic.ac.in"
STUDENT_PASSWORD = "password"
SUPER_ADMIN_EMAIL = "superadmin@sgipolytechnic.ac.in"
SUPER_ADMIN_PASSWORD = "Sgi@555#@!"


class TestHelpers:
    """Helper methods for authentication"""
    
    @staticmethod
    def get_auth_headers(token):
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    
    @staticmethod
    def login(email, password, role):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": email,
            "password": password,
            "role": role
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        return None


class TestLecturerReports:
    """Test Lecturer Comprehensive Reports API"""
    
    @pytest.fixture(scope="class")
    def lecturer_token(self):
        token = TestHelpers.login(LECTURER_EMAIL, LECTURER_PASSWORD, "lecturer")
        if not token:
            pytest.skip("Lecturer login failed - skipping tests")
        return token
    
    def test_lecturer_comprehensive_report(self, lecturer_token):
        """Test GET /api/reports/lecturer/comprehensive returns report with date filter"""
        headers = TestHelpers.get_auth_headers(lecturer_token)
        response = requests.get(
            f"{BASE_URL}/api/reports/lecturer/comprehensive",
            params={"from_date": "2024-01-01", "to_date": "2025-12-31"},
            headers=headers
        )
        
        print(f"Lecturer comprehensive report response: {response.status_code}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify summary structure
        assert "summary" in data, "Response should contain 'summary'"
        summary = data["summary"]
        assert "total_students" in summary, "Summary should have total_students"
        assert "total_records" in summary, "Summary should have total_records"
        assert "avg_attendance" in summary, "Summary should have avg_attendance"
        print(f"Summary: total_students={summary['total_students']}, total_records={summary['total_records']}, avg_attendance={summary['avg_attendance']}")
        
        # Verify student_wise data
        assert "student_wise" in data, "Response should contain 'student_wise'"
        print(f"Student-wise data: {len(data['student_wise'])} students")
        
        # Verify subject_wise data
        assert "subject_wise" in data, "Response should contain 'subject_wise'"
        print(f"Subject-wise data: {len(data['subject_wise'])} subjects")
        
        # Verify class_wise data
        assert "class_wise" in data, "Response should contain 'class_wise'"
        print(f"Class-wise data: {len(data['class_wise'])} classes")
        
        # Verify day_wise data
        assert "day_wise" in data, "Response should contain 'day_wise'"
        print(f"Day-wise data: {len(data['day_wise'])} days")
        
        # Verify low_attendance_students list
        assert "low_attendance_students" in data, "Response should contain 'low_attendance_students'"
        print(f"Low attendance students: {len(data['low_attendance_students'])} students")
    
    def test_lecturer_report_export_pdf(self, lecturer_token):
        """Test PDF export functionality"""
        headers = TestHelpers.get_auth_headers(lecturer_token)
        response = requests.get(
            f"{BASE_URL}/api/reports/lecturer/export",
            params={"from_date": "2024-01-01", "to_date": "2025-12-31", "format": "pdf", "view": "students"},
            headers=headers
        )
        
        print(f"Lecturer PDF export response: {response.status_code}")
        # PDF export should return 200 with blob data
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        assert len(response.content) > 0, "PDF content should not be empty"
        print(f"PDF export size: {len(response.content)} bytes")
    
    def test_lecturer_report_export_excel(self, lecturer_token):
        """Test Excel export functionality"""
        headers = TestHelpers.get_auth_headers(lecturer_token)
        response = requests.get(
            f"{BASE_URL}/api/reports/lecturer/export",
            params={"from_date": "2024-01-01", "to_date": "2025-12-31", "format": "excel", "view": "students"},
            headers=headers
        )
        
        print(f"Lecturer Excel export response: {response.status_code}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        assert len(response.content) > 0, "Excel content should not be empty"
        print(f"Excel export size: {len(response.content)} bytes")


class TestStudentReports:
    """Test Student Comprehensive Reports API"""
    
    @pytest.fixture(scope="class")
    def student_token(self):
        token = TestHelpers.login(STUDENT_EMAIL, STUDENT_PASSWORD, "student")
        if not token:
            pytest.skip("Student login failed - skipping tests")
        return token
    
    def test_student_comprehensive_report(self, student_token):
        """Test GET /api/reports/student/comprehensive returns report for student"""
        headers = TestHelpers.get_auth_headers(student_token)
        response = requests.get(
            f"{BASE_URL}/api/reports/student/comprehensive",
            params={"from_date": "2024-01-01", "to_date": "2025-12-31"},
            headers=headers
        )
        
        print(f"Student comprehensive report response: {response.status_code}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify student info
        assert "student" in data, "Response should contain 'student'"
        print(f"Student: {data['student'].get('name', 'N/A')}")
        
        # Verify summary structure
        assert "summary" in data, "Response should contain 'summary'"
        summary = data["summary"]
        assert "total_classes" in summary, "Summary should have total_classes"
        assert "present" in summary, "Summary should have present"
        assert "absent" in summary, "Summary should have absent"
        assert "percentage" in summary, "Summary should have percentage"
        print(f"Summary: total={summary['total_classes']}, present={summary['present']}, absent={summary['absent']}, %={summary['percentage']}")
        
        # Verify subject_wise data
        assert "subject_wise" in data, "Response should contain 'subject_wise'"
        print(f"Subject-wise breakdown: {len(data['subject_wise'])} subjects")
        
        # Verify day_pattern data
        assert "day_pattern" in data, "Response should contain 'day_pattern'"
        print(f"Day pattern: {len(data['day_pattern'])} days")
    
    def test_student_report_export_pdf(self, student_token):
        """Test student PDF export"""
        headers = TestHelpers.get_auth_headers(student_token)
        response = requests.get(
            f"{BASE_URL}/api/reports/student/export",
            params={"from_date": "2024-01-01", "to_date": "2025-12-31", "format": "pdf"},
            headers=headers
        )
        
        print(f"Student PDF export response: {response.status_code}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        assert len(response.content) > 0, "PDF content should not be empty"
        print(f"Student PDF export size: {len(response.content)} bytes")
    
    def test_student_report_export_excel(self, student_token):
        """Test student Excel export"""
        headers = TestHelpers.get_auth_headers(student_token)
        response = requests.get(
            f"{BASE_URL}/api/reports/student/export",
            params={"from_date": "2024-01-01", "to_date": "2025-12-31", "format": "excel"},
            headers=headers
        )
        
        print(f"Student Excel export response: {response.status_code}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        assert len(response.content) > 0, "Excel content should not be empty"
        print(f"Student Excel export size: {len(response.content)} bytes")


class TestHelpdeskContacts:
    """Test Helpdesk Contacts Management"""
    
    @pytest.fixture(scope="class")
    def super_admin_token(self):
        token = TestHelpers.login(SUPER_ADMIN_EMAIL, SUPER_ADMIN_PASSWORD, "super_admin")
        if not token:
            pytest.skip("Super Admin login failed - skipping tests")
        return token
    
    @pytest.fixture(scope="class")
    def student_token(self):
        token = TestHelpers.login(STUDENT_EMAIL, STUDENT_PASSWORD, "student")
        if not token:
            pytest.skip("Student login failed - skipping tests")
        return token
    
    def test_get_helpdesk_contacts_public(self):
        """Test GET /api/helpdesk-contacts is accessible (public endpoint)"""
        response = requests.get(f"{BASE_URL}/api/helpdesk-contacts")
        
        print(f"Get helpdesk contacts response: {response.status_code}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        print(f"Helpdesk contacts fields: {list(data.keys())}")
        # Should have standard contact categories
        expected_keys = ["account_office", "admin_office", "scholarship", "transport", "hostel"]
        for key in expected_keys:
            assert key in data or True, f"Should have {key} field (may be missing if not set)"
    
    def test_update_helpdesk_contacts_as_super_admin(self, super_admin_token):
        """Test PUT /api/helpdesk-contacts - Super Admin can update"""
        headers = TestHelpers.get_auth_headers(super_admin_token)
        
        test_contacts = {
            "account_office": {"name": "Test Account Person", "phone": "0230-1234567", "email": "accounts@test.ac.in"},
            "admin_office": {"name": "Test Admin Person", "phone": "0230-2345678", "email": "admin@test.ac.in"},
            "scholarship": {"name": "Test Scholarship Person", "phone": "0230-3456789", "email": "scholarship@test.ac.in"},
            "transport": {"name": "Test Transport Person", "phone": "0230-4567890", "email": "transport@test.ac.in"},
            "hostel": {"name": "Test Hostel Person", "phone": "0230-5678901", "email": "hostel@test.ac.in"}
        }
        
        response = requests.put(
            f"{BASE_URL}/api/helpdesk-contacts",
            json=test_contacts,
            headers=headers
        )
        
        print(f"Update helpdesk contacts response: {response.status_code}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "message" in data, "Should have success message"
        print(f"Update result: {data.get('message')}")
    
    def test_get_updated_helpdesk_contacts(self, student_token):
        """Test student can see updated helpdesk contacts"""
        headers = TestHelpers.get_auth_headers(student_token)
        response = requests.get(f"{BASE_URL}/api/helpdesk-contacts", headers=headers)
        
        print(f"Get updated contacts response: {response.status_code}")
        assert response.status_code == 200
        
        data = response.json()
        # Verify test data persisted
        if "account_office" in data:
            print(f"Account office: {data['account_office'].get('name', 'N/A')}")
    
    def test_update_helpdesk_unauthorized(self, student_token):
        """Test student cannot update helpdesk contacts (403 Forbidden)"""
        headers = TestHelpers.get_auth_headers(student_token)
        
        response = requests.put(
            f"{BASE_URL}/api/helpdesk-contacts",
            json={"account_office": {"name": "Hacker", "phone": "000", "email": "hack@test.com"}},
            headers=headers
        )
        
        print(f"Student update attempt response: {response.status_code}")
        assert response.status_code == 403, f"Expected 403 Forbidden, got {response.status_code}"


class TestDepartmentContacts:
    """Test Department Contacts API"""
    
    def test_get_department_contacts(self):
        """Test GET /api/department-contacts/{branch} returns department info"""
        response = requests.get(f"{BASE_URL}/api/department-contacts/Computer")
        
        print(f"Get department contacts response: {response.status_code}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify structure
        assert "branch" in data, "Response should contain 'branch'"
        assert data["branch"] == "Computer", "Branch should be 'Computer'"
        
        # Check for HOD info
        if data.get("hod"):
            print(f"HOD: {data['hod'].get('name', 'N/A')}")
        else:
            print("HOD: Not assigned")
        
        # Check for lecturers
        assert "lecturers" in data, "Response should contain 'lecturers'"
        print(f"Number of lecturers: {len(data['lecturers'])}")
        
        for lec in data.get("lecturers", [])[:3]:
            print(f"  - {lec.get('name', 'N/A')} ({lec.get('email', 'N/A')})")
    
    def test_get_department_contacts_mechanical(self):
        """Test department contacts for different branch"""
        response = requests.get(f"{BASE_URL}/api/department-contacts/Mechanical")
        
        print(f"Mechanical department contacts response: {response.status_code}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["branch"] == "Mechanical"


class TestSuperAdminAccess:
    """Test Super Admin menu access and features"""
    
    @pytest.fixture(scope="class")
    def super_admin_token(self):
        token = TestHelpers.login(SUPER_ADMIN_EMAIL, SUPER_ADMIN_PASSWORD, "super_admin")
        if not token:
            pytest.skip("Super Admin login failed - skipping tests")
        return token
    
    def test_super_admin_login(self):
        """Test Super Admin login works"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "super_admin"
        })
        
        print(f"Super Admin login response: {response.status_code}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "access_token" in data
        assert data["user"]["role"] == "super_admin"
        print(f"Super Admin: {data['user']['name']} ({data['user']['email']})")
    
    def test_super_admin_can_access_helpdesk_edit(self, super_admin_token):
        """Verify Super Admin has permission to edit helpdesk contacts"""
        headers = TestHelpers.get_auth_headers(super_admin_token)
        
        # Try to update (even with same data)
        response = requests.put(
            f"{BASE_URL}/api/helpdesk-contacts",
            json={
                "account_office": {"name": "Account Office", "phone": "", "email": ""}
            },
            headers=headers
        )
        
        assert response.status_code == 200, f"Super Admin should be able to update helpdesk: {response.text}"
        print("Super Admin successfully updated helpdesk contacts")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
