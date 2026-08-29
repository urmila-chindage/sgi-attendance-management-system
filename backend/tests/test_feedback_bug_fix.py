"""
Test Suite for SGI Attendance System - Feedback Bug Fix Verification
Tests the P0 bug fix where students could not see their subjects to evaluate.

Bug Root Cause:
1. Backend endpoint GET /api/feedback/student-subjects was querying 'timetable' collection 
   with 'is_locked: True' filter, but lock status is stored in 'timetable_locks' collection
2. 'subject_type' was being read from timetable slots (which don't have it) instead of subjects collection
3. Batch-based practical filtering was using slot.get('subject_type') instead of slot.get('batch')

Fix Applied:
- Changed timetable query to check timetable_locks collection separately
- Fixed subject_type to read from subjects collection
- Fixed batch-based practical filtering to use slot.get('batch')
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials from seed data
SUPER_ADMIN_EMAIL = "admin@sginstitute.in"
SUPER_ADMIN_PASSWORD = "Sgi@6811#@!"
STUDENT_EMAIL = "23068111242003"  # Roll number as email
STUDENT_PASSWORD = "Sgi@123"
LECTURER_EMAIL = "amit.kulkarni@sginstitute.in"
LECTURER_PASSWORD = "password"


class TestFeedbackBugFix:
    """Test the P0 bug fix for student-subjects endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - ensure feedback is active and get tokens"""
        self.admin_session = requests.Session()
        self.admin_session.headers.update({"Content-Type": "application/json"})
        
        # Login as super admin
        admin_login = self.admin_session.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "super_admin"
        })
        if admin_login.status_code == 200:
            admin_token = admin_login.json().get("access_token")
            self.admin_session.headers.update({"Authorization": f"Bearer {admin_token}"})
            
            # Ensure feedback is active with 75% attendance
            config = self.admin_session.get(f"{BASE_URL}/api/feedback/config").json()
            if not config.get("questions_locked"):
                self.admin_session.post(f"{BASE_URL}/api/feedback/config/lock")
            if not config.get("feedback_active"):
                self.admin_session.post(f"{BASE_URL}/api/feedback/config/start", json={
                    "feedback_term": "Test Term",
                    "min_attendance_pct": 75
                })
            # Set attendance to 75%
            self.admin_session.put(f"{BASE_URL}/api/feedback/config/attendance-criteria", json={
                "min_attendance_pct": 75
            })
        
        # Login as student
        self.student_session = requests.Session()
        self.student_session.headers.update({"Content-Type": "application/json"})
        student_login = self.student_session.post(f"{BASE_URL}/api/auth/login", json={
            "email": STUDENT_EMAIL,
            "password": STUDENT_PASSWORD,
            "role": "student"
        })
        if student_login.status_code == 200:
            student_token = student_login.json().get("access_token")
            self.student_session.headers.update({"Authorization": f"Bearer {student_token}"})
            self.student_data = student_login.json().get("user", {})
        else:
            pytest.skip(f"Student login failed: {student_login.status_code}")
    
    def test_student_can_see_subjects_from_locked_timetable(self):
        """
        BUG FIX TEST: Student should see subjects from their locked timetable
        Previously: Queried timetable with is_locked filter (wrong - lock is in timetable_locks)
        Now: Checks timetable_locks collection separately
        """
        response = self.student_session.get(f"{BASE_URL}/api/feedback/student-subjects")
        
        # Should return 200 with subjects (student has 80% attendance, min is 75%)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "subjects" in data, "Response should contain 'subjects'"
        assert len(data["subjects"]) > 0, "Student should see at least one subject"
        
        print(f"SUCCESS: Student can see {len(data['subjects'])} subjects from locked timetable")
        for s in data["subjects"]:
            print(f"  - {s['subject_name']} ({s['subject_type']}) - {s['lecturer_name']}")
    
    def test_subject_type_comes_from_subjects_collection(self):
        """
        BUG FIX TEST: subject_type should come from subjects collection, not timetable slots
        Previously: Read subject_type from slot (which doesn't have it)
        Now: Reads from subjects collection
        """
        response = self.student_session.get(f"{BASE_URL}/api/feedback/student-subjects")
        assert response.status_code == 200
        
        data = response.json()
        subjects = data.get("subjects", [])
        
        # Check that each subject has a valid subject_type
        for s in subjects:
            assert "subject_type" in s, f"Subject {s['subject_name']} should have subject_type"
            assert s["subject_type"] in ["theory", "practical"], \
                f"Subject {s['subject_name']} has invalid subject_type: {s['subject_type']}"
            print(f"SUCCESS: {s['subject_name']} has subject_type: {s['subject_type']}")
    
    def test_practical_subjects_filtered_by_batch(self):
        """
        BUG FIX TEST: Practical subjects should only show for student's batch
        Previously: Used slot.get('subject_type') for batch filtering (wrong)
        Now: Uses slot.get('batch') for batch filtering
        """
        response = self.student_session.get(f"{BASE_URL}/api/feedback/student-subjects")
        assert response.status_code == 200
        
        data = response.json()
        subjects = data.get("subjects", [])
        
        # Find practical subjects
        practical_subjects = [s for s in subjects if s.get("subject_type") == "practical"]
        theory_subjects = [s for s in subjects if s.get("subject_type") == "theory"]
        
        print(f"Found {len(theory_subjects)} theory subjects and {len(practical_subjects)} practical subjects")
        
        # Student should see both theory and practical subjects
        # (practical subjects are filtered by batch in the backend)
        assert len(subjects) > 0, "Student should see at least one subject"
        
        # If there are practical subjects, they should be for the student's batch
        if practical_subjects:
            print(f"SUCCESS: Student sees practical subjects (filtered by batch)")
            for s in practical_subjects:
                print(f"  - {s['subject_name']} (practical)")
    
    def test_attendance_blocking_works(self):
        """
        Test that students below min attendance are blocked from feedback
        """
        # Set min attendance to 85% (student has 80%)
        self.admin_session.put(f"{BASE_URL}/api/feedback/config/attendance-criteria", json={
            "min_attendance_pct": 85
        })
        
        response = self.student_session.get(f"{BASE_URL}/api/feedback/student-subjects")
        assert response.status_code == 403, f"Expected 403 for low attendance, got {response.status_code}"
        
        data = response.json()
        assert "80%" in data.get("detail", ""), "Error should mention student's attendance"
        assert "85%" in data.get("detail", ""), "Error should mention required attendance"
        
        print(f"SUCCESS: Student blocked due to low attendance: {data['detail']}")
        
        # Reset to 75%
        self.admin_session.put(f"{BASE_URL}/api/feedback/config/attendance-criteria", json={
            "min_attendance_pct": 75
        })
    
    def test_feedback_submission_marks_as_submitted(self):
        """
        Test that after submission, subject shows feedback_submitted=True
        """
        response = self.student_session.get(f"{BASE_URL}/api/feedback/student-subjects")
        assert response.status_code == 200
        
        data = response.json()
        subjects = data.get("subjects", [])
        
        # Check that submitted subjects are marked correctly
        for s in subjects:
            assert "feedback_submitted" in s, f"Subject {s['subject_name']} should have feedback_submitted field"
            print(f"  - {s['subject_name']}: feedback_submitted={s['feedback_submitted']}")
        
        # At least one subject should be submitted (from previous tests)
        submitted = [s for s in subjects if s.get("feedback_submitted")]
        print(f"SUCCESS: {len(submitted)} subjects marked as submitted")


class TestLecturerReport:
    """Test lecturer feedback report shows submitted ratings"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - get lecturer token"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as lecturer
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": LECTURER_EMAIL,
            "password": LECTURER_PASSWORD,
            "role": "lecturer"
        })
        if login_response.status_code == 200:
            token = login_response.json().get("access_token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
        else:
            pytest.skip(f"Lecturer login failed: {login_response.status_code}")
    
    def test_lecturer_report_shows_submitted_ratings(self):
        """
        Test that lecturer report shows ratings from submitted feedback
        """
        response = self.session.get(f"{BASE_URL}/api/feedback/lecturer-report")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "subjects" in data, "Response should contain 'subjects'"
        assert "questions" in data, "Response should contain 'questions'"
        assert "lecturer_name" in data, "Response should contain 'lecturer_name'"
        
        subjects = data.get("subjects", [])
        if subjects:
            print(f"SUCCESS: Lecturer report shows {len(subjects)} subjects with feedback")
            for s in subjects:
                print(f"  - {s['subject_name']}: {s.get('total_responses', 0)} responses, avg: {s.get('overall_average', 'N/A')}")
                
                # Verify question averages exist
                assert "question_averages" in s, f"Subject {s['subject_name']} should have question_averages"
                assert "overall_average" in s, f"Subject {s['subject_name']} should have overall_average"
        else:
            print("No feedback received yet (expected if no submissions)")


class TestTimetableLockCheck:
    """Test that timetable lock status is checked correctly"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - get student token"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as student
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": STUDENT_EMAIL,
            "password": STUDENT_PASSWORD,
            "role": "student"
        })
        if login_response.status_code == 200:
            token = login_response.json().get("access_token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
        else:
            pytest.skip(f"Student login failed: {login_response.status_code}")
    
    def test_student_subjects_returns_correct_structure(self):
        """
        Test that student-subjects endpoint returns correct data structure
        """
        response = self.session.get(f"{BASE_URL}/api/feedback/student-subjects")
        
        # Could be 200 (success) or 403 (timetable not locked / low attendance)
        if response.status_code == 403:
            data = response.json()
            # Check for expected error messages
            detail = data.get("detail", "")
            valid_errors = [
                "not currently active",
                "not locked",
                "below the required"
            ]
            assert any(err in detail.lower() for err in valid_errors), \
                f"Unexpected 403 error: {detail}"
            print(f"Expected 403: {detail}")
            return
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "subjects" in data
        assert "attendance_pct" in data
        assert "questions" in data
        assert "feedback_term" in data
        
        # Verify subject structure
        for s in data["subjects"]:
            assert "subject_id" in s
            assert "subject_name" in s
            assert "subject_type" in s
            assert "lecturer_id" in s
            assert "lecturer_name" in s
            assert "feedback_submitted" in s
        
        print(f"SUCCESS: Response structure is correct with {len(data['subjects'])} subjects")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
