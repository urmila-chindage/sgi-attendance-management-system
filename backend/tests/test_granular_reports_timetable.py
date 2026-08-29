"""
Test: Granular Reports and Personalized Lecturer Timetable
Features tested:
1. /api/timetable/lecturer-personal - Lecturer's personal schedule
2. /api/reports/granular/student-details/{student_id} - Detailed student attendance breakdown
3. /api/reports/granular/date-wise - Date-wise attendance drill-down
"""
import pytest
import requests
import os
from datetime import datetime, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
LECTURER_EMAIL = "lecturer2.electrical@sgipolytechnic.ac.in"
LECTURER_PASSWORD = "password"
STUDENT_EMAIL = "sgi2023ca001@sgipolytechnic.ac.in"
STUDENT_PASSWORD = "password"
HOD_EMAIL = "hod.computer@sgipolytechnic.ac.in"
HOD_PASSWORD = "password"

@pytest.fixture(scope="module")
def lecturer_token():
    """Get lecturer auth token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": LECTURER_EMAIL,
        "password": LECTURER_PASSWORD,
        "role": "lecturer"
    })
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip(f"Lecturer login failed: {response.status_code} - {response.text}")

@pytest.fixture(scope="module")
def student_token():
    """Get student auth token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": STUDENT_EMAIL,
        "password": STUDENT_PASSWORD,
        "role": "student"
    })
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip(f"Student login failed: {response.status_code} - {response.text}")

