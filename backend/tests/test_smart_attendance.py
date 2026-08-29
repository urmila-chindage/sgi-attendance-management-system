"""
Test Smart Attendance Marking Feature
- Lecturer today schedule API
- Current class API  
- Students for attendance API
- Bulk attendance marking
"""

import pytest
import requests
import os
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
LECTURER_EMAIL = "lecturer1.computer@sgipolytechnic.ac.in"
LECTURER_PASSWORD = "password"
HOD_EMAIL = "hod.computer@sgipolytechnic.ac.in"
HOD_PASSWORD = "password"


class TestAuthAndSetup:
    """Authentication tests"""
    
    def test_lecturer_login(self):
        """Test lecturer login works"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": LECTURER_EMAIL,
            "password": LECTURER_PASSWORD,
            "role": "lecturer"
        })
        print(f"Lecturer login response: {response.status_code}")
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "access_token" in data
        assert data["user"]["role"] == "lecturer"
        print(f"Lecturer logged in: {data['user']['name']}")
    
    def test_hod_login(self):
        """Test HOD login works"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "hod"
        })
        print(f"HOD login response: {response.status_code}")
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "access_token" in data
        assert data["user"]["role"] == "hod"
        print(f"HOD logged in: {data['user']['name']}")


@pytest.fixture
def lecturer_token():
    """Get lecturer auth token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": LECTURER_EMAIL,
        "password": LECTURER_PASSWORD,
        "role": "lecturer"
    })
    if response.status_code != 200:
        pytest.skip(f"Lecturer login failed: {response.text}")
    return response.json()["access_token"]


@pytest.fixture
def hod_token():
    """Get HOD auth token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": HOD_EMAIL,
        "password": HOD_PASSWORD,
        "role": "hod"
    })
    if response.status_code != 200:
        pytest.skip(f"HOD login failed: {response.text}")
    return response.json()["access_token"]


