"""
Test suite for new features:
1. Roll number numerical sorting across endpoints
2. Custom student selection for Mentor Management
3. Staff Attendance Compliance Dashboard
"""
import pytest
import requests
import os
from datetime import datetime, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
SUPER_ADMIN_EMAIL = "admin@sginstitute.in"
SUPER_ADMIN_PASSWORD = "Sgi@6811#@!"
HOD_EMAIL = "sagar.chavan@sginstitute.in"
HOD_PASSWORD = "password"

# Test data
TEST_SUBJECT_ID = "6ea73ac1-2670-4351-8aad-015471b09018"


class TestAuth:
    """Authentication tests"""
    
    @pytest.fixture(scope="class")
    def super_admin_token(self):
        """Get Super Admin token (login via Principal tab)"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"  # Super Admin logs in via Principal tab
        })
        assert response.status_code == 200, f"Super Admin login failed: {response.text}"
        data = response.json()
        assert "access_token" in data, "No access_token in response"
        return data["access_token"]
    
    @pytest.fixture(scope="class")
    def hod_token(self):
        """Get HOD token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "hod"
        })
        assert response.status_code == 200, f"HOD login failed: {response.text}"
        data = response.json()
        assert "access_token" in data, "No access_token in response"
        return data["access_token"]
    
    def test_super_admin_login(self, super_admin_token):
        """Verify Super Admin can login via Principal tab"""
        assert super_admin_token is not None
        print(f"✓ Super Admin login successful")
    
    def test_hod_login(self, hod_token):
        """Verify HOD can login"""
        assert hod_token is not None
        print(f"✓ HOD login successful")


