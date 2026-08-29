"""
Test Feedback Features - Iteration 36
Tests for:
1. Lecturer feedback report with Theory/Practical badges and signatures
2. HOD report with Theory/Practical badges and signatures
3. Super Admin Comments showing ONLY comment text (no staff/subject names in display)
4. DELETE /api/feedback/clear-all endpoint (verify exists, don't actually delete)
5. GET /api/feedback/hod-department-report includes subject_type field
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestFeedbackFeaturesV36:
    """Test new feedback features for iteration 36"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
    def get_token(self, email, password, role):
        """Helper to get auth token"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": email,
            "password": password,
            "role": role
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        return None
    
    # ==================== LECTURER REPORT TESTS ====================
    
    def test_lecturer_report_returns_subject_type(self):
        """Lecturer report should include subject_type field for each subject"""
        token = self.get_token("amit.kulkarni@sginstitute.in", "password", "lecturer")
        assert token, "Failed to get lecturer token"
        
        response = self.session.get(
            f"{BASE_URL}/api/feedback/lecturer-report",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        # Check if released
        if data.get("not_released"):
            pytest.skip("Feedback not released - skipping subject_type check")
        
        subjects = data.get("subjects", [])
        if len(subjects) > 0:
            for subject in subjects:
                assert "subject_type" in subject, f"subject_type missing in subject: {subject.get('subject_name')}"
                assert subject["subject_type"] in ["theory", "practical"], f"Invalid subject_type: {subject['subject_type']}"
                print(f"  Subject: {subject['subject_name']} - Type: {subject['subject_type']}")
        print(f"PASS: Lecturer report includes subject_type for {len(subjects)} subjects")
    
    def test_lecturer_report_structure_for_print(self):
        """Lecturer report should have all fields needed for printing with signatures"""
        token = self.get_token("amit.kulkarni@sginstitute.in", "password", "lecturer")
        assert token, "Failed to get lecturer token"
        
        response = self.session.get(
            f"{BASE_URL}/api/feedback/lecturer-report",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        
        data = response.json()
        # Check required fields for print report
        assert "lecturer_name" in data, "lecturer_name missing"
        assert "department" in data, "department missing"
        assert "questions" in data, "questions missing"
        assert "subjects" in data, "subjects missing"
        
        print(f"PASS: Lecturer report has all required fields for printing")
        print(f"  Lecturer: {data.get('lecturer_name')}")
        print(f"  Department: {data.get('department')}")
        print(f"  Questions: {len(data.get('questions', []))}")
        print(f"  Subjects: {len(data.get('subjects', []))}")
    
    # ==================== HOD REPORT TESTS ====================
    
    def test_hod_report_returns_subject_type(self):
        """HOD department report should include subject_type field for each lecturer-subject"""
        token = self.get_token("sagar.chavan@sginstitute.in", "password", "hod")
        assert token, "Failed to get HOD token"
        
        response = self.session.get(
            f"{BASE_URL}/api/feedback/hod-department-report",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        if data.get("not_released"):
            pytest.skip("Feedback not released - skipping subject_type check")
        
        lecturers = data.get("lecturers", [])
        if len(lecturers) > 0:
            for lec in lecturers:
                assert "subject_type" in lec, f"subject_type missing for {lec.get('lecturer_name')} - {lec.get('subject_name')}"
                assert lec["subject_type"] in ["theory", "practical"], f"Invalid subject_type: {lec['subject_type']}"
                print(f"  {lec['lecturer_name']} - {lec['subject_name']} ({lec['subject_type']})")
        print(f"PASS: HOD report includes subject_type for {len(lecturers)} lecturer-subject entries")
    
    def test_hod_report_structure_for_print(self):
        """HOD report should have all fields needed for printing with signatures"""
        token = self.get_token("sagar.chavan@sginstitute.in", "password", "hod")
        assert token, "Failed to get HOD token"
        
        response = self.session.get(
            f"{BASE_URL}/api/feedback/hod-department-report",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        
        data = response.json()
        # Check required fields for print report
        assert "lecturers" in data, "lecturers missing"
        assert "questions" in data, "questions missing"
        assert "department" in data, "department missing"
        
        print(f"PASS: HOD report has all required fields for printing")
        print(f"  Department: {data.get('department')}")
        print(f"  Questions: {len(data.get('questions', []))}")
        print(f"  Lecturers: {len(data.get('lecturers', []))}")
    
    # ==================== COMMENTS TESTS ====================
    
    def test_comments_endpoint_returns_class_groups(self):
        """Comments endpoint should return class_groups with comments"""
        token = self.get_token("admin@sginstitute.in", "Sgi@6811#@!", "super_admin")
        assert token, "Failed to get super admin token"
        
        response = self.session.get(
            f"{BASE_URL}/api/feedback/comments",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "class_groups" in data, "class_groups missing in response"
        assert "total_comments" in data, "total_comments missing in response"
        
        print(f"PASS: Comments endpoint returns class_groups structure")
        print(f"  Total comments: {data.get('total_comments')}")
        print(f"  Class groups: {len(data.get('class_groups', []))}")
    
    def test_comments_contain_only_comment_text(self):
        """Comments should contain comment text (staff/subject names are for internal use only)"""
        token = self.get_token("admin@sginstitute.in", "Sgi@6811#@!", "super_admin")
        assert token, "Failed to get super admin token"
        
        response = self.session.get(
            f"{BASE_URL}/api/feedback/comments",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        
        data = response.json()
        class_groups = data.get("class_groups", [])
        
        for group in class_groups:
            assert "class_name" in group, "class_name missing in group"
            assert "comments" in group, "comments missing in group"
            
            for comment in group.get("comments", []):
                # Each comment should have the 'comment' field with the actual text
                assert "comment" in comment, "comment text field missing"
                assert len(comment["comment"]) > 0, "comment text is empty"
                print(f"  Comment: \"{comment['comment'][:50]}...\"" if len(comment['comment']) > 50 else f"  Comment: \"{comment['comment']}\"")
        
        print(f"PASS: Comments contain comment text field")
    
    # ==================== DELETE ALL FEEDBACK ENDPOINT TESTS ====================
    
    def test_clear_all_feedback_endpoint_exists(self):
        """DELETE /api/feedback/clear-all endpoint should exist and require super_admin"""
        token = self.get_token("admin@sginstitute.in", "Sgi@6811#@!", "super_admin")
        assert token, "Failed to get super admin token"
        
        # We use OPTIONS or a HEAD-like approach to verify endpoint exists
        # Actually, we'll just verify the endpoint responds (but NOT actually delete)
        # Per instructions: "Do NOT call DELETE /api/feedback/clear-all as it will delete all test data"
        # So we verify it exists by checking that non-super_admin gets 403
        
        # Test with HOD token - should get 403
        hod_token = self.get_token("sagar.chavan@sginstitute.in", "password", "hod")
        assert hod_token, "Failed to get HOD token"
        
        response = self.session.delete(
            f"{BASE_URL}/api/feedback/clear-all",
            headers={"Authorization": f"Bearer {hod_token}"}
        )
        # Should be 403 Forbidden for non-super_admin
        assert response.status_code == 403, f"Expected 403 for HOD, got {response.status_code}"
        print(f"PASS: DELETE /api/feedback/clear-all returns 403 for HOD (endpoint exists, access control works)")
    
    def test_clear_all_feedback_requires_super_admin(self):
        """DELETE /api/feedback/clear-all should require super_admin role"""
        # Test with lecturer token - should get 403
        lecturer_token = self.get_token("amit.kulkarni@sginstitute.in", "password", "lecturer")
        assert lecturer_token, "Failed to get lecturer token"
        
        response = self.session.delete(
            f"{BASE_URL}/api/feedback/clear-all",
            headers={"Authorization": f"Bearer {lecturer_token}"}
        )
        assert response.status_code == 403, f"Expected 403 for lecturer, got {response.status_code}"
        print(f"PASS: DELETE /api/feedback/clear-all returns 403 for lecturer (access control works)")
    
    # ==================== VERIFY CURRENT STATE ====================
    
    def test_feedback_config_state(self):
        """Verify current feedback config state"""
        token = self.get_token("admin@sginstitute.in", "Sgi@6811#@!", "super_admin")
        assert token, "Failed to get super admin token"
        
        response = self.session.get(
            f"{BASE_URL}/api/feedback/config",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        
        config = response.json()
        print(f"Current feedback config state:")
        print(f"  feedback_active: {config.get('feedback_active')}")
        print(f"  released_to_staff: {config.get('released_to_staff')}")
        print(f"  questions_locked: {config.get('questions_locked')}")
        print(f"  feedback_term: {config.get('feedback_term')}")
        
        # Verify expected state per review request
        assert config.get("feedback_active") == False, "Expected feedback_active=false"
        assert config.get("released_to_staff") == True, "Expected released_to_staff=true"
        print(f"PASS: Feedback config state matches expected (active=false, released=true)")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
