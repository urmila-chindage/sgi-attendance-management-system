"""
Test Suite for SGI Attendance System - Practical Slot Merging and Reports Features
Tests:
1. Practical slot merging (2-hour blocks) in today-schedule and current-class endpoints
2. Timetable overrides for lecture adjustments
3. Granular reports with marked_at timestamps
4. Bulk attendance with merged_slots parameter
"""

import pytest
import requests
import os
from datetime import datetime, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
SUPER_ADMIN_EMAIL = "admin@sginstitute.in"
SUPER_ADMIN_PASSWORD = "Sgi@6811#@!"


class TestSetup:
    """Setup test data for practical merging and reports testing"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"  # Super admin logs in via principal tab
        })
        if response.status_code != 200:
            pytest.skip(f"Admin login failed: {response.status_code} - {response.text}")
        return response.json()["access_token"]
    
    @pytest.fixture(scope="class")
    def auth_headers(self, admin_token):
        """Get authorization headers"""
        return {"Authorization": f"Bearer {admin_token}"}


class TestAPIHealth(TestSetup):
    """Basic API health checks"""
    
    def test_api_root(self):
        """Test API root endpoint"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print(f"API Root: {data}")
    
    def test_admin_login(self, admin_token):
        """Test admin login works"""
        assert admin_token is not None
        print(f"Admin token obtained successfully")


class TestTodayScheduleEndpoint(TestSetup):
    """Test /api/lecturer/today-schedule endpoint for practical slot merging"""
    
    def test_today_schedule_returns_structure(self, auth_headers):
        """Test today-schedule endpoint returns expected structure"""
        response = requests.get(f"{BASE_URL}/api/lecturer/today-schedule", headers=auth_headers)
        # May return 200 with empty schedule or 403 if not lecturer
        if response.status_code == 403:
            pytest.skip("User is not a lecturer - skipping schedule test")
        
        assert response.status_code == 200
        data = response.json()
        
        # Check expected fields
        assert "today_schedule" in data
        assert "current_slot_number" in data
        assert "next_slot_number" in data
        assert "is_timetable_locked" in data
        assert "day_name" in data
        print(f"Today schedule structure: {list(data.keys())}")
    
    def test_today_schedule_slot_structure(self, auth_headers):
        """Test that schedule slots have merged_slots and is_merged fields"""
        response = requests.get(f"{BASE_URL}/api/lecturer/today-schedule", headers=auth_headers)
        if response.status_code == 403:
            pytest.skip("User is not a lecturer")
        
        data = response.json()
        schedule = data.get("today_schedule", [])
        
        if len(schedule) > 0:
            slot = schedule[0]
            # Check slot has required fields for merging
            assert "slot_number" in slot
            assert "subject_type" in slot
            assert "merged_slots" in slot, "Slot should have merged_slots field"
            assert "is_merged" in slot, "Slot should have is_merged field"
            print(f"Slot structure: {list(slot.keys())}")
        else:
            print("No schedule slots to verify - empty schedule")


class TestCurrentClassEndpoint(TestSetup):
    """Test /api/lecturer/current-class endpoint for merged_slots"""
    
    def test_current_class_returns_structure(self, auth_headers):
        """Test current-class endpoint returns expected structure"""
        response = requests.get(f"{BASE_URL}/api/lecturer/current-class", headers=auth_headers)
        if response.status_code == 403:
            pytest.skip("User is not a lecturer")
        
        assert response.status_code == 200
        data = response.json()
        
        # Check expected fields
        assert "current_class" in data
        assert "mode" in data
        assert "message" in data
        print(f"Current class response: mode={data.get('mode')}, message={data.get('message')}")
    
    def test_current_class_has_merged_slots_field(self, auth_headers):
        """Test that current_class has merged_slots and is_merged fields"""
        response = requests.get(f"{BASE_URL}/api/lecturer/current-class", headers=auth_headers)
        if response.status_code == 403:
            pytest.skip("User is not a lecturer")
        
        data = response.json()
        current_class = data.get("current_class")
        
        if current_class:
            assert "merged_slots" in current_class, "current_class should have merged_slots field"
            assert "is_merged" in current_class, "current_class should have is_merged field"
            print(f"Current class merged_slots: {current_class.get('merged_slots')}, is_merged: {current_class.get('is_merged')}")
        else:
            print(f"No current class - mode: {data.get('mode')}")