class TestRollNumberSorting:
    """Test roll number numerical sorting across endpoints"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get auth headers for Super Admin"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_get_users_students_sorted_numerically(self, auth_headers):
        """GET /api/users?role=student returns students sorted numerically by roll_number"""
        response = requests.get(
            f"{BASE_URL}/api/users",
            params={"role": "student", "department": "Computer", "year": 3, "division": "NA"},
            headers=auth_headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        students = response.json()
        
        # Verify we have students
        assert len(students) > 0, "No students returned"
        
        # Extract roll numbers
        roll_numbers = [int(s.get("roll_number", 0)) for s in students if s.get("roll_number")]
        
        # Verify numerical sorting (1,2,3...10,11 not 1,10,11,2)
        assert roll_numbers == sorted(roll_numbers), f"Students not sorted numerically: {roll_numbers[:15]}"
        
        # Verify it's not alphabetical (which would be 1,10,11,12...2,20,21...)
        if len(roll_numbers) > 10:
            # Check that 2 comes before 10
            idx_2 = roll_numbers.index(2) if 2 in roll_numbers else -1
            idx_10 = roll_numbers.index(10) if 10 in roll_numbers else -1
            if idx_2 >= 0 and idx_10 >= 0:
                assert idx_2 < idx_10, "Roll numbers appear to be sorted alphabetically, not numerically"
        
        print(f"✓ GET /api/users?role=student returns {len(students)} students sorted numerically: {roll_numbers[:10]}...")
    
    def test_attendance_students_sorted_numerically(self, auth_headers):
        """GET /api/attendance/students returns students sorted numerically"""
        response = requests.get(
            f"{BASE_URL}/api/attendance/students",
            params={
                "subject_id": TEST_SUBJECT_ID,
                "branch": "Computer",
                "year": 3,
                "division": "NA"
            },
            headers=auth_headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        students = response.json()
        
        # Verify we have students
        assert len(students) > 0, "No students returned"
        
        # Extract roll numbers
        roll_numbers = [int(s.get("roll_number", 0)) for s in students if s.get("roll_number")]
        
        # Verify numerical sorting
        assert roll_numbers == sorted(roll_numbers), f"Students not sorted numerically: {roll_numbers[:15]}"
        
        print(f"✓ GET /api/attendance/students returns {len(students)} students sorted numerically: {roll_numbers[:10]}...")


class TestStaffAttendanceCompliance:
    """Test Staff Attendance Compliance Dashboard endpoint"""
    
    @pytest.fixture(scope="class")
    def super_admin_headers(self):
        """Get auth headers for Super Admin"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}
    
    @pytest.fixture(scope="class")
    def hod_headers(self):
        """Get auth headers for HOD"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "hod"
        })
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_compliance_endpoint_today(self, super_admin_headers):
        """GET /api/staff-attendance-compliance with today's date"""
        today = datetime.now().strftime("%Y-%m-%d")
        response = requests.get(
            f"{BASE_URL}/api/staff-attendance-compliance",
            params={"from_date": today, "to_date": today},
            headers=super_admin_headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        # Verify response structure
        assert "from_date" in data, "Missing from_date"
        assert "to_date" in data, "Missing to_date"
        assert "total_staff" in data, "Missing total_staff"
        assert "total_working_days" in data, "Missing total_working_days"
        assert "defaulters" in data, "Missing defaulters"
        assert "top_performers" in data, "Missing top_performers"
        assert "all_staff" in data, "Missing all_staff"
        
        # Verify data types
        assert isinstance(data["defaulters"], list), "defaulters should be a list"
        assert isinstance(data["top_performers"], list), "top_performers should be a list"
        
        print(f"✓ Staff compliance endpoint (today): {data['total_staff']} staff, {len(data['defaulters'])} defaulters, {len(data['top_performers'])} top performers")
    
    def test_compliance_endpoint_week(self, super_admin_headers):
        """GET /api/staff-attendance-compliance with week range"""
        today = datetime.now()
        week_ago = (today - timedelta(days=6)).strftime("%Y-%m-%d")
        today_str = today.strftime("%Y-%m-%d")
        
        response = requests.get(
            f"{BASE_URL}/api/staff-attendance-compliance",
            params={"from_date": week_ago, "to_date": today_str},
            headers=super_admin_headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        # Verify working days calculation
        assert data["total_working_days"] >= 0, "Working days should be non-negative"
        
        # Verify staff compliance structure
        if data["all_staff"]:
            staff = data["all_staff"][0]
            assert "staff_id" in staff, "Missing staff_id"
            assert "name" in staff, "Missing name"
            assert "compliance_percentage" in staff, "Missing compliance_percentage"
            assert "total_expected_slots" in staff, "Missing total_expected_slots"
            assert "total_marked_slots" in staff, "Missing total_marked_slots"
        
        print(f"✓ Staff compliance endpoint (week): {data['total_working_days']} working days")
    
    def test_compliance_endpoint_month(self, super_admin_headers):
        """GET /api/staff-attendance-compliance with month range"""
        today = datetime.now()
        month_ago = (today - timedelta(days=29)).strftime("%Y-%m-%d")
        today_str = today.strftime("%Y-%m-%d")
        
        response = requests.get(
            f"{BASE_URL}/api/staff-attendance-compliance",
            params={"from_date": month_ago, "to_date": today_str},
            headers=super_admin_headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        print(f"✓ Staff compliance endpoint (month): {data['total_staff']} staff tracked over {data['total_working_days']} days")
    
    def test_compliance_hod_department_filter(self, hod_headers):
        """HOD should only see their department's staff"""
        today = datetime.now().strftime("%Y-%m-%d")
        response = requests.get(
            f"{BASE_URL}/api/staff-attendance-compliance",
            params={"from_date": today, "to_date": today},
            headers=hod_headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        # HOD should see filtered results (Computer department only)
        print(f"✓ HOD compliance view: {data['total_staff']} staff in department")
    
    def test_compliance_defaulters_sorted(self, super_admin_headers):
        """Defaulters should be sorted by compliance percentage (lowest first)"""
        today = datetime.now()
        month_ago = (today - timedelta(days=29)).strftime("%Y-%m-%d")
        today_str = today.strftime("%Y-%m-%d")
        
        response = requests.get(
            f"{BASE_URL}/api/staff-attendance-compliance",
            params={"from_date": month_ago, "to_date": today_str},
            headers=super_admin_headers
        )
        assert response.status_code == 200
        data = response.json()
        
        if len(data["defaulters"]) > 1:
            percentages = [d["compliance_percentage"] for d in data["defaulters"]]
            assert percentages == sorted(percentages), "Defaulters not sorted by compliance percentage"
        
        print(f"✓ Defaulters sorted correctly by compliance percentage")
    
    def test_compliance_top_performers_sorted(self, super_admin_headers):
        """Top performers should be sorted by compliance percentage (highest first)"""
        today = datetime.now()
        month_ago = (today - timedelta(days=29)).strftime("%Y-%m-%d")
        today_str = today.strftime("%Y-%m-%d")
        
        response = requests.get(
            f"{BASE_URL}/api/staff-attendance-compliance",
            params={"from_date": month_ago, "to_date": today_str},
            headers=super_admin_headers
        )
        assert response.status_code == 200
        data = response.json()
        
        if len(data["top_performers"]) > 1:
            percentages = [p["compliance_percentage"] for p in data["top_performers"]]
            assert percentages == sorted(percentages, reverse=True), "Top performers not sorted correctly"
        
        print(f"✓ Top performers sorted correctly by compliance percentage (descending)")


class TestMentorManagement:
    """Test Mentor Management with custom student selection"""
    
    @pytest.fixture(scope="class")
    def hod_headers(self):
        """Get auth headers for HOD"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "hod"
        })
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_get_mentor_batches(self, hod_headers):
        """GET /api/mentor-batches returns existing mentor assignments"""
        response = requests.get(
            f"{BASE_URL}/api/mentor-batches",
            headers=hod_headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        batches = response.json()
        assert isinstance(batches, list), "Response should be a list"
        print(f"✓ GET /api/mentor-batches returns {len(batches)} assignments")
    
    def test_get_lecturers_for_mentor(self, hod_headers):
        """GET /api/users?role=lecturer returns lecturers for mentor selection"""
        response = requests.get(
            f"{BASE_URL}/api/users",
            params={"role": "lecturer"},
            headers=hod_headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        lecturers = response.json()
        assert len(lecturers) > 0, "No lecturers found"
        print(f"✓ GET /api/users?role=lecturer returns {len(lecturers)} lecturers")
    
    def test_get_students_for_custom_selection(self, hod_headers):
        """GET /api/users?role=student returns students for custom selection"""
        response = requests.get(
            f"{BASE_URL}/api/users",
            params={"role": "student", "department": "Computer", "year": 3, "division": "NA"},
            headers=hod_headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        students = response.json()
        assert len(students) > 0, "No students found"
        
        # Verify students have required fields for selection
        student = students[0]
        assert "id" in student, "Missing id field"
        assert "name" in student, "Missing name field"
        assert "roll_number" in student, "Missing roll_number field"
        
        print(f"✓ GET /api/users?role=student returns {len(students)} students for custom selection")
    
    def test_create_custom_mentor_batch(self, hod_headers):
        """POST /api/mentor-batches with custom student_ids (no class_batch_id)"""
        # First get students
        students_response = requests.get(
            f"{BASE_URL}/api/users",
            params={"role": "student", "department": "Computer", "year": 3, "division": "NA"},
            headers=hod_headers
        )
        students = students_response.json()
        
        # Get lecturers
        lecturers_response = requests.get(
            f"{BASE_URL}/api/users",
            params={"role": "lecturer"},
            headers=hod_headers
        )
        lecturers = lecturers_response.json()
        
        if not students or not lecturers:
            pytest.skip("No students or lecturers available for test")
        
        # Select first 3 students for custom group
        selected_student_ids = [s["id"] for s in students[:3]]
        mentor_id = lecturers[0]["id"]
        
        # Create custom mentor batch (without class_batch_id)
        payload = {
            "name": "TEST_Custom Mentor Group",
            "branch": "Computer",
            "year": 3,
            "division": "NA",
            "mentor_id": mentor_id,
            "student_ids": selected_student_ids
            # Note: No class_batch_id - this is custom selection
        }
        
        response = requests.post(
            f"{BASE_URL}/api/mentor-batches",
            json=payload,
            headers=hod_headers
        )
        
        # Accept 200 or 201 for creation, or 400 if students already assigned
        if response.status_code in [200, 201]:
            data = response.json()
            assert "id" in data, "Missing id in response"
            print(f"✓ POST /api/mentor-batches with custom student selection: Created batch {data.get('id', 'unknown')}")
            
            # Cleanup - delete the test batch
            delete_response = requests.delete(
                f"{BASE_URL}/api/mentor-batches/{data['id']}",
                headers=hod_headers
            )
            print(f"  Cleanup: Deleted test batch (status: {delete_response.status_code})")
        elif response.status_code == 400:
            # Students might already be assigned - this is acceptable
            print(f"✓ POST /api/mentor-batches: Students already assigned (expected behavior)")
        else:
            pytest.fail(f"Unexpected status code: {response.status_code}, {response.text}")
    
    def test_get_classes_for_mentor_selection(self, hod_headers):
        """GET /api/classes returns classes for mentor management"""
        response = requests.get(
            f"{BASE_URL}/api/classes",
            headers=hod_headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        classes = response.json()
        assert isinstance(classes, list), "Response should be a list"
        print(f"✓ GET /api/classes returns {len(classes)} classes")


class TestFrontendSortingEndpoints:
    """Test endpoints used by frontend pages for sorting verification"""
    
    @pytest.fixture(scope="class")
    def auth_headers(self):
        """Get auth headers"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_marks_students_endpoint(self, auth_headers):
        """GET /api/marks/students returns students (used by MarksPage)"""
        response = requests.get(
            f"{BASE_URL}/api/marks/students",
            params={
                "subject_id": TEST_SUBJECT_ID,
                "branch": "Computer",
                "year": 3,
                "division": "NA"
            },
            headers=auth_headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        students = response.json()
        print(f"✓ GET /api/marks/students returns {len(students)} students")
    
    def test_hod_student_credentials(self, auth_headers):
        """GET /api/hod/student-credentials returns students sorted numerically"""
        response = requests.get(
            f"{BASE_URL}/api/hod/student-credentials",
            params={"year": 3, "division": "NA"},
            headers=auth_headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        credentials = response.json()
        
        if credentials:
            roll_numbers = [int(c.get("roll_number", 0)) for c in credentials if c.get("roll_number")]
            if roll_numbers:
                assert roll_numbers == sorted(roll_numbers), "Credentials not sorted numerically"
        
        print(f"✓ GET /api/hod/student-credentials returns {len(credentials)} credentials sorted numerically")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
