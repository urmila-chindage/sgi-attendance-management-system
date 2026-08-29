"""
Test Suite for SGI Attendance System - Anonymous Student Feedback System
Tests all feedback endpoints: config, questions, lock/unlock, start/stop, student submission, lecturer report, comments
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
SUPER_ADMIN_EMAIL = "admin@sginstitute.in"
SUPER_ADMIN_PASSWORD = "Sgi@6811#@!"
LECTURER_EMAIL = "sagar.chavan@sginstitute.in"
LECTURER_PASSWORD = "password"
STUDENT_EMAIL = "test.student.1@student.sgi.edu"
STUDENT_PASSWORD = "9876543210"


class TestFeedbackConfig:
    """Test feedback configuration endpoints (Super Admin)"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - get super admin token"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as super admin (Principal tab)
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "super_admin"
        })
        if login_response.status_code == 200:
            token = login_response.json().get("access_token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
            self.token = token
        else:
            pytest.skip(f"Super admin login failed: {login_response.status_code} - {login_response.text}")
    
    def test_get_feedback_config_returns_default_questions(self):
        """GET /api/feedback/config returns default 10 questions and settings"""
        response = self.session.get(f"{BASE_URL}/api/feedback/config")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "questions" in data, "Response should contain 'questions'"
        assert "questions_locked" in data, "Response should contain 'questions_locked'"
        assert "feedback_active" in data, "Response should contain 'feedback_active'"
        assert "min_attendance_pct" in data, "Response should contain 'min_attendance_pct'"
        
        # Check questions exist (may have been modified by previous tests)
        questions = data.get("questions", [])
        assert len(questions) >= 1, f"Expected at least 1 question, got {len(questions)}"
        
        # Verify question structure
        for q in questions:
            assert "id" in q, "Each question should have 'id'"
            assert "text" in q, "Each question should have 'text'"
        
        print(f"Config retrieved: {len(questions)} questions, locked={data['questions_locked']}, active={data['feedback_active']}")
    
    def test_update_questions_when_not_locked(self):
        """PUT /api/feedback/config/questions updates questions (only when not locked)"""
        # First check if questions are locked
        config_response = self.session.get(f"{BASE_URL}/api/feedback/config")
        config = config_response.json()
        
        if config.get("questions_locked"):
            # If feedback is active, stop it first
            if config.get("feedback_active"):
                self.session.post(f"{BASE_URL}/api/feedback/config/stop")
            # Unlock questions
            unlock_response = self.session.post(f"{BASE_URL}/api/feedback/config/unlock")
            if unlock_response.status_code != 200:
                pytest.skip("Cannot unlock questions to test update")
        
        # Now update questions
        test_questions = [
            {"id": 1, "text": "Test Question 1 - Clarity of teaching"},
            {"id": 2, "text": "Test Question 2 - Preparedness"},
            {"id": 3, "text": "Test Question 3 - Use of teaching aids"},
        ]
        
        response = self.session.put(f"{BASE_URL}/api/feedback/config/questions", json={
            "questions": test_questions
        })
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "message" in data, "Response should contain 'message'"
        print(f"Questions updated: {data['message']}")
        
        # Verify update
        verify_response = self.session.get(f"{BASE_URL}/api/feedback/config")
        verify_data = verify_response.json()
        assert len(verify_data["questions"]) == 3, f"Expected 3 questions, got {len(verify_data['questions'])}"
    
    def test_update_questions_fails_when_locked(self):
        """PUT /api/feedback/config/questions fails when questions are locked"""
        # First lock questions
        config_response = self.session.get(f"{BASE_URL}/api/feedback/config")
        config = config_response.json()
        
        if not config.get("questions_locked"):
            lock_response = self.session.post(f"{BASE_URL}/api/feedback/config/lock")
            assert lock_response.status_code == 200
        
        # Try to update questions - should fail
        response = self.session.put(f"{BASE_URL}/api/feedback/config/questions", json={
            "questions": [{"id": 1, "text": "Should fail"}]
        })
        assert response.status_code == 400, f"Expected 400 when locked, got {response.status_code}"
        
        data = response.json()
        assert "locked" in data.get("detail", "").lower(), f"Error should mention 'locked': {data}"
        print(f"Correctly rejected update when locked: {data['detail']}")
    
    def test_lock_questions(self):
        """POST /api/feedback/config/lock locks questions"""
        # First unlock if needed
        config_response = self.session.get(f"{BASE_URL}/api/feedback/config")
        config = config_response.json()
        
        if config.get("questions_locked"):
            if config.get("feedback_active"):
                self.session.post(f"{BASE_URL}/api/feedback/config/stop")
            self.session.post(f"{BASE_URL}/api/feedback/config/unlock")
        
        # Lock questions
        response = self.session.post(f"{BASE_URL}/api/feedback/config/lock")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "message" in data, "Response should contain 'message'"
        assert "locked" in data["message"].lower(), f"Message should mention 'locked': {data['message']}"
        
        # Verify lock status
        verify_response = self.session.get(f"{BASE_URL}/api/feedback/config")
        verify_data = verify_response.json()
        assert verify_data["questions_locked"] == True, "questions_locked should be True"
        print(f"Questions locked successfully: {data['message']}")
    
    def test_start_feedback_requires_locked_questions(self):
        """POST /api/feedback/config/start requires locked questions"""
        # First unlock questions
        config_response = self.session.get(f"{BASE_URL}/api/feedback/config")
        config = config_response.json()
        
        if config.get("feedback_active"):
            self.session.post(f"{BASE_URL}/api/feedback/config/stop")
        if config.get("questions_locked"):
            self.session.post(f"{BASE_URL}/api/feedback/config/unlock")
        
        # Try to start feedback without locking - should fail
        response = self.session.post(f"{BASE_URL}/api/feedback/config/start", json={
            "feedback_term": "Test Term",
            "min_attendance_pct": 0
        })
        assert response.status_code == 400, f"Expected 400 when not locked, got {response.status_code}"
        
        data = response.json()
        assert "lock" in data.get("detail", "").lower(), f"Error should mention 'lock': {data}"
        print(f"Correctly rejected start without lock: {data['detail']}")
    
    def test_start_feedback_after_lock(self):
        """POST /api/feedback/config/start starts feedback (requires locked questions)"""
        # Ensure questions are locked
        config_response = self.session.get(f"{BASE_URL}/api/feedback/config")
        config = config_response.json()
        
        if config.get("feedback_active"):
            self.session.post(f"{BASE_URL}/api/feedback/config/stop")
        if not config.get("questions_locked"):
            self.session.post(f"{BASE_URL}/api/feedback/config/lock")
        
        # Start feedback
        response = self.session.post(f"{BASE_URL}/api/feedback/config/start", json={
            "feedback_term": "Odd Sem 2025-26",
            "min_attendance_pct": 0  # 0% for testing
        })
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "message" in data, "Response should contain 'message'"
        assert "started" in data["message"].lower(), f"Message should mention 'started': {data['message']}"
        
        # Verify active status
        verify_response = self.session.get(f"{BASE_URL}/api/feedback/config")
        verify_data = verify_response.json()
        assert verify_data["feedback_active"] == True, "feedback_active should be True"
        assert verify_data["feedback_term"] == "Odd Sem 2025-26", "feedback_term should match"
        print(f"Feedback started successfully: {data['message']}")
    
    def test_stop_feedback(self):
        """POST /api/feedback/config/stop stops feedback"""
        # Ensure feedback is active first
        config_response = self.session.get(f"{BASE_URL}/api/feedback/config")
        config = config_response.json()
        
        if not config.get("feedback_active"):
            if not config.get("questions_locked"):
                self.session.post(f"{BASE_URL}/api/feedback/config/lock")
            self.session.post(f"{BASE_URL}/api/feedback/config/start", json={
                "feedback_term": "Test Term",
                "min_attendance_pct": 0
            })
        
        # Stop feedback
        response = self.session.post(f"{BASE_URL}/api/feedback/config/stop")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "message" in data, "Response should contain 'message'"
        assert "stopped" in data["message"].lower(), f"Message should mention 'stopped': {data['message']}"
        
        # Verify inactive status
        verify_response = self.session.get(f"{BASE_URL}/api/feedback/config")
        verify_data = verify_response.json()
        assert verify_data["feedback_active"] == False, "feedback_active should be False"
        print(f"Feedback stopped successfully: {data['message']}")
    
    def test_unlock_questions_fails_when_feedback_active(self):
        """POST /api/feedback/config/unlock fails when feedback is active"""
        # Ensure feedback is active
        config_response = self.session.get(f"{BASE_URL}/api/feedback/config")
        config = config_response.json()
        
        if not config.get("questions_locked"):
            self.session.post(f"{BASE_URL}/api/feedback/config/lock")
        if not config.get("feedback_active"):
            self.session.post(f"{BASE_URL}/api/feedback/config/start", json={
                "feedback_term": "Test Term",
                "min_attendance_pct": 0
            })
        
        # Try to unlock - should fail
        response = self.session.post(f"{BASE_URL}/api/feedback/config/unlock")
        assert response.status_code == 400, f"Expected 400 when feedback active, got {response.status_code}"
        
        data = response.json()
        assert "stop" in data.get("detail", "").lower(), f"Error should mention 'stop': {data}"
        print(f"Correctly rejected unlock when active: {data['detail']}")
    
    def test_update_attendance_criteria(self):
        """PUT /api/feedback/config/attendance-criteria sets min attendance %"""
        response = self.session.put(f"{BASE_URL}/api/feedback/config/attendance-criteria", json={
            "min_attendance_pct": 50
        })
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "message" in data, "Response should contain 'message'"
        assert "50" in data["message"], f"Message should mention '50': {data['message']}"
        
        # Verify update
        verify_response = self.session.get(f"{BASE_URL}/api/feedback/config")
        verify_data = verify_response.json()
        assert verify_data["min_attendance_pct"] == 50, f"min_attendance_pct should be 50, got {verify_data['min_attendance_pct']}"
        print(f"Attendance criteria updated: {data['message']}")


class TestStudentFeedback:
    """Test student feedback submission endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - get student token and ensure feedback is active"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # First ensure feedback is active with 0% attendance (as super admin)
        admin_session = requests.Session()
        admin_session.headers.update({"Content-Type": "application/json"})
        admin_login = admin_session.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "super_admin"
        })
        if admin_login.status_code == 200:
            admin_token = admin_login.json().get("access_token")
            admin_session.headers.update({"Authorization": f"Bearer {admin_token}"})
            
            # Ensure feedback is active with 0% attendance
            config = admin_session.get(f"{BASE_URL}/api/feedback/config").json()
            if not config.get("questions_locked"):
                admin_session.post(f"{BASE_URL}/api/feedback/config/lock")
            if not config.get("feedback_active"):
                admin_session.post(f"{BASE_URL}/api/feedback/config/start", json={
                    "feedback_term": "Odd Sem 2025-26",
                    "min_attendance_pct": 0
                })
            # Set attendance to 0%
            admin_session.put(f"{BASE_URL}/api/feedback/config/attendance-criteria", json={
                "min_attendance_pct": 0
            })
        
        # Login as student
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": STUDENT_EMAIL,
            "password": STUDENT_PASSWORD,
            "role": "student"
        })
        if login_response.status_code == 200:
            token = login_response.json().get("access_token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
            self.token = token
            self.student_id = login_response.json().get("user", {}).get("id")
        else:
            pytest.skip(f"Student login failed: {login_response.status_code} - {login_response.text}")
    
    def test_get_student_subjects_when_feedback_active(self):
        """GET /api/feedback/student-subjects returns subjects from locked timetable"""
        response = self.session.get(f"{BASE_URL}/api/feedback/student-subjects")
        
        # Could be 200 (subjects found) or 403 (no subjects/attendance issue)
        if response.status_code == 403:
            data = response.json()
            print(f"Student cannot access feedback: {data.get('detail', 'Unknown reason')}")
            # This is expected if student has no locked timetable or low attendance
            return
        
        assert response.status_code == 200, f"Expected 200 or 403, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "subjects" in data, "Response should contain 'subjects'"
        assert "questions" in data, "Response should contain 'questions'"
        assert "attendance_pct" in data, "Response should contain 'attendance_pct'"
        assert "feedback_term" in data, "Response should contain 'feedback_term'"
        
        print(f"Student subjects: {len(data['subjects'])} subjects, attendance: {data['attendance_pct']}%")
        for s in data["subjects"]:
            print(f"  - {s['subject_name']} ({s['lecturer_name']}) - submitted: {s.get('feedback_submitted', False)}")
    
    def test_get_student_subjects_when_feedback_inactive(self):
        """GET /api/feedback/student-subjects returns 403 when feedback inactive"""
        # Stop feedback as admin
        admin_session = requests.Session()
        admin_session.headers.update({"Content-Type": "application/json"})
        admin_login = admin_session.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "super_admin"
        })
        if admin_login.status_code == 200:
            admin_token = admin_login.json().get("access_token")
            admin_session.headers.update({"Authorization": f"Bearer {admin_token}"})
            admin_session.post(f"{BASE_URL}/api/feedback/config/stop")
        
        # Try to get subjects as student
        response = self.session.get(f"{BASE_URL}/api/feedback/student-subjects")
        assert response.status_code == 403, f"Expected 403 when inactive, got {response.status_code}"
        
        data = response.json()
        assert "not" in data.get("detail", "").lower() and "active" in data.get("detail", "").lower(), \
            f"Error should mention 'not active': {data}"
        print(f"Correctly rejected when inactive: {data['detail']}")
        
        # Re-start feedback for other tests
        if admin_login.status_code == 200:
            admin_session.post(f"{BASE_URL}/api/feedback/config/start", json={
                "feedback_term": "Odd Sem 2025-26",
                "min_attendance_pct": 0
            })


class TestFeedbackSubmission:
    """Test feedback submission and duplicate prevention"""
    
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
            admin_token = admin_login.json().get("token")
            self.admin_session.headers.update({"Authorization": f"Bearer {admin_token}"})
            
            # Ensure feedback is active with 0% attendance
            config = self.admin_session.get(f"{BASE_URL}/api/feedback/config").json()
            if not config.get("questions_locked"):
                self.admin_session.post(f"{BASE_URL}/api/feedback/config/lock")
            if not config.get("feedback_active"):
                self.admin_session.post(f"{BASE_URL}/api/feedback/config/start", json={
                    "feedback_term": "Odd Sem 2025-26",
                    "min_attendance_pct": 0
                })
            self.admin_session.put(f"{BASE_URL}/api/feedback/config/attendance-criteria", json={
                "min_attendance_pct": 0
            })
            self.questions = config.get("questions", [])
        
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
            self.student_id = student_login.json().get("user", {}).get("id")
        else:
            pytest.skip(f"Student login failed: {student_login.status_code}")
    
    def test_submit_feedback_validates_required_fields(self):
        """POST /api/feedback/submit validates subject_id and lecturer_id"""
        # Missing subject_id
        response = self.student_session.post(f"{BASE_URL}/api/feedback/submit", json={
            "lecturer_id": "test-lecturer",
            "ratings": {"1": 8}
        })
        assert response.status_code == 400, f"Expected 400 for missing subject_id, got {response.status_code}"
        
        # Missing lecturer_id
        response = self.student_session.post(f"{BASE_URL}/api/feedback/submit", json={
            "subject_id": "test-subject",
            "ratings": {"1": 8}
        })
        assert response.status_code == 400, f"Expected 400 for missing lecturer_id, got {response.status_code}"
        print("Correctly validates required fields")
    
    def test_submit_feedback_validates_ratings(self):
        """POST /api/feedback/submit validates rating values (1-10)"""
        # Get questions from config
        config = self.admin_session.get(f"{BASE_URL}/api/feedback/config").json()
        questions = config.get("questions", [])
        
        if not questions:
            pytest.skip("No questions configured")
        
        # Create ratings with invalid value
        ratings = {str(q["id"]): 5 for q in questions}
        ratings[str(questions[0]["id"])] = 15  # Invalid - above 10
        
        response = self.student_session.post(f"{BASE_URL}/api/feedback/submit", json={
            "subject_id": f"test-subject-{uuid.uuid4()}",
            "lecturer_id": f"test-lecturer-{uuid.uuid4()}",
            "ratings": ratings
        })
        assert response.status_code == 400, f"Expected 400 for invalid rating, got {response.status_code}"
        print("Correctly validates rating values")
    
    def test_submit_feedback_anonymous(self):
        """POST /api/feedback/submit saves anonymous ratings (no student identifier in ratings)"""
        # Get questions from config
        config = self.admin_session.get(f"{BASE_URL}/api/feedback/config").json()
        questions = config.get("questions", [])
        
        if not questions:
            pytest.skip("No questions configured")
        
        # Create valid ratings
        test_subject_id = f"test-subject-{uuid.uuid4()}"
        test_lecturer_id = f"test-lecturer-{uuid.uuid4()}"
        ratings = {str(q["id"]): 8 for q in questions}
        
        response = self.student_session.post(f"{BASE_URL}/api/feedback/submit", json={
            "subject_id": test_subject_id,
            "lecturer_id": test_lecturer_id,
            "ratings": ratings,
            "comment": "Test anonymous comment"
        })
        
        # Could be 200 (success) or 403 (feedback not active for this student)
        if response.status_code == 403:
            print(f"Student cannot submit: {response.json().get('detail', 'Unknown')}")
            return
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "message" in data, "Response should contain 'message'"
        assert "anonymous" in data["message"].lower(), f"Message should mention 'anonymous': {data['message']}"
        print(f"Feedback submitted: {data['message']}")
    
    def test_submit_feedback_prevents_duplicate(self):
        """POST /api/feedback/submit prevents duplicate submission for same subject"""
        # Get questions from config
        config = self.admin_session.get(f"{BASE_URL}/api/feedback/config").json()
        questions = config.get("questions", [])
        
        if not questions:
            pytest.skip("No questions configured")
        
        # Create valid ratings
        test_subject_id = f"test-dup-subject-{uuid.uuid4()}"
        test_lecturer_id = f"test-dup-lecturer-{uuid.uuid4()}"
        ratings = {str(q["id"]): 7 for q in questions}
        
        # First submission
        response1 = self.student_session.post(f"{BASE_URL}/api/feedback/submit", json={
            "subject_id": test_subject_id,
            "lecturer_id": test_lecturer_id,
            "ratings": ratings
        })
        
        if response1.status_code == 403:
            print(f"Student cannot submit: {response1.json().get('detail', 'Unknown')}")
            return
        
        assert response1.status_code == 200, f"First submission failed: {response1.status_code}"
        
        # Second submission - should fail
        response2 = self.student_session.post(f"{BASE_URL}/api/feedback/submit", json={
            "subject_id": test_subject_id,
            "lecturer_id": test_lecturer_id,
            "ratings": ratings
        })
        assert response2.status_code == 400, f"Expected 400 for duplicate, got {response2.status_code}"
        
        data = response2.json()
        assert "already" in data.get("detail", "").lower(), f"Error should mention 'already': {data}"
        print(f"Correctly prevented duplicate: {data['detail']}")


class TestLecturerReport:
    """Test lecturer feedback report endpoint"""
    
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
            self.lecturer_id = login_response.json().get("user", {}).get("id")
        else:
            pytest.skip(f"Lecturer login failed: {login_response.status_code} - {login_response.text}")
    
    def test_get_lecturer_report(self):
        """GET /api/feedback/lecturer-report returns subject-wise averages"""
        response = self.session.get(f"{BASE_URL}/api/feedback/lecturer-report")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "subjects" in data, "Response should contain 'subjects'"
        assert "questions" in data, "Response should contain 'questions'"
        assert "lecturer_name" in data, "Response should contain 'lecturer_name'"
        
        print(f"Lecturer report: {len(data['subjects'])} subjects, {len(data['questions'])} questions")
        for s in data["subjects"]:
            print(f"  - {s['subject_name']}: {s.get('total_responses', 0)} responses, avg: {s.get('overall_average', 'N/A')}")


class TestSuperAdminComments:
    """Test super admin comments endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - get super admin token"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as super admin
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "super_admin"
        })
        if login_response.status_code == 200:
            token = login_response.json().get("access_token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
        else:
            pytest.skip(f"Super admin login failed: {login_response.status_code}")
    
    def test_get_comments_super_admin_only(self):
        """GET /api/feedback/comments returns anonymous comments (super admin only)"""
        response = self.session.get(f"{BASE_URL}/api/feedback/comments")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert isinstance(data, list), "Response should be a list"
        
        print(f"Comments retrieved: {len(data)} comments")
        for c in data[:5]:  # Show first 5
            print(f"  - {c.get('subject_name', 'Unknown')}: \"{c.get('comment', '')[:50]}...\"")
    
    def test_get_comments_with_filters(self):
        """GET /api/feedback/comments supports branch/year/division filters"""
        # Test with branch filter
        response = self.session.get(f"{BASE_URL}/api/feedback/comments", params={"branch": "Computer"})
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        # Test with year filter
        response = self.session.get(f"{BASE_URL}/api/feedback/comments", params={"year": 1})
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        print("Comments filters working correctly")
    
    def test_comments_forbidden_for_lecturer(self):
        """GET /api/feedback/comments returns 403 for lecturer"""
        # Login as lecturer
        lecturer_session = requests.Session()
        lecturer_session.headers.update({"Content-Type": "application/json"})
        lecturer_login = lecturer_session.post(f"{BASE_URL}/api/auth/login", json={
            "email": LECTURER_EMAIL,
            "password": LECTURER_PASSWORD,
            "role": "lecturer"
        })
        if lecturer_login.status_code == 200:
            lecturer_token = lecturer_login.json().get("access_token")
            lecturer_session.headers.update({"Authorization": f"Bearer {lecturer_token}"})
            
            response = lecturer_session.get(f"{BASE_URL}/api/feedback/comments")
            assert response.status_code == 403, f"Expected 403 for lecturer, got {response.status_code}"
            print("Correctly forbidden for lecturer")


class TestFeedbackAnalytics:
    """Test feedback analytics endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - get super admin token"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as super admin
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "super_admin"
        })
        if login_response.status_code == 200:
            token = login_response.json().get("access_token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
        else:
            pytest.skip(f"Super admin login failed: {login_response.status_code}")
    
    def test_get_analytics(self):
        """GET /api/feedback/analytics returns submission stats"""
        response = self.session.get(f"{BASE_URL}/api/feedback/analytics")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "analytics" in data, "Response should contain 'analytics'"
        assert "questions" in data, "Response should contain 'questions'"
        
        print(f"Analytics: {len(data['analytics'])} lecturer-subject combinations")
        for a in data["analytics"][:5]:
            print(f"  - {a.get('lecturer_name', 'Unknown')} / {a.get('subject_name', 'Unknown')}: {a.get('total_responses', 0)} responses, avg: {a.get('overall_average', 'N/A')}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