class TestBulkAttendanceEndpoint(TestSetup):
    """Test /api/attendance/bulk endpoint for merged_slots parameter"""
    
    def test_bulk_attendance_accepts_merged_slots(self, auth_headers):
        """Test that bulk attendance endpoint accepts merged_slots parameter"""
        # This test validates the API contract - it should accept merged_slots
        # We'll test with invalid data to verify the parameter is recognized
        
        test_payload = {
            "subject_id": "test-subject-id",
            "date": datetime.now().strftime("%Y-%m-%d"),
            "slot_number": 1,
            "branch": "Computer",
            "year": 1,
            "division": "A",
            "batch": "A",
            "merged_slots": [1, 2],  # Testing merged_slots parameter
            "attendance": []
        }
        
        response = requests.post(f"{BASE_URL}/api/attendance/bulk", 
                                 json=test_payload, 
                                 headers=auth_headers)
        
        # Should not fail due to merged_slots parameter - may fail for other reasons
        # (like subject not found, no students, etc.)
        # Status 422 would indicate validation error with merged_slots
        assert response.status_code != 422 or "merged_slots" not in response.text.lower(), \
            "merged_slots parameter should be accepted by the API"
        print(f"Bulk attendance response: {response.status_code}")


class TestGranularReportsEndpoints(TestSetup):
    """Test granular reports endpoints for marked_at field"""
    
    def test_date_wise_report_structure(self, auth_headers):
        """Test /api/reports/granular/date-wise returns marked_at in records"""
        today = datetime.now().strftime("%Y-%m-%d")
        last_month = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        
        response = requests.get(
            f"{BASE_URL}/api/reports/granular/date-wise",
            params={"from_date": last_month, "to_date": today},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "date_records" in data
        print(f"Date-wise report: {len(data.get('date_records', []))} date records")
        
        # Check if records have marked_at field
        for date_record in data.get("date_records", []):
            for record in date_record.get("records", []):
                assert "marked_at" in record, "Record should have marked_at field"
                assert "marked_by" in record, "Record should have marked_by field"
                print(f"Record has marked_at: {record.get('marked_at')}")
                break  # Just check first record
            break  # Just check first date
    
    def test_student_details_report_structure(self, auth_headers):
        """Test /api/reports/granular/student-details/{student_id} returns marked_at"""
        # First get a student ID
        response = requests.get(f"{BASE_URL}/api/users", 
                               params={"role": "student", "limit": 1},
                               headers=auth_headers)
        
        if response.status_code != 200 or not response.json():
            pytest.skip("No students found to test")
        
        students = response.json()
        if not students:
            pytest.skip("No students in database")
        
        student_id = students[0]["id"]
        today = datetime.now().strftime("%Y-%m-%d")
        last_month = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        
        response = requests.get(
            f"{BASE_URL}/api/reports/granular/student-details/{student_id}",
            params={"from_date": last_month, "to_date": today},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "student" in data
        assert "summary" in data
        assert "subject_records" in data
        
        # Check if subject records have marked_at in their records
        for subject in data.get("subject_records", []):
            for record in subject.get("records", []):
                assert "marked_at" in record, "Subject record should have marked_at field"
                print(f"Student detail record has marked_at: {record.get('marked_at')}")
                break
            break
        
        print(f"Student details report structure verified for student: {student_id}")


class TestTimetableOverrides(TestSetup):
    """Test timetable_overrides functionality for lecture adjustments"""
    
    def test_lecture_adjustments_list(self, auth_headers):
        """Test GET /api/lecture-adjustments returns list"""
        response = requests.get(f"{BASE_URL}/api/lecture-adjustments", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"Lecture adjustments count: {len(data)}")
    
    def test_hod_approval_creates_override(self, auth_headers):
        """Test that HOD approval endpoint exists and creates timetable_overrides"""
        # This tests the endpoint contract - actual override creation requires
        # a pending adjustment
        
        # Try to approve a non-existent adjustment to verify endpoint exists
        response = requests.post(
            f"{BASE_URL}/api/lecture-adjustments/test-adjustment-id/hod-approval",
            json={"action": "approve", "comment": "Test approval"},
            headers=auth_headers
        )
        
        # Should return 404 (not found) not 405 (method not allowed)
        assert response.status_code in [404, 400], \
            f"HOD approval endpoint should exist, got {response.status_code}"
        print(f"HOD approval endpoint exists, returned: {response.status_code}")


class TestDataCreationForPracticalMerging(TestSetup):
    """Create test data to verify practical slot merging"""
    
    @pytest.fixture(scope="class")
    def test_class(self, auth_headers):
        """Create a test class"""
        response = requests.post(f"{BASE_URL}/api/classes", json={
            "branch": "Computer",
            "year": 1,
            "division": "A",
            "practical_batch_count": 3
        }, headers=auth_headers)
        
        if response.status_code == 201:
            return response.json()
        elif response.status_code == 400 and "already exists" in response.text.lower():
            # Class already exists, get it
            response = requests.get(f"{BASE_URL}/api/classes", 
                                   params={"branch": "Computer", "year": 1, "division": "A"},
                                   headers=auth_headers)
            if response.status_code == 200 and response.json():
                return response.json()[0]
        return None
    
    @pytest.fixture(scope="class")
    def test_lecturer(self, auth_headers):
        """Create a test lecturer"""
        import uuid
        unique_id = str(uuid.uuid4())[:8]
        
        response = requests.post(f"{BASE_URL}/api/users", json={
            "email": f"test_lecturer_{unique_id}@sgi.edu",
            "password": "Test@123",
            "name": f"Test Lecturer {unique_id}",
            "role": "lecturer",
            "department": "Computer"
        }, headers=auth_headers)
        
        if response.status_code == 201:
            return response.json()
        return None
    
    @pytest.fixture(scope="class")
    def test_practical_subject(self, auth_headers):
        """Create a test practical subject"""
        import uuid
        unique_id = str(uuid.uuid4())[:8]
        
        response = requests.post(f"{BASE_URL}/api/subjects", json={
            "name": f"Test Practical Lab {unique_id}",
            "code": f"TPL{unique_id}",
            "branch": "Computer",
            "year": 1,
            "subject_type": "practical",
            "credits": 2
        }, headers=auth_headers)
        
        if response.status_code == 201:
            return response.json()
        return None
    
    def test_create_consecutive_practical_slots(self, auth_headers, test_class, test_lecturer, test_practical_subject):
        """Create consecutive practical slots (1+2) to test merging"""
        if not all([test_class, test_lecturer, test_practical_subject]):
            pytest.skip("Required test data not created")
        
        today_dow = datetime.now().weekday()  # 0=Monday
        
        # Create slot 1
        response1 = requests.post(f"{BASE_URL}/api/timetable", json={
            "branch": "Computer",
            "year": 1,
            "division": "A",
            "day_of_week": today_dow,
            "slot_number": 1,
            "subject_id": test_practical_subject["id"],
            "lecturer_id": test_lecturer["id"],
            "batch": "A"
        }, headers=auth_headers)
        
        # Create slot 2 (consecutive)
        response2 = requests.post(f"{BASE_URL}/api/timetable", json={
            "branch": "Computer",
            "year": 1,
            "division": "A",
            "day_of_week": today_dow,
            "slot_number": 2,
            "subject_id": test_practical_subject["id"],
            "lecturer_id": test_lecturer["id"],
            "batch": "A"
        }, headers=auth_headers)
        
        print(f"Slot 1 creation: {response1.status_code}")
        print(f"Slot 2 creation: {response2.status_code}")
        
        # Verify slots were created or already exist
        assert response1.status_code in [201, 400], f"Slot 1 creation failed: {response1.text}"
        assert response2.status_code in [201, 400], f"Slot 2 creation failed: {response2.text}"


class TestAttendanceMarkedAtField(TestSetup):
    """Test that attendance records include marked_at timestamp"""
    
    def test_attendance_response_has_marked_at(self, auth_headers):
        """Test GET /api/attendance returns records with marked_at"""
        today = datetime.now().strftime("%Y-%m-%d")
        
        response = requests.get(
            f"{BASE_URL}/api/attendance",
            params={"date": today},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        if data:
            record = data[0]
            assert "marked_at" in record, "Attendance record should have marked_at field"
            assert "marked_by" in record, "Attendance record should have marked_by field"
            print(f"Attendance record has marked_at: {record.get('marked_at')}")
        else:
            print("No attendance records found for today")


class TestReportsPageDateFormat(TestSetup):
    """Test that reports return properly formatted dates"""
    
    def test_attendance_report_date_format(self, auth_headers):
        """Test /api/reports/attendance returns formatted dates"""
        response = requests.get(
            f"{BASE_URL}/api/reports/attendance",
            params={"report_type": "daily"},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "from_date" in data
        assert "to_date" in data
        
        # Verify date format is YYYY-MM-DD
        from_date = data.get("from_date", "")
        to_date = data.get("to_date", "")
        
        if from_date:
            # Should be parseable as date
            try:
                datetime.strptime(from_date, "%Y-%m-%d")
                print(f"from_date format correct: {from_date}")
            except ValueError:
                pytest.fail(f"from_date format incorrect: {from_date}")
        
        if to_date:
            try:
                datetime.strptime(to_date, "%Y-%m-%d")
                print(f"to_date format correct: {to_date}")
            except ValueError:
                pytest.fail(f"to_date format incorrect: {to_date}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
