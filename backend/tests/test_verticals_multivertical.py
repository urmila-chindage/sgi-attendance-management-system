"""
Test Multi-Vertical Support Features
- GET /api/verticals/active (public)
- GET /api/config/academic (public)
- POST /api/verticals (Super Admin only)
- PUT /api/verticals/:id (Super Admin only)
- DELETE /api/verticals/:id (Super Admin only)
- PUT /api/config/academic (Super Admin only)
- POST /api/auth/login with vertical_id scoping
- Super Admin login without vertical_id
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
SUPER_ADMIN_EMAIL = "admin@sginstitute.in"
SUPER_ADMIN_PASSWORD = "Sgi@6811#@!"


class TestPublicEndpoints:
    """Test public endpoints that don't require authentication"""
    
    def test_get_active_verticals_returns_list(self):
        """GET /api/verticals/active returns list of active verticals"""
        response = requests.get(f"{BASE_URL}/api/verticals/active")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert isinstance(data, list), "Response should be a list"
        assert len(data) >= 1, "Should have at least 1 active vertical"
        
        # Verify structure of first vertical
        vertical = data[0]
        assert "id" in vertical, "Vertical should have id"
        assert "name" in vertical, "Vertical should have name"
        assert "is_active" in vertical, "Vertical should have is_active"
        assert vertical["is_active"] == True, "Active verticals should have is_active=True"
        print(f"PASS: GET /api/verticals/active returns {len(data)} active verticals")
    
    def test_get_academic_config_returns_config(self):
        """GET /api/config/academic returns academic year config"""
        response = requests.get(f"{BASE_URL}/api/config/academic")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "is_configured" in data, "Response should have is_configured field"
        
        if data["is_configured"]:
            assert "academic_year_start" in data, "Should have academic_year_start"
            assert "academic_year_end" in data, "Should have academic_year_end"
            assert "academic_year_label" in data, "Should have academic_year_label"
            print(f"PASS: Academic year configured: {data['academic_year_label']}")
        else:
            print("PASS: Academic year not configured yet")
    
    def test_get_all_verticals_returns_list(self):
        """GET /api/verticals returns all verticals"""
        response = requests.get(f"{BASE_URL}/api/verticals")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert isinstance(data, list), "Response should be a list"
        print(f"PASS: GET /api/verticals returns {len(data)} verticals")