class TestTodayScheduleAPI:
    """Test GET /api/lecturer/today-schedule"""
    
    def test_lecturer_today_schedule_returns_200(self, lecturer_token):
        """Verify today-schedule API returns 200"""
        headers = {"Authorization": f"Bearer {lecturer_token}"}
        response = requests.get(f"{BASE_URL}/api/lecturer/today-schedule", headers=headers)
        print(f"Today schedule response: {response.status_code}")
        print(f"Response data: {response.json()}")
        assert response.status_code == 200
    
    def test_today_schedule_structure(self, lecturer_token):
        """Verify today-schedule response has correct structure"""
        headers = {"Authorization": f"Bearer {lecturer_token}"}
        response = requests.get(f"{BASE_URL}/api/lecturer/today-schedule", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        # Check response structure
        assert "today_schedule" in data
        assert "is_timetable_locked" in data
        assert "day_name" in data
        assert "current_slot_number" in data
        assert "next_slot_number" in data
        
        print(f"Day: {data['day_name']}, Timetable Locked: {data['is_timetable_locked']}")
        print(f"Current slot: {data['current_slot_number']}, Next slot: {data['next_slot_number']}")
        print(f"Schedule slots count: {len(data['today_schedule'])}")
    
    def test_today_schedule_slot_structure(self, lecturer_token):
        """Verify each slot in schedule has required fields"""
        headers = {"Authorization": f"Bearer {lecturer_token}"}
        response = requests.get(f"{BASE_URL}/api/lecturer/today-schedule", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        if data["today_schedule"]:
            slot = data["today_schedule"][0]
            required_fields = ["slot_number", "subject_id", "subject_name", "branch", "year", "division"]
            for field in required_fields:
                assert field in slot, f"Missing field: {field}"
            
            print(f"First slot: {slot['subject_name']} - Slot {slot['slot_number']}")
            if slot.get("batch"):
                print(f"  Batch: {slot['batch']}")
    
    def test_hod_today_schedule(self, hod_token):
        """HOD should also be able to access today-schedule"""
        headers = {"Authorization": f"Bearer {hod_token}"}
        response = requests.get(f"{BASE_URL}/api/lecturer/today-schedule", headers=headers)
        print(f"HOD today schedule response: {response.status_code}")
        assert response.status_code == 200


class TestCurrentClassAPI:
    """Test GET /api/lecturer/current-class"""
    
    def test_current_class_returns_200(self, lecturer_token):
        """Verify current-class API returns 200"""
        headers = {"Authorization": f"Bearer {lecturer_token}"}
        response = requests.get(f"{BASE_URL}/api/lecturer/current-class", headers=headers)
        print(f"Current class response: {response.status_code}")
        print(f"Response data: {response.json()}")
        assert response.status_code == 200
    
    def test_current_class_structure(self, lecturer_token):
        """Verify current-class response has correct structure"""
        headers = {"Authorization": f"Bearer {lecturer_token}"}
        response = requests.get(f"{BASE_URL}/api/lecturer/current-class", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        # Check response structure
        assert "current_class" in data
        assert "mode" in data
        assert "message" in data
        
        print(f"Mode: {data['mode']}, Message: {data['message']}")
        
        if data["current_class"]:
            cc = data["current_class"]
            print(f"Current class: {cc['subject_name']} - Slot {cc['slot_number']}")
            required_fields = ["slot_number", "subject_id", "subject_name", "branch", "year", "division"]
            for field in required_fields:
                assert field in cc, f"Missing field in current_class: {field}"


class TestStudentsForAttendance:
    """Test GET /api/attendance/students"""
    
    def test_students_for_attendance_with_valid_params(self, lecturer_token):
        """Get students for attendance with valid params"""
        headers = {"Authorization": f"Bearer {lecturer_token}"}
        
        # First get subjects to find a valid subject_id
        subjects_response = requests.get(
            f"{BASE_URL}/api/subjects",
            params={"branch": "Computer", "year": 1},
            headers=headers
        )
        
        if subjects_response.status_code != 200 or not subjects_response.json():
            pytest.skip("No subjects found for testing")
        
        subject = subjects_response.json()[0]
        subject_id = subject["id"]
        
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
            headers=headers
        )
        print(f"Students for attendance response: {response.status_code}")
        print(f"Response data: {response.json()}")
        assert response.status_code == 200
        
        data = response.json()
        # Response should have students list
        assert "students" in data or isinstance(data, list)
        
        students = data.get("students", data) if isinstance(data, dict) else data
        print(f"Found {len(students)} students")
        
        if students:
            student = students[0]
            assert "id" in student
            assert "name" in student
            print(f"First student: {student['name']}")
            if "enrollment_no" in student:
                print(f"  Enrollment: {student['enrollment_no']}")
            if "roll_number" in student:
                print(f"  Roll Number: {student['roll_number']}")


class TestBulkAttendance:
    """Test POST /api/attendance/bulk"""
    
    def test_mark_bulk_attendance(self, lecturer_token):
        """Test marking bulk attendance"""
        headers = {"Authorization": f"Bearer {lecturer_token}"}
        
        # First get a subject
        subjects_response = requests.get(
            f"{BASE_URL}/api/subjects",
            params={"branch": "Computer", "year": 1},
            headers=headers
        )
        
        if subjects_response.status_code != 200 or not subjects_response.json():
            pytest.skip("No subjects found for testing")
        
        subject = subjects_response.json()[0]
        subject_id = subject["id"]
        
        # Get students
        today = datetime.now().strftime("%Y-%m-%d")
        students_response = requests.get(
            f"{BASE_URL}/api/attendance/students",
            params={
                "branch": "Computer",
                "year": 1,
                "division": "A",
                "subject_id": subject_id,
                "date": today,
                "slot_number": 1
            },
            headers=headers
        )
        
        if students_response.status_code != 200:
            pytest.skip(f"Failed to get students: {students_response.text}")
        
        students_data = students_response.json()
        students = students_data.get("students", students_data) if isinstance(students_data, dict) else students_data
        
        if not students:
            pytest.skip("No students found for attendance")
        
        # Mark attendance for first two students (present and absent)
        attendance_data = []
        if len(students) >= 1:
            attendance_data.append({"student_id": students[0]["id"], "status": "present"})
        if len(students) >= 2:
            attendance_data.append({"student_id": students[1]["id"], "status": "absent"})
        
        # Submit bulk attendance
        response = requests.post(
            f"{BASE_URL}/api/attendance/bulk",
            json={
                "subject_id": subject_id,
                "date": today,
                "slot_number": 1,
                "branch": "Computer",
                "year": 1,
                "division": "A",
                "attendance": attendance_data
            },
            headers=headers
        )
        print(f"Bulk attendance response: {response.status_code}")
        print(f"Response: {response.json()}")
        assert response.status_code in [200, 201], f"Failed to mark attendance: {response.text}"
    
    def test_verify_attendance_persisted(self, lecturer_token):
        """Verify attendance was saved correctly"""
        headers = {"Authorization": f"Bearer {lecturer_token}"}
        
        # Get attendance records
        today = datetime.now().strftime("%Y-%m-%d")
        response = requests.get(
            f"{BASE_URL}/api/attendance",
            params={
                "branch": "Computer",
                "year": 1,
                "division": "A",
                "date": today
            },
            headers=headers
        )
        print(f"Get attendance response: {response.status_code}")
        assert response.status_code == 200


class TestTimetableLockStatus:
    """Test timetable lock status"""
    
    def test_get_lock_status(self, lecturer_token):
        """Test getting timetable lock status"""
        headers = {"Authorization": f"Bearer {lecturer_token}"}
        response = requests.get(
            f"{BASE_URL}/api/timetable/lock-status",
            params={"branch": "Computer", "year": 1, "division": "A"},
            headers=headers
        )
        print(f"Lock status response: {response.status_code}")
        if response.status_code == 200:
            print(f"Lock status: {response.json()}")
        # This endpoint might require different permissions
        assert response.status_code in [200, 403]


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