@pytest.fixture(scope="module")
def hod_token():
    """Get HOD auth token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": HOD_EMAIL,
        "password": HOD_PASSWORD,
        "role": "hod"
    })
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip(f"HOD login failed: {response.status_code} - {response.text}")

@pytest.fixture(scope="module")
def student_id(student_token):
    """Get student ID from auth/me"""
    response = requests.get(f"{BASE_URL}/api/auth/me", headers={
        "Authorization": f"Bearer {student_token}"
    })
    if response.status_code == 200:
        return response.json().get("id")
    pytest.skip("Failed to get student ID")


class TestLecturerPersonalTimetable:
    """Test personalized lecturer timetable endpoint"""
    
    def test_lecturer_personal_timetable_returns_200(self, lecturer_token):
        """Lecturer personal timetable endpoint returns 200"""
        response = requests.get(
            f"{BASE_URL}/api/timetable/lecturer-personal",
            headers={"Authorization": f"Bearer {lecturer_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
    def test_lecturer_personal_timetable_structure(self, lecturer_token):
        """Lecturer personal timetable has correct structure"""
        response = requests.get(
            f"{BASE_URL}/api/timetable/lecturer-personal",
            headers={"Authorization": f"Bearer {lecturer_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Must have slots, classes_taught, is_all_locked keys
        assert "slots" in data, "Missing 'slots' key"
        assert "classes_taught" in data, "Missing 'classes_taught' key"
        assert "is_all_locked" in data, "Missing 'is_all_locked' key"
        
        # Slots should be a list
        assert isinstance(data["slots"], list), "slots should be a list"
        # classes_taught should be a list
        assert isinstance(data["classes_taught"], list), "classes_taught should be a list"
        # is_all_locked should be bool
        assert isinstance(data["is_all_locked"], bool), "is_all_locked should be boolean"
        
        print(f"Lecturer timetable: {len(data['slots'])} slots, {len(data['classes_taught'])} classes")

    def test_lecturer_personal_timetable_slot_fields(self, lecturer_token):
        """Each slot has required fields"""
        response = requests.get(
            f"{BASE_URL}/api/timetable/lecturer-personal",
            headers={"Authorization": f"Bearer {lecturer_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # If slots exist, verify structure
        if data["slots"]:
            slot = data["slots"][0]
            required_fields = ["branch", "year", "division", "day_of_week", "slot_number", 
                              "subject_id", "subject_name", "subject_type", "start_time", "end_time"]
            for field in required_fields:
                assert field in slot, f"Missing field '{field}' in slot"
            print(f"Sample slot: {slot['subject_name']} - {slot['branch']} Y{slot['year']} {slot['division']}")
        else:
            print("No slots assigned to this lecturer")

    def test_lecturer_personal_timetable_classes_taught_structure(self, lecturer_token):
        """Classes taught array has correct structure"""
        response = requests.get(
            f"{BASE_URL}/api/timetable/lecturer-personal",
            headers={"Authorization": f"Bearer {lecturer_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        if data["classes_taught"]:
            cls = data["classes_taught"][0]
            assert "branch" in cls, "Missing 'branch' in classes_taught"
            assert "year" in cls, "Missing 'year' in classes_taught"
            assert "division" in cls, "Missing 'division' in classes_taught"
            assert "is_locked" in cls, "Missing 'is_locked' in classes_taught"
            classes_list = [f"{c['branch']} Y{c['year']} {c['division']}" for c in data['classes_taught']]
            print(f"Classes taught: {classes_list}")

    def test_lecturer_personal_timetable_forbidden_for_student(self, student_token):
        """Student cannot access lecturer personal timetable"""
        response = requests.get(
            f"{BASE_URL}/api/timetable/lecturer-personal",
            headers={"Authorization": f"Bearer {student_token}"}
        )
        # Should be 403 Forbidden since this is lecturer-only endpoint
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"


class TestGranularStudentDetails:
    """Test granular student details endpoint"""
    
    def test_student_details_own_records(self, student_token, student_id):
        """Student can view own detailed attendance"""
        from_date = (datetime.now() - timedelta(days=60)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        response = requests.get(
            f"{BASE_URL}/api/reports/granular/student-details/{student_id}",
            params={"from_date": from_date, "to_date": to_date},
            headers={"Authorization": f"Bearer {student_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
    def test_student_details_structure(self, student_token, student_id):
        """Student details has correct structure"""
        from_date = (datetime.now() - timedelta(days=60)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        response = requests.get(
            f"{BASE_URL}/api/reports/granular/student-details/{student_id}",
            params={"from_date": from_date, "to_date": to_date},
            headers={"Authorization": f"Bearer {student_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Must have student, summary, subject_records
        assert "student" in data, "Missing 'student' key"
        assert "summary" in data, "Missing 'summary' key"
        assert "subject_records" in data, "Missing 'subject_records' key"
        
    def test_student_details_student_info(self, student_token, student_id):
        """Student info section has required fields"""
        from_date = (datetime.now() - timedelta(days=60)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        response = requests.get(
            f"{BASE_URL}/api/reports/granular/student-details/{student_id}",
            params={"from_date": from_date, "to_date": to_date},
            headers={"Authorization": f"Bearer {student_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        student_info = data["student"]
        assert "name" in student_info, "Missing 'name' in student"
        assert "enrollment_no" in student_info, "Missing 'enrollment_no' in student"
        assert "branch" in student_info, "Missing 'branch' in student"
        assert "year" in student_info, "Missing 'year' in student"
        assert "division" in student_info, "Missing 'division' in student"
        
        print(f"Student: {student_info['name']} ({student_info['enrollment_no']})")
        
    def test_student_details_summary(self, student_token, student_id):
        """Summary section has required fields"""
        from_date = (datetime.now() - timedelta(days=60)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        response = requests.get(
            f"{BASE_URL}/api/reports/granular/student-details/{student_id}",
            params={"from_date": from_date, "to_date": to_date},
            headers={"Authorization": f"Bearer {student_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        summary = data["summary"]
        required = ["from_date", "to_date", "total", "present", "absent", "percentage"]
        for field in required:
            assert field in summary, f"Missing '{field}' in summary"
            
        print(f"Summary: {summary['present']}/{summary['total']} = {summary['percentage']}%")
        
    def test_student_details_subject_records_structure(self, student_token, student_id):
        """Subject records have correct structure with date-wise breakdown"""
        from_date = (datetime.now() - timedelta(days=60)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        response = requests.get(
            f"{BASE_URL}/api/reports/granular/student-details/{student_id}",
            params={"from_date": from_date, "to_date": to_date},
            headers={"Authorization": f"Bearer {student_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        subject_records = data["subject_records"]
        assert isinstance(subject_records, list), "subject_records should be a list"
        
        if subject_records:
            sr = subject_records[0]
            assert "subject_id" in sr, "Missing 'subject_id'"
            assert "subject_name" in sr, "Missing 'subject_name'"
            assert "subject_type" in sr, "Missing 'subject_type'"
            assert "present" in sr, "Missing 'present'"
            assert "absent" in sr, "Missing 'absent'"
            assert "total" in sr, "Missing 'total'"
            assert "percentage" in sr, "Missing 'percentage'"
            assert "records" in sr, "Missing 'records' (date-wise breakdown)"
            
            # Check records array
            assert isinstance(sr["records"], list), "records should be a list"
            if sr["records"]:
                record = sr["records"][0]
                assert "date" in record, "Missing 'date' in record"
                assert "status" in record, "Missing 'status' in record"
                print(f"Subject: {sr['subject_name']} - {sr['present']}/{sr['total']} = {sr['percentage']}%")
                print(f"  First record: {record['date']} - {record['status']}")

    def test_hod_can_view_student_details(self, hod_token, student_id):
        """HOD can view student details"""
        from_date = (datetime.now() - timedelta(days=60)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        response = requests.get(
            f"{BASE_URL}/api/reports/granular/student-details/{student_id}",
            params={"from_date": from_date, "to_date": to_date},
            headers={"Authorization": f"Bearer {hod_token}"}
        )
        # HOD should be able to view any student's details
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"

    def test_lecturer_can_view_student_details(self, lecturer_token, student_id):
        """Lecturer can view student details"""
        from_date = (datetime.now() - timedelta(days=60)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        response = requests.get(
            f"{BASE_URL}/api/reports/granular/student-details/{student_id}",
            params={"from_date": from_date, "to_date": to_date},
            headers={"Authorization": f"Bearer {lecturer_token}"}
        )
        # Lecturer should be able to view student details
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"


class TestGranularDateWiseReport:
    """Test granular date-wise report endpoint"""
    
    def test_date_wise_report_endpoint(self, lecturer_token):
        """Date-wise report endpoint exists and returns 200"""
        from_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        response = requests.get(
            f"{BASE_URL}/api/reports/granular/date-wise",
            params={
                "from_date": from_date,
                "to_date": to_date,
                "branch": "Computer",
                "year": 1,
                "division": "A"
            },
            headers={"Authorization": f"Bearer {lecturer_token}"}
        )
        # Should return 200 (may be empty data but should not fail)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"


class TestCredentialsValidation:
    """Test provided credentials work"""
    
    def test_lecturer_credentials(self):
        """Lecturer credentials from review_request work"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": LECTURER_EMAIL,
            "password": LECTURER_PASSWORD,
            "role": "lecturer"
        })
        assert response.status_code == 200, f"Lecturer login failed: {response.status_code} - {response.text}"
        data = response.json()
        assert "access_token" in data
        assert data["user"]["role"] == "lecturer"
        print(f"Lecturer logged in: {data['user']['name']}")
        
    def test_student_credentials(self):
        """Student credentials from review_request work"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": STUDENT_EMAIL,
            "password": STUDENT_PASSWORD,
            "role": "student"
        })
        assert response.status_code == 200, f"Student login failed: {response.status_code} - {response.text}"
        data = response.json()
        assert "access_token" in data
        assert data["user"]["role"] == "student"
        print(f"Student logged in: {data['user']['name']}")
        
    def test_hod_credentials(self):
        """HOD credentials from review_request work"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "hod"
        })
        assert response.status_code == 200, f"HOD login failed: {response.status_code} - {response.text}"
        data = response.json()
        assert "access_token" in data
        assert data["user"]["role"] == "hod"
        print(f"HOD logged in: {data['user']['name']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