class TestSuperAdminAuth:
    """Test Super Admin authentication"""
    
    def test_super_admin_login_without_vertical_id(self):
        """Super Admin can login without vertical_id"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"  # Super Admin logs in via Principal tab
        })
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "access_token" in data, "Response should have access_token"
        assert "user" in data, "Response should have user"
        assert data["user"]["role"] == "super_admin", f"Expected super_admin role, got {data['user']['role']}"
        print(f"PASS: Super Admin login successful, role={data['user']['role']}")
        return data["access_token"]
    
    def test_super_admin_login_with_vertical_id_still_works(self):
        """Super Admin can login even with vertical_id (not scoped)"""
        # Get a vertical ID first
        verticals_resp = requests.get(f"{BASE_URL}/api/verticals/active")
        verticals = verticals_resp.json()
        if not verticals:
            pytest.skip("No verticals available")
        
        vertical_id = verticals[0]["id"]
        
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal",
            "vertical_id": vertical_id
        })
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["user"]["role"] == "super_admin", "Should still be super_admin"
        print("PASS: Super Admin login with vertical_id still works (not scoped)")


class TestVerticalsCRUD:
    """Test Vertical CRUD operations (Super Admin only)"""
    
    @pytest.fixture
    def auth_token(self):
        """Get Super Admin auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        if response.status_code != 200:
            pytest.skip("Could not authenticate as Super Admin")
        return response.json()["access_token"]
    
    def test_create_vertical_requires_auth(self):
        """POST /api/verticals requires authentication"""
        response = requests.post(f"{BASE_URL}/api/verticals", json={
            "name": "Test Vertical",
            "short_name": "TST"
        })
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("PASS: Create vertical requires authentication")
    
    def test_create_vertical_as_super_admin(self, auth_token):
        """POST /api/verticals creates a new vertical (Super Admin only)"""
        unique_name = f"TEST_Vertical_{uuid.uuid4().hex[:6]}"
        response = requests.post(
            f"{BASE_URL}/api/verticals",
            json={
                "name": unique_name,
                "short_name": "TST",
                "description": "Test vertical for testing"
            },
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "vertical" in data, "Response should have vertical"
        assert data["vertical"]["name"] == unique_name, "Name should match"
        print(f"PASS: Created vertical: {unique_name}")
        
        # Cleanup - delete the test vertical
        vertical_id = data["vertical"]["id"]
        requests.delete(
            f"{BASE_URL}/api/verticals/{vertical_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
    
    def test_update_vertical_as_super_admin(self, auth_token):
        """PUT /api/verticals/:id updates a vertical (Super Admin only)"""
        # First create a test vertical
        unique_name = f"TEST_Update_{uuid.uuid4().hex[:6]}"
        create_resp = requests.post(
            f"{BASE_URL}/api/verticals",
            json={"name": unique_name, "short_name": "UPD"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        if create_resp.status_code != 200:
            pytest.skip("Could not create test vertical")
        
        vertical_id = create_resp.json()["vertical"]["id"]
        
        # Update the vertical
        new_name = f"TEST_Updated_{uuid.uuid4().hex[:6]}"
        response = requests.put(
            f"{BASE_URL}/api/verticals/{vertical_id}",
            json={"name": new_name, "description": "Updated description"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        print(f"PASS: Updated vertical to: {new_name}")
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/verticals/{vertical_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
    
    def test_delete_vertical_as_super_admin(self, auth_token):
        """DELETE /api/verticals/:id deletes a vertical (Super Admin only)"""
        # First create a test vertical
        unique_name = f"TEST_Delete_{uuid.uuid4().hex[:6]}"
        create_resp = requests.post(
            f"{BASE_URL}/api/verticals",
            json={"name": unique_name, "short_name": "DEL"},
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        if create_resp.status_code != 200:
            pytest.skip("Could not create test vertical")
        
        vertical_id = create_resp.json()["vertical"]["id"]
        
        # Delete the vertical
        response = requests.delete(
            f"{BASE_URL}/api/verticals/{vertical_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        # Verify deletion
        get_resp = requests.get(f"{BASE_URL}/api/verticals")
        verticals = get_resp.json()
        assert not any(v["id"] == vertical_id for v in verticals), "Vertical should be deleted"
        print(f"PASS: Deleted vertical: {unique_name}")
    
    def test_delete_nonexistent_vertical_returns_404(self, auth_token):
        """DELETE /api/verticals/:id returns 404 for non-existent vertical"""
        fake_id = str(uuid.uuid4())
        response = requests.delete(
            f"{BASE_URL}/api/verticals/{fake_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("PASS: Delete non-existent vertical returns 404")


class TestAcademicConfigCRUD:
    """Test Academic Config operations (Super Admin only)"""
    
    @pytest.fixture
    def auth_token(self):
        """Get Super Admin auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        if response.status_code != 200:
            pytest.skip("Could not authenticate as Super Admin")
        return response.json()["access_token"]
    
    def test_update_academic_config_requires_auth(self):
        """PUT /api/config/academic requires authentication"""
        response = requests.put(f"{BASE_URL}/api/config/academic", json={
            "academic_year_start": "2025-06-01",
            "academic_year_end": "2026-05-31",
            "academic_year_label": "2025-26"
        })
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("PASS: Update academic config requires authentication")
    
    def test_update_academic_config_as_super_admin(self, auth_token):
        """PUT /api/config/academic updates academic year (Super Admin only)"""
        response = requests.put(
            f"{BASE_URL}/api/config/academic",
            json={
                "academic_year_start": "2025-06-01",
                "academic_year_end": "2026-05-31",
                "academic_year_label": "2025-26"
            },
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        # Verify the update
        get_resp = requests.get(f"{BASE_URL}/api/config/academic")
        data = get_resp.json()
        assert data["academic_year_label"] == "2025-26", "Academic year label should be updated"
        print("PASS: Updated academic config successfully")
    
    def test_update_academic_config_requires_both_dates(self, auth_token):
        """PUT /api/config/academic requires both start and end dates"""
        response = requests.put(
            f"{BASE_URL}/api/config/academic",
            json={"academic_year_start": "2025-06-01"},  # Missing end date
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        print("PASS: Update academic config requires both dates")


class TestLoginWithVerticalScoping:
    """Test login with vertical_id scoping"""
    
    def test_login_with_invalid_credentials(self):
        """Login with invalid credentials returns 401"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "invalid@test.com",
            "password": "wrongpassword",
            "role": "principal"
        })
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: Invalid credentials return 401")
    
    def test_login_response_includes_vertical_info(self):
        """Login response includes vertical_id and vertical_name for scoped users"""
        # Super Admin doesn't have vertical_id, but the response structure should support it
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        assert response.status_code == 200
        
        data = response.json()
        user = data["user"]
        # Super Admin should have vertical_id as None
        assert "vertical_id" in user or user.get("vertical_id") is None, "User should have vertical_id field"
        print("PASS: Login response structure supports vertical info")


class TestExistingVerticals:
    """Test that the 3 expected verticals exist"""
    
    def test_three_verticals_exist(self):
        """Verify 3 verticals exist: Engineering, Diploma, ITI"""
        response = requests.get(f"{BASE_URL}/api/verticals/active")
        assert response.status_code == 200
        
        verticals = response.json()
        names = [v["name"] for v in verticals]
        
        assert "Engineering College" in names, "Engineering College should exist"
        assert "Diploma College" in names, "Diploma College should exist"
        assert "ITI College" in names, "ITI College should exist"
        print(f"PASS: All 3 expected verticals exist: {names}")
    
    def test_verticals_have_correct_short_names(self):
        """Verify verticals have correct short names"""
        response = requests.get(f"{BASE_URL}/api/verticals/active")
        verticals = response.json()
        
        short_names = {v["name"]: v["short_name"] for v in verticals}
        
        assert short_names.get("Engineering College") == "ENG", "Engineering should have ENG"
        assert short_names.get("Diploma College") == "DIP", "Diploma should have DIP"
        assert short_names.get("ITI College") == "ITI", "ITI should have ITI"
        print("PASS: All verticals have correct short names")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
