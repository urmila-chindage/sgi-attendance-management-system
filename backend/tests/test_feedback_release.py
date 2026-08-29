"""
Test Feedback Release/Unrelease System
Tests for:
- POST /api/feedback/config/release - releases feedback results to staff
- POST /api/feedback/config/unrelease - hides feedback from staff
- GET /api/feedback/hod-department-report - returns faculty-wise report for HOD's department (only when released)
- GET /api/feedback/lecturer-report - returns data when released, not_released when not
- GET /api/feedback/comments - returns class-wise grouped structure
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
SUPER_ADMIN_CREDS = {"email": "admin@sginstitute.in", "password": "Sgi@6811#@!", "role": "super_admin"}
HOD_CREDS = {"email": "sagar.chavan@sginstitute.in", "password": "password", "role": "hod"}
LECTURER_CREDS = {"email": "amit.kulkarni@sginstitute.in", "password": "password", "role": "lecturer"}


class TestFeedbackReleaseSystem:
    """Tests for feedback release/unrelease mechanism"""
    
    @pytest.fixture(scope="class")
    def super_admin_token(self):
        """Get super admin auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=SUPER_ADMIN_CREDS)
        assert response.status_code == 200, f"Super admin login failed: {response.text}"
        return response.json().get("access_token")
    
    @pytest.fixture(scope="class")
    def hod_token(self):
        """Get HOD auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=HOD_CREDS)
        assert response.status_code == 200, f"HOD login failed: {response.text}"
        return response.json().get("access_token")
    
    @pytest.fixture(scope="class")
    def lecturer_token(self):
        """Get lecturer auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=LECTURER_CREDS)
        assert response.status_code == 200, f"Lecturer login failed: {response.text}"
        return response.json().get("access_token")
    
    # ==================== RELEASE/UNRELEASE ENDPOINTS ====================
    
    def test_get_feedback_config(self, super_admin_token):
        """Test GET /api/feedback/config returns config with released_to_staff field"""
        headers = {"Authorization": f"Bearer {super_admin_token}"}
        response = requests.get(f"{BASE_URL}/api/feedback/config", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "questions_locked" in data
        assert "feedback_active" in data
        # released_to_staff may or may not be present depending on state
        print(f"Config state: feedback_active={data.get('feedback_active')}, released_to_staff={data.get('released_to_staff')}")
    
    def test_unrelease_feedback_first(self, super_admin_token):
        """Test POST /api/feedback/config/unrelease - hide from staff"""
        headers = {"Authorization": f"Bearer {super_admin_token}"}
        response = requests.post(f"{BASE_URL}/api/feedback/config/unrelease", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "hidden" in data["message"].lower() or "revoke" in data["message"].lower()
        print(f"Unrelease response: {data}")
    
    def test_hod_report_not_released(self, hod_token):
        """Test GET /api/feedback/hod-department-report returns not_released when not released"""
        headers = {"Authorization": f"Bearer {hod_token}"}
        response = requests.get(f"{BASE_URL}/api/feedback/hod-department-report", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data.get("not_released") == True, f"Expected not_released=True, got: {data}"
        print(f"HOD report when not released: not_released={data.get('not_released')}")
    
    def test_lecturer_report_not_released(self, lecturer_token):
        """Test GET /api/feedback/lecturer-report returns not_released when not released"""
        headers = {"Authorization": f"Bearer {lecturer_token}"}
        response = requests.get(f"{BASE_URL}/api/feedback/lecturer-report", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data.get("not_released") == True, f"Expected not_released=True, got: {data}"
        print(f"Lecturer report when not released: not_released={data.get('not_released')}")
    
    def test_release_feedback_requires_stopped(self, super_admin_token):
        """Test POST /api/feedback/config/release - should work when feedback is stopped"""
        headers = {"Authorization": f"Bearer {super_admin_token}"}
        # First check config
        config_response = requests.get(f"{BASE_URL}/api/feedback/config", headers=headers)
        config = config_response.json()
        
        if config.get("feedback_active"):
            # Stop feedback first
            stop_response = requests.post(f"{BASE_URL}/api/feedback/config/stop", headers=headers)
            assert stop_response.status_code == 200
        
        # Now release
        response = requests.post(f"{BASE_URL}/api/feedback/config/release", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "released" in data["message"].lower()
        print(f"Release response: {data}")
    
    def test_hod_report_when_released(self, hod_token):
        """Test GET /api/feedback/hod-department-report returns data when released"""
        headers = {"Authorization": f"Bearer {hod_token}"}
        response = requests.get(f"{BASE_URL}/api/feedback/hod-department-report", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data.get("not_released") != True, f"Expected data, got not_released: {data}"
        assert "lecturers" in data
        assert "questions" in data
        print(f"HOD report when released: {len(data.get('lecturers', []))} lecturers, {len(data.get('questions', []))} questions")
        
        # Verify structure of lecturers data
        if data.get("lecturers"):
            lecturer = data["lecturers"][0]
            assert "lecturer_id" in lecturer
            assert "lecturer_name" in lecturer
            assert "subject_id" in lecturer
            assert "subject_name" in lecturer
            assert "total_responses" in lecturer
            assert "question_averages" in lecturer
            assert "overall_average" in lecturer
            print(f"Sample lecturer data: {lecturer['lecturer_name']} - {lecturer['subject_name']} - avg: {lecturer['overall_average']}")
    
    def test_lecturer_report_when_released(self, lecturer_token):
        """Test GET /api/feedback/lecturer-report returns data when released"""
        headers = {"Authorization": f"Bearer {lecturer_token}"}
        response = requests.get(f"{BASE_URL}/api/feedback/lecturer-report", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data.get("not_released") != True, f"Expected data, got not_released: {data}"
        assert "subjects" in data
        assert "questions" in data
        assert "lecturer_name" in data
        print(f"Lecturer report when released: {data.get('lecturer_name')} - {len(data.get('subjects', []))} subjects")
        
        # Verify structure
        if data.get("subjects"):
            subject = data["subjects"][0]
            assert "subject_id" in subject
            assert "subject_name" in subject
            assert "total_responses" in subject
            assert "question_averages" in subject
            assert "overall_average" in subject
            print(f"Sample subject data: {subject['subject_name']} - avg: {subject['overall_average']}")


class TestCommentsClassWise:
    """Tests for class-wise comments grouping"""
    
    @pytest.fixture(scope="class")
    def super_admin_token(self):
        """Get super admin auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=SUPER_ADMIN_CREDS)
        assert response.status_code == 200
        return response.json().get("access_token")
    
    def test_get_comments_class_wise_structure(self, super_admin_token):
        """Test GET /api/feedback/comments returns class_groups array"""
        headers = {"Authorization": f"Bearer {super_admin_token}"}
        response = requests.get(f"{BASE_URL}/api/feedback/comments", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        assert "class_groups" in data, f"Expected class_groups in response, got: {data.keys()}"
        assert "total_comments" in data
        print(f"Comments response: {data.get('total_comments')} total comments, {len(data.get('class_groups', []))} class groups")
        
        # Verify class_groups structure
        if data.get("class_groups"):
            group = data["class_groups"][0]
            assert "class_name" in group
            assert "branch" in group
            assert "year" in group
            assert "division" in group
            assert "comments" in group
            print(f"Sample class group: {group['class_name']} - {len(group['comments'])} comments")
            
            # Verify comment structure
            if group.get("comments"):
                comment = group["comments"][0]
                assert "comment" in comment
                assert "subject_name" in comment
                assert "lecturer_name" in comment
                print(f"Sample comment: '{comment['comment'][:50]}...' for {comment['subject_name']}")
    
    def test_comments_filter_by_branch(self, super_admin_token):
        """Test GET /api/feedback/comments with branch filter"""
        headers = {"Authorization": f"Bearer {super_admin_token}"}
        response = requests.get(f"{BASE_URL}/api/feedback/comments?branch=Computer", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        # All class_groups should be for Computer branch
        for group in data.get("class_groups", []):
            assert group.get("branch") == "Computer", f"Expected Computer branch, got: {group.get('branch')}"
        print(f"Filtered by Computer: {len(data.get('class_groups', []))} groups")
    
    def test_comments_filter_by_year(self, super_admin_token):
        """Test GET /api/feedback/comments with year filter"""
        headers = {"Authorization": f"Bearer {super_admin_token}"}
        response = requests.get(f"{BASE_URL}/api/feedback/comments?year=2", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        # All class_groups should be for Year 2
        for group in data.get("class_groups", []):
            assert group.get("year") == 2, f"Expected year 2, got: {group.get('year')}"
        print(f"Filtered by Year 2: {len(data.get('class_groups', []))} groups")


class TestReleaseAccessControl:
    """Tests for release access control"""
    
    @pytest.fixture(scope="class")
    def super_admin_token(self):
        """Get super admin auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=SUPER_ADMIN_CREDS)
        assert response.status_code == 200
        return response.json().get("access_token")
    
    @pytest.fixture(scope="class")
    def hod_token(self):
        """Get HOD auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=HOD_CREDS)
        assert response.status_code == 200
        return response.json().get("access_token")
    
    @pytest.fixture(scope="class")
    def lecturer_token(self):
        """Get lecturer auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=LECTURER_CREDS)
        assert response.status_code == 200
        return response.json().get("access_token")
    
    def test_only_super_admin_can_release(self, hod_token, lecturer_token):
        """Test that only super admin can release feedback"""
        # HOD should not be able to release
        hod_headers = {"Authorization": f"Bearer {hod_token}"}
        hod_response = requests.post(f"{BASE_URL}/api/feedback/config/release", headers=hod_headers)
        assert hod_response.status_code in [401, 403], f"HOD should not be able to release: {hod_response.status_code}"
        
        # Lecturer should not be able to release
        lecturer_headers = {"Authorization": f"Bearer {lecturer_token}"}
        lecturer_response = requests.post(f"{BASE_URL}/api/feedback/config/release", headers=lecturer_headers)
        assert lecturer_response.status_code in [401, 403], f"Lecturer should not be able to release: {lecturer_response.status_code}"
        print("Access control verified: Only super admin can release")
    
    def test_only_super_admin_can_unrelease(self, hod_token, lecturer_token):
        """Test that only super admin can unrelease feedback"""
        # HOD should not be able to unrelease
        hod_headers = {"Authorization": f"Bearer {hod_token}"}
        hod_response = requests.post(f"{BASE_URL}/api/feedback/config/unrelease", headers=hod_headers)
        assert hod_response.status_code in [401, 403], f"HOD should not be able to unrelease: {hod_response.status_code}"
        
        # Lecturer should not be able to unrelease
        lecturer_headers = {"Authorization": f"Bearer {lecturer_token}"}
        lecturer_response = requests.post(f"{BASE_URL}/api/feedback/config/unrelease", headers=lecturer_headers)
        assert lecturer_response.status_code in [401, 403], f"Lecturer should not be able to unrelease: {lecturer_response.status_code}"
        print("Access control verified: Only super admin can unrelease")
    
    def test_only_super_admin_can_view_comments(self, hod_token, lecturer_token):
        """Test that only super admin can view comments"""
        # HOD should not be able to view comments
        hod_headers = {"Authorization": f"Bearer {hod_token}"}
        hod_response = requests.get(f"{BASE_URL}/api/feedback/comments", headers=hod_headers)
        assert hod_response.status_code in [401, 403], f"HOD should not be able to view comments: {hod_response.status_code}"
        
        # Lecturer should not be able to view comments
        lecturer_headers = {"Authorization": f"Bearer {lecturer_token}"}
        lecturer_response = requests.get(f"{BASE_URL}/api/feedback/comments", headers=lecturer_headers)
        assert lecturer_response.status_code in [401, 403], f"Lecturer should not be able to view comments: {lecturer_response.status_code}"
        print("Access control verified: Only super admin can view comments")


class TestFinalStateRestore:
    """Restore feedback to released state for UI testing"""
    
    @pytest.fixture(scope="class")
    def super_admin_token(self):
        """Get super admin auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=SUPER_ADMIN_CREDS)
        assert response.status_code == 200
        return response.json().get("access_token")
    
    def test_ensure_feedback_released(self, super_admin_token):
        """Ensure feedback is released for UI testing"""
        headers = {"Authorization": f"Bearer {super_admin_token}"}
        
        # Check current state
        config_response = requests.get(f"{BASE_URL}/api/feedback/config", headers=headers)
        config = config_response.json()
        
        # Stop feedback if active
        if config.get("feedback_active"):
            requests.post(f"{BASE_URL}/api/feedback/config/stop", headers=headers)
        
        # Release feedback
        response = requests.post(f"{BASE_URL}/api/feedback/config/release", headers=headers)
        assert response.status_code == 200
        
        # Verify released
        config_response = requests.get(f"{BASE_URL}/api/feedback/config", headers=headers)
        config = config_response.json()
        assert config.get("released_to_staff") == True
        print(f"Final state: feedback_active={config.get('feedback_active')}, released_to_staff={config.get('released_to_staff')}")
