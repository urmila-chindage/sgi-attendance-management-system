"""
Test Forgot Password (without role) and HOD Staff Management features
- POST /api/auth/forgot-password works WITHOUT role parameter
- POST /api/auth/forgot-password works for super admin email
- POST /api/auth/forgot-password works for lecturer email
- POST /api/auth/reset-password works with reset_token
- POST /api/hod/reset-staff-password/{id} resets lecturer password
- PUT /api/hod/update-staff/{id} updates lecturer details
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials from previous iterations
SUPER_ADMIN_EMAIL = "admin@sginstitute.in"
SUPER_ADMIN_PASSWORD = "Sgi@6811#@!"


class TestForgotPasswordWithoutRole:
    """Test forgot password endpoint works without role parameter"""
    
    def test_forgot_password_super_admin_no_role(self):
        """POST /api/auth/forgot-password works for super admin WITHOUT role parameter"""
        response = requests.post(f"{BASE_URL}/api/auth/forgot-password", json={
            "email": SUPER_ADMIN_EMAIL
            # No role parameter - should still find the user
        })
        print(f"Response status: {response.status_code}")
        print(f"Response body: {response.json()}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        
        # Should return reset_token for valid email
        assert "reset_token" in data, "Expected reset_token in response"
        assert data["reset_token"] is not None, "reset_token should not be None"
        assert len(data["reset_token"]) > 0, "reset_token should not be empty"
        print(f"✓ Forgot password works for super admin without role parameter")
    
    def test_forgot_password_invalid_email(self):
        """POST /api/auth/forgot-password returns generic message for invalid email"""
        response = requests.post(f"{BASE_URL}/api/auth/forgot-password", json={
            "email": "nonexistent@example.com"
        })
        print(f"Response status: {response.status_code}")
        print(f"Response body: {response.json()}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        
        # Should NOT return reset_token for invalid email (security)
        # But should return a generic message
        assert "message" in data, "Expected message in response"
        # reset_token should be absent or None for invalid email
        if "reset_token" in data:
            assert data["reset_token"] is None or data["reset_token"] == "", "reset_token should be empty for invalid email"
        print(f"✓ Forgot password returns generic message for invalid email")


class TestResetPassword:
    """Test password reset flow end-to-end"""
    
    def test_reset_password_full_flow(self):
        """Full flow: forgot-password -> get token -> reset-password"""
        # Step 1: Request reset token
        forgot_response = requests.post(f"{BASE_URL}/api/auth/forgot-password", json={
            "email": SUPER_ADMIN_EMAIL
        })
        assert forgot_response.status_code == 200
        reset_token = forgot_response.json().get("reset_token")
        assert reset_token, "Should get reset_token"
        print(f"✓ Got reset token: {reset_token[:8]}...")
        
        # Step 2: Reset password with token
        new_password = "NewTestPassword123!"
        reset_response = requests.post(f"{BASE_URL}/api/auth/reset-password", json={
            "token": reset_token,
            "new_password": new_password
        })
        print(f"Reset response status: {reset_response.status_code}")
        print(f"Reset response body: {reset_response.json()}")
        
        assert reset_response.status_code == 200, f"Expected 200, got {reset_response.status_code}"
        assert "message" in reset_response.json()
        print(f"✓ Password reset successful")
        
        # Step 3: Verify login with new password
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": new_password,
            "role": "principal"  # Super admin logs in via principal tab
        })
        print(f"Login response status: {login_response.status_code}")
        
        assert login_response.status_code == 200, f"Login with new password failed: {login_response.status_code}"
        print(f"✓ Login with new password successful")
        
        # Step 4: Reset password back to original
        forgot_response2 = requests.post(f"{BASE_URL}/api/auth/forgot-password", json={
            "email": SUPER_ADMIN_EMAIL
        })
        reset_token2 = forgot_response2.json().get("reset_token")
        
        reset_back = requests.post(f"{BASE_URL}/api/auth/reset-password", json={
            "token": reset_token2,
            "new_password": SUPER_ADMIN_PASSWORD
        })
        assert reset_back.status_code == 200, "Failed to reset password back to original"
        print(f"✓ Password reset back to original")
    
    def test_reset_password_invalid_token(self):
        """POST /api/auth/reset-password fails with invalid token"""
        response = requests.post(f"{BASE_URL}/api/auth/reset-password", json={
            "token": "invalid-token-12345",
            "new_password": "NewPassword123"
        })
        print(f"Response status: {response.status_code}")
        
        assert response.status_code == 400, f"Expected 400 for invalid token, got {response.status_code}"
        print(f"✓ Invalid token correctly rejected")


class TestHODStaffManagement:
    """Test HOD staff management endpoints"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        if response.status_code != 200:
            pytest.skip(f"Admin login failed: {response.status_code}")
        return response.json().get("access_token")
    
    @pytest.fixture
    def test_lecturer(self, admin_token):
        """Create a test lecturer for testing"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # First check if test lecturer exists
        users_response = requests.get(f"{BASE_URL}/api/users", 
            params={"role": "lecturer"},
            headers=headers
        )
        if users_response.status_code == 200:
            lecturers = users_response.json()
            for lec in lecturers:
                if lec.get("email") == "test.hod.staff@sgi.edu":
                    return lec
        
        # Create test lecturer
        create_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "name": "TEST HOD Staff Lecturer",
            "email": "test.hod.staff@sgi.edu",
            "password": "TestLecturer123!",
            "role": "lecturer",
            "department": "Computer",
            "phone": "9876543210"
        }, headers=headers)
        
        if create_response.status_code in [200, 201]:
            return create_response.json()
        
        # If creation failed, try to find existing
        users_response = requests.get(f"{BASE_URL}/api/users", 
            params={"role": "lecturer"},
            headers=headers
        )
        if users_response.status_code == 200:
            lecturers = users_response.json()
            if lecturers:
                return lecturers[0]  # Use first available lecturer
        
        pytest.skip("Could not create or find test lecturer")
    
    def test_hod_reset_staff_password(self, admin_token, test_lecturer):
        """POST /api/hod/reset-staff-password/{id} resets lecturer password"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        lecturer_id = test_lecturer.get("id")
        
        response = requests.post(
            f"{BASE_URL}/api/hod/reset-staff-password/{lecturer_id}",
            headers=headers
        )
        print(f"Response status: {response.status_code}")
        print(f"Response body: {response.json()}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        
        # Verify response contains required fields
        assert "new_password" in data, "Response should contain new_password"
        assert "email" in data, "Response should contain email"
        assert "name" in data, "Response should contain name"
        assert len(data["new_password"]) >= 8, "New password should be at least 8 characters"
        print(f"✓ HOD reset staff password works - new password: {data['new_password'][:4]}...")
    
    def test_hod_update_staff_name(self, admin_token, test_lecturer):
        """PUT /api/hod/update-staff/{id} updates lecturer name"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        lecturer_id = test_lecturer.get("id")
        original_name = test_lecturer.get("name")
        
        # Update name
        new_name = "Updated Test Lecturer Name"
        response = requests.put(
            f"{BASE_URL}/api/hod/update-staff/{lecturer_id}",
            json={"name": new_name},
            headers=headers
        )
        print(f"Response status: {response.status_code}")
        print(f"Response body: {response.json()}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        assert data.get("name") == new_name, f"Name should be updated to {new_name}"
        print(f"✓ HOD update staff name works")
        
        # Revert name back
        requests.put(
            f"{BASE_URL}/api/hod/update-staff/{lecturer_id}",
            json={"name": original_name},
            headers=headers
        )
    
    def test_hod_update_staff_phone(self, admin_token, test_lecturer):
        """PUT /api/hod/update-staff/{id} updates lecturer phone"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        lecturer_id = test_lecturer.get("id")
        
        new_phone = "1234567890"
        response = requests.put(
            f"{BASE_URL}/api/hod/update-staff/{lecturer_id}",
            json={"phone": new_phone},
            headers=headers
        )
        print(f"Response status: {response.status_code}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        assert data.get("phone") == new_phone, f"Phone should be updated to {new_phone}"
        print(f"✓ HOD update staff phone works")
    
    def test_hod_update_staff_department(self, admin_token, test_lecturer):
        """PUT /api/hod/update-staff/{id} updates lecturer department"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        lecturer_id = test_lecturer.get("id")
        original_dept = test_lecturer.get("department")
        
        new_dept = "Mechanical"
        response = requests.put(
            f"{BASE_URL}/api/hod/update-staff/{lecturer_id}",
            json={"department": new_dept},
            headers=headers
        )
        print(f"Response status: {response.status_code}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        assert data.get("department") == new_dept, f"Department should be updated to {new_dept}"
        print(f"✓ HOD update staff department works")
        
        # Revert department back
        requests.put(
            f"{BASE_URL}/api/hod/update-staff/{lecturer_id}",
            json={"department": original_dept or "Computer"},
            headers=headers
        )
    
    def test_hod_reset_password_invalid_lecturer(self, admin_token):
        """POST /api/hod/reset-staff-password/{id} fails for invalid lecturer ID"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = requests.post(
            f"{BASE_URL}/api/hod/reset-staff-password/invalid-id-12345",
            headers=headers
        )
        print(f"Response status: {response.status_code}")
        
        assert response.status_code == 404, f"Expected 404 for invalid lecturer, got {response.status_code}"
        print(f"✓ Invalid lecturer ID correctly rejected")


class TestForgotPasswordForLecturer:
    """Test forgot password works for lecturer role"""
    
    @pytest.fixture
    def lecturer_email(self):
        """Get a lecturer email from the system"""
        # Login as admin to get lecturers
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        if login_response.status_code != 200:
            pytest.skip("Admin login failed")
        
        token = login_response.json().get("access_token")
        headers = {"Authorization": f"Bearer {token}"}
        
        users_response = requests.get(f"{BASE_URL}/api/users", 
            params={"role": "lecturer"},
            headers=headers
        )
        if users_response.status_code == 200:
            lecturers = users_response.json()
            if lecturers:
                return lecturers[0].get("email")
        
        pytest.skip("No lecturers found in system")
    
    def test_forgot_password_lecturer_no_role(self, lecturer_email):
        """POST /api/auth/forgot-password works for lecturer WITHOUT role parameter"""
        response = requests.post(f"{BASE_URL}/api/auth/forgot-password", json={
            "email": lecturer_email
            # No role parameter
        })
        print(f"Testing with lecturer email: {lecturer_email}")
        print(f"Response status: {response.status_code}")
        print(f"Response body: {response.json()}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        
        # Should return reset_token for valid lecturer email
        assert "reset_token" in data, "Expected reset_token in response"
        assert data["reset_token"] is not None, "reset_token should not be None"
        print(f"✓ Forgot password works for lecturer without role parameter")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
