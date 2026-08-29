"""
Test Practical Slot Merge Feature
Tests the backend functionality for marking attendance with merged_slots for practical subjects.
When merged_slots=[1,2] is passed, attendance records should be created for BOTH slot 1 and slot 2.
"""
import pytest
import requests
import os
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
LECTURER_EMAIL = "sagar.chavan@sginstitute.in"
LECTURER_PASSWORD = "password"


class TestPracticalSlotMerge:
    """Tests for practical subject slot merging feature"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test fixtures"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as lecturer
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": LECTURER_EMAIL,
            "password": LECTURER_PASSWORD,
            "role": "lecturer"
        })
        assert login_response.status_code == 200, f"Login failed: {login_response.text}"
        
        token = login_response.json()["access_token"]
        self.session.headers.update({"Authorization": f"Bearer {token}"})
        
        # Get subjects to find a practical subject
        subjects_response = self.session.get(f"{BASE_URL}/api/subjects")
        assert subjects_response.status_code == 200
        
        subjects = subjects_response.json()
        self.practical_subjects = [s for s in subjects if s.get("subject_type") == "practical"]
        self.theory_subjects = [s for s in subjects if s.get("subject_type") == "theory"]
        
        # Use first practical subject for testing
        if self.practical_subjects:
            self.practical_subject = self.practical_subjects[0]
        else:
            pytest.skip("No practical subjects found in database")
    
    def test_login_success(self):
        """Test lecturer login works"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": LECTURER_EMAIL,
            "password": LECTURER_PASSWORD,
            "role": "lecturer"
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["user"]["role"] == "lecturer"
        print("✓ Lecturer login successful")
    
    def test_subjects_have_type_field(self):
        """Test that subjects have subject_type field (practical/theory)"""
        response = self.session.get(f"{BASE_URL}/api/subjects")
        assert response.status_code == 200
        subjects = response.json()
        
        # Check that subjects have subject_type field
        for subject in subjects:
            assert "subject_type" in subject, f"Subject {subject.get('name')} missing subject_type"
            assert subject["subject_type"] in ["practical", "theory"], f"Invalid subject_type: {subject['subject_type']}"
        
        print(f"✓ Found {len(self.practical_subjects)} practical and {len(self.theory_subjects)} theory subjects")
    
    def test_get_students_for_practical_subject(self):
        """Test getting students for a practical subject"""
        if not self.practical_subjects:
            pytest.skip("No practical subjects available")
        
        subject = self.practical_subject
        response = self.session.get(f"{BASE_URL}/api/attendance/students", params={
            "branch": subject["branch"],
            "year": subject["year"],
            "division": "A",
            "subject_id": subject["id"]
        })
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "subject_type" in data
        assert data["subject_type"] == "practical"
        assert "students" in data
        
        print(f"✓ Got {data['count']} students for practical subject '{subject['name']}'")
    
    def test_bulk_attendance_with_merged_slots_creates_both_records(self):
        """
        CRITICAL TEST: When merged_slots=[1,2] is passed for a practical subject,
        attendance records should be created for BOTH slot 1 AND slot 2.
        """
        if not self.practical_subjects:
            pytest.skip("No practical subjects available")
        
        subject = self.practical_subject
        
        # Get students for this subject
        students_response = self.session.get(f"{BASE_URL}/api/attendance/students", params={
            "branch": subject["branch"],
            "year": subject["year"],
            "division": "A",
            "subject_id": subject["id"]
        })
        
        if students_response.status_code != 200 or not students_response.json().get("students"):
            pytest.skip("No students found for practical subject")
        
        students = students_response.json()["students"]
        student = students[0]
        
        # Use a unique test date to avoid conflicts
        test_date = datetime.now().strftime("%Y-%m-%d")
        
        # Mark attendance with merged_slots=[1,2]
        attendance_payload = {
            "subject_id": subject["id"],
            "date": test_date,
            "slot_number": 1,
            "branch": subject["branch"],
            "year": subject["year"],
            "division": "A",
            "merged_slots": [1, 2],  # This should create records for BOTH slots
            "attendance": [
                {"student_id": student["id"], "status": "present"}
            ]
        }
        
        response = self.session.post(f"{BASE_URL}/api/attendance/bulk", json=attendance_payload)
        assert response.status_code == 200, f"Bulk attendance failed: {response.text}"
        
        result = response.json()
        assert "slots_marked" in result
        assert result["slots_marked"] == [1, 2], f"Expected slots_marked=[1,2], got {result['slots_marked']}"
        
        print(f"✓ Bulk attendance response shows slots_marked: {result['slots_marked']}")
        
        # Verify attendance records were created for BOTH slots
        attendance_response = self.session.get(f"{BASE_URL}/api/attendance", params={
            "student_id": student["id"],
            "subject_id": subject["id"],
            "date": test_date
        })
        
        assert attendance_response.status_code == 200
        attendance_records = attendance_response.json()
        
        # Should have records for both slot 1 and slot 2
        slot_numbers = [r["slot_number"] for r in attendance_records]
        
        assert 1 in slot_numbers, f"Missing attendance record for slot 1. Found slots: {slot_numbers}"
        assert 2 in slot_numbers, f"Missing attendance record for slot 2. Found slots: {slot_numbers}"
        
        print(f"✓ Verified attendance records created for slots: {slot_numbers}")
    
    def test_bulk_attendance_with_merged_slots_3_4(self):
        """Test merged_slots=[3,4] creates records for both slot 3 and slot 4"""
        if not self.practical_subjects:
            pytest.skip("No practical subjects available")
        
        subject = self.practical_subject
        
        # Get students
        students_response = self.session.get(f"{BASE_URL}/api/attendance/students", params={
            "branch": subject["branch"],
            "year": subject["year"],
            "division": "A",
            "subject_id": subject["id"]
        })
        
        if students_response.status_code != 200 or not students_response.json().get("students"):
            pytest.skip("No students found")
        
        students = students_response.json()["students"]
        student = students[0]
        test_date = datetime.now().strftime("%Y-%m-%d")
        
        # Mark attendance with merged_slots=[3,4]
        attendance_payload = {
            "subject_id": subject["id"],
            "date": test_date,
            "slot_number": 3,
            "branch": subject["branch"],
            "year": subject["year"],
            "division": "A",
            "merged_slots": [3, 4],
            "attendance": [
                {"student_id": student["id"], "status": "present"}
            ]
        }
        
        response = self.session.post(f"{BASE_URL}/api/attendance/bulk", json=attendance_payload)
        assert response.status_code == 200
        
        result = response.json()
        assert result["slots_marked"] == [3, 4], f"Expected slots_marked=[3,4], got {result['slots_marked']}"
        
        # Verify records
        attendance_response = self.session.get(f"{BASE_URL}/api/attendance", params={
            "student_id": student["id"],
            "subject_id": subject["id"],
            "date": test_date
        })
        
        attendance_records = attendance_response.json()
        slot_numbers = [r["slot_number"] for r in attendance_records]
        
        assert 3 in slot_numbers, f"Missing slot 3 record"
        assert 4 in slot_numbers, f"Missing slot 4 record"
        
        print(f"✓ Verified merged_slots=[3,4] created records for both slots")
    
    def test_bulk_attendance_without_merged_slots_creates_single_record(self):
        """Test that without merged_slots, only single slot record is created"""
        if not self.practical_subjects:
            pytest.skip("No practical subjects available")
        
        subject = self.practical_subject
        
        # Get students
        students_response = self.session.get(f"{BASE_URL}/api/attendance/students", params={
            "branch": subject["branch"],
            "year": subject["year"],
            "division": "A",
            "subject_id": subject["id"]
        })
        
        if students_response.status_code != 200 or not students_response.json().get("students"):
            pytest.skip("No students found")
        
        students = students_response.json()["students"]
        student = students[0]
        test_date = datetime.now().strftime("%Y-%m-%d")
        
        # Mark attendance WITHOUT merged_slots
        attendance_payload = {
            "subject_id": subject["id"],
            "date": test_date,
            "slot_number": 5,
            "branch": subject["branch"],
            "year": subject["year"],
            "division": "A",
            # No merged_slots - should only create record for slot 5
            "attendance": [
                {"student_id": student["id"], "status": "absent"}
            ]
        }
        
        response = self.session.post(f"{BASE_URL}/api/attendance/bulk", json=attendance_payload)
        assert response.status_code == 200
        
        result = response.json()
        # Without merged_slots, should only mark the single slot
        assert result["slots_marked"] == [5], f"Expected slots_marked=[5], got {result['slots_marked']}"
        
        print(f"✓ Without merged_slots, only single slot record created")
    
    def test_theory_subject_ignores_merged_slots(self):
        """Test that theory subjects ignore merged_slots parameter"""
        if not self.theory_subjects:
            pytest.skip("No theory subjects available")
        
        subject = self.theory_subjects[0]
        
        # Get students
        students_response = self.session.get(f"{BASE_URL}/api/attendance/students", params={
            "branch": subject["branch"],
            "year": subject["year"],
            "division": "A",
            "subject_id": subject["id"]
        })
        
        if students_response.status_code != 200 or not students_response.json().get("students"):
            pytest.skip("No students found for theory subject")
        
        students = students_response.json()["students"]
        student = students[0]
        test_date = datetime.now().strftime("%Y-%m-%d")
        
        # Try to mark attendance with merged_slots for theory subject
        attendance_payload = {
            "subject_id": subject["id"],
            "date": test_date,
            "slot_number": 1,
            "branch": subject["branch"],
            "year": subject["year"],
            "division": "A",
            "merged_slots": [1, 2],  # Should be ignored for theory
            "attendance": [
                {"student_id": student["id"], "status": "present"}
            ]
        }
        
        response = self.session.post(f"{BASE_URL}/api/attendance/bulk", json=attendance_payload)
        assert response.status_code == 200
        
        result = response.json()
        # For theory subjects, merged_slots should be ignored
        assert result["slots_marked"] == [1], f"Theory subject should ignore merged_slots, got {result['slots_marked']}"
        
        print(f"✓ Theory subject correctly ignores merged_slots parameter")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
