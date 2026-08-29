"""
Test Suite for Multi-Vertical Hierarchy Flow and CRUD Operations
Tests: Super Admin → Institute Admin → HOD → Department setup
Iteration 38 - Full hierarchy flow with edit/delete operations
"""

import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials from test_credentials.md
SUPER_ADMIN_EMAIL = "admin@sginstitute.in"
SUPER_ADMIN_PASSWORD = "Sgi@6811#@!"
INSTITUTE_ADMIN_EMAIL = "eng.admin@sginstitute.in"
INSTITUTE_ADMIN_PASSWORD = "Admin@123"
HOD_EMAIL = "sagar.chavan@sginstitute.in"
HOD_PASSWORD = "password"
ENGINEERING_VERTICAL_ID = "7ca98a0d-b526-4504-9a60-8dca48c292b8"


class TestSuperAdminLogin:
    """Test Super Admin login and access"""
    
    def test_super_admin_login_via_principal_tab(self):
        """Super Admin can login via Principal tab without vertical_id"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "access_token" in data
        assert data["user"]["role"] == "super_admin"
        print(f"✓ Super Admin login successful, role: {data['user']['role']}")


class TestInstituteAdminCRUD:
    """Test Institute Admin CRUD operations by Super Admin"""
    
    @pytest.fixture
    def super_admin_token(self):
        """Get Super Admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        assert response.status_code == 200
        return response.json()["access_token"]
    
    def test_get_institute_admins(self, super_admin_token):
        """GET /api/institute-admins returns list of admins"""
        response = requests.get(
            f"{BASE_URL}/api/institute-admins",
            headers={"Authorization": f"Bearer {super_admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Found {len(data)} Institute Admins")
        # Verify existing admin
        eng_admin = next((a for a in data if a["email"] == INSTITUTE_ADMIN_EMAIL), None)
        if eng_admin:
            assert eng_admin["vertical_name"] == "Engineering College"
            print(f"✓ Engineering Admin found: {eng_admin['name']}")
    
    def test_create_institute_admin(self, super_admin_token):
        """POST /api/institute-admins creates new admin"""
        test_email = f"test.admin.{uuid.uuid4().hex[:6]}@sginstitute.in"
        response = requests.post(
            f"{BASE_URL}/api/institute-admins",
            headers={"Authorization": f"Bearer {super_admin_token}"},
            json={
                "name": "TEST Admin",
                "email": test_email,
                "password": "TestPass@123",
                "vertical_id": ENGINEERING_VERTICAL_ID,
                "phone": "9876543210"
            }
        )
        assert response.status_code == 200, f"Create failed: {response.text}"
        data = response.json()
        assert "user_id" in data
        print(f"✓ Created Institute Admin: {test_email}")
        
        # Verify by GET
        get_response = requests.get(
            f"{BASE_URL}/api/institute-admins",
            headers={"Authorization": f"Bearer {super_admin_token}"}
        )
        admins = get_response.json()
        created = next((a for a in admins if a["email"] == test_email), None)
        assert created is not None, "Created admin not found in list"
        assert created["name"] == "TEST Admin"
        print(f"✓ Verified admin in list with ID: {created['id']}")
        
        # Cleanup - delete the test admin
        delete_response = requests.delete(
            f"{BASE_URL}/api/institute-admins/{created['id']}",
            headers={"Authorization": f"Bearer {super_admin_token}"}
        )
        assert delete_response.status_code == 200
        print(f"✓ Cleaned up test admin")
    
    def test_update_institute_admin(self, super_admin_token):
        """PUT /api/institute-admins/:id updates admin"""
        # First create a test admin
        test_email = f"test.update.{uuid.uuid4().hex[:6]}@sginstitute.in"
        create_response = requests.post(
            f"{BASE_URL}/api/institute-admins",
            headers={"Authorization": f"Bearer {super_admin_token}"},
            json={
                "name": "Original Name",
                "email": test_email,
                "password": "TestPass@123",
                "vertical_id": ENGINEERING_VERTICAL_ID
            }
        )
        assert create_response.status_code == 200
        admin_id = create_response.json()["user_id"]
        
        # Update the admin
        update_response = requests.put(
            f"{BASE_URL}/api/institute-admins/{admin_id}",
            headers={"Authorization": f"Bearer {super_admin_token}"},
            json={
                "name": "Updated Name",
                "phone": "1234567890"
            }
        )
        assert update_response.status_code == 200, f"Update failed: {update_response.text}"
        print(f"✓ PUT /api/institute-admins/{admin_id} returned 200")
        
        # Verify update by GET
        get_response = requests.get(
            f"{BASE_URL}/api/institute-admins",
            headers={"Authorization": f"Bearer {super_admin_token}"}
        )
        admins = get_response.json()
        updated = next((a for a in admins if a["id"] == admin_id), None)
        assert updated is not None
        assert updated["name"] == "Updated Name"
        assert updated["phone"] == "1234567890"
        print(f"✓ Verified admin name updated to: {updated['name']}")
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/institute-admins/{admin_id}",
            headers={"Authorization": f"Bearer {super_admin_token}"}
        )
    
    def test_delete_institute_admin(self, super_admin_token):
        """DELETE /api/institute-admins/:id deletes admin"""
        # Create a test admin
        test_email = f"test.delete.{uuid.uuid4().hex[:6]}@sginstitute.in"
        create_response = requests.post(
            f"{BASE_URL}/api/institute-admins",
            headers={"Authorization": f"Bearer {super_admin_token}"},
            json={
                "name": "To Be Deleted",
                "email": test_email,
                "password": "TestPass@123",
                "vertical_id": ENGINEERING_VERTICAL_ID
            }
        )
        assert create_response.status_code == 200
        admin_id = create_response.json()["user_id"]
        
        # Delete the admin
        delete_response = requests.delete(
            f"{BASE_URL}/api/institute-admins/{admin_id}",
            headers={"Authorization": f"Bearer {super_admin_token}"}
        )
        assert delete_response.status_code == 200
        print(f"✓ DELETE /api/institute-admins/{admin_id} returned 200")
        
        # Verify deletion
        get_response = requests.get(
            f"{BASE_URL}/api/institute-admins",
            headers={"Authorization": f"Bearer {super_admin_token}"}
        )
        admins = get_response.json()
        deleted = next((a for a in admins if a["id"] == admin_id), None)
        assert deleted is None, "Admin should be deleted"
        print(f"✓ Verified admin no longer in list")


class TestInstituteAdminLogin:
    """Test Institute Admin login flow"""
    
    def test_institute_admin_login_via_principal_tab(self):
        """Institute Admin logs in via Principal tab after selecting vertical"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": INSTITUTE_ADMIN_EMAIL,
            "password": INSTITUTE_ADMIN_PASSWORD,
            "role": "principal",
            "vertical_id": ENGINEERING_VERTICAL_ID
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "access_token" in data
        assert data["user"]["role"] == "institute_admin"
        assert data["user"]["vertical_id"] == ENGINEERING_VERTICAL_ID
        assert data["user"]["vertical_name"] == "Engineering College"
        print(f"✓ Institute Admin login successful")
        print(f"  Role: {data['user']['role']}")
        print(f"  Vertical: {data['user']['vertical_name']}")


class TestDepartmentCRUD:
    """Test Department CRUD operations by Institute Admin"""
    
    @pytest.fixture
    def institute_admin_token(self):
        """Get Institute Admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": INSTITUTE_ADMIN_EMAIL,
            "password": INSTITUTE_ADMIN_PASSWORD,
            "role": "principal",
            "vertical_id": ENGINEERING_VERTICAL_ID
        })
        assert response.status_code == 200
        return response.json()["access_token"]
    
    def test_get_departments(self, institute_admin_token):
        """GET /api/institute/departments returns departments for vertical"""
        response = requests.get(
            f"{BASE_URL}/api/institute/departments",
            headers={"Authorization": f"Bearer {institute_admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Found {len(data)} departments")
        # Check for existing departments
        dept_names = [d["name"] for d in data]
        if "Computer Engineering" in dept_names:
            print(f"✓ Computer Engineering department exists")
        if "Mechanical Engineering" in dept_names:
            print(f"✓ Mechanical Engineering department exists")
    
    def test_create_department(self, institute_admin_token):
        """POST /api/institute/departments creates new department"""
        test_dept_name = f"TEST Dept {uuid.uuid4().hex[:6]}"
        response = requests.post(
            f"{BASE_URL}/api/institute/departments",
            headers={"Authorization": f"Bearer {institute_admin_token}"},
            json={"name": test_dept_name}
        )
        assert response.status_code == 200, f"Create failed: {response.text}"
        data = response.json()
        assert "department" in data
        dept_id = data["department"]["id"]
        print(f"✓ Created department: {test_dept_name}")
        
        # Verify by GET
        get_response = requests.get(
            f"{BASE_URL}/api/institute/departments",
            headers={"Authorization": f"Bearer {institute_admin_token}"}
        )
        depts = get_response.json()
        created = next((d for d in depts if d["name"] == test_dept_name), None)
        assert created is not None
        print(f"✓ Verified department in list")
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/institute/departments/{dept_id}",
            headers={"Authorization": f"Bearer {institute_admin_token}"}
        )
    
    def test_update_department(self, institute_admin_token):
        """PUT /api/institute/departments/:id updates department name"""
        # Create test department
        test_dept_name = f"TEST Update {uuid.uuid4().hex[:6]}"
        create_response = requests.post(
            f"{BASE_URL}/api/institute/departments",
            headers={"Authorization": f"Bearer {institute_admin_token}"},
            json={"name": test_dept_name}
        )
        assert create_response.status_code == 200
        dept_id = create_response.json()["department"]["id"]
        
        # Update department
        new_name = f"UPDATED {uuid.uuid4().hex[:6]}"
        update_response = requests.put(
            f"{BASE_URL}/api/institute/departments/{dept_id}",
            headers={"Authorization": f"Bearer {institute_admin_token}"},
            json={"name": new_name}
        )
        assert update_response.status_code == 200
        print(f"✓ PUT /api/institute/departments/{dept_id} returned 200")
        
        # Verify update
        get_response = requests.get(
            f"{BASE_URL}/api/institute/departments",
            headers={"Authorization": f"Bearer {institute_admin_token}"}
        )
        depts = get_response.json()
        updated = next((d for d in depts if d["id"] == dept_id), None)
        assert updated is not None
        assert updated["name"] == new_name
        print(f"✓ Verified department name updated to: {new_name}")
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/institute/departments/{dept_id}",
            headers={"Authorization": f"Bearer {institute_admin_token}"}
        )
    
    def test_delete_department(self, institute_admin_token):
        """DELETE /api/institute/departments/:id deletes department"""
        # Create test department
        test_dept_name = f"TEST Delete {uuid.uuid4().hex[:6]}"
        create_response = requests.post(
            f"{BASE_URL}/api/institute/departments",
            headers={"Authorization": f"Bearer {institute_admin_token}"},
            json={"name": test_dept_name}
        )
        assert create_response.status_code == 200
        dept_id = create_response.json()["department"]["id"]
        
        # Delete department
        delete_response = requests.delete(
            f"{BASE_URL}/api/institute/departments/{dept_id}",
            headers={"Authorization": f"Bearer {institute_admin_token}"}
        )
        assert delete_response.status_code == 200
        print(f"✓ DELETE /api/institute/departments/{dept_id} returned 200")
        
        # Verify deletion
        get_response = requests.get(
            f"{BASE_URL}/api/institute/departments",
            headers={"Authorization": f"Bearer {institute_admin_token}"}
        )
        depts = get_response.json()
        deleted = next((d for d in depts if d["id"] == dept_id), None)
        assert deleted is None
        print(f"✓ Verified department deleted")


class TestHODCRUD:
    """Test HOD CRUD operations by Institute Admin"""
    
    @pytest.fixture
    def institute_admin_token(self):
        """Get Institute Admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": INSTITUTE_ADMIN_EMAIL,
            "password": INSTITUTE_ADMIN_PASSWORD,
            "role": "principal",
            "vertical_id": ENGINEERING_VERTICAL_ID
        })
        assert response.status_code == 200
        return response.json()["access_token"]
    
    def test_get_hods(self, institute_admin_token):
        """GET /api/institute/hods returns HODs for vertical"""
        response = requests.get(
            f"{BASE_URL}/api/institute/hods",
            headers={"Authorization": f"Bearer {institute_admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Found {len(data)} HODs")
        # Check for existing HOD
        sagar = next((h for h in data if h["email"] == HOD_EMAIL), None)
        if sagar:
            print(f"✓ Found HOD: {sagar['name']} - {sagar['department']}")
    
    def test_create_hod(self, institute_admin_token):
        """POST /api/institute/hods creates new HOD"""
        test_email = f"test.hod.{uuid.uuid4().hex[:6]}@sginstitute.in"
        response = requests.post(
            f"{BASE_URL}/api/institute/hods",
            headers={"Authorization": f"Bearer {institute_admin_token}"},
            json={
                "name": "TEST HOD",
                "email": test_email,
                "password": "TestHod@123",
                "department": "Computer Engineering",
                "phone": "9876543210"
            }
        )
        assert response.status_code == 200, f"Create failed: {response.text}"
        data = response.json()
        assert "user_id" in data
        hod_id = data["user_id"]
        print(f"✓ Created HOD: {test_email}")
        
        # Verify by GET
        get_response = requests.get(
            f"{BASE_URL}/api/institute/hods",
            headers={"Authorization": f"Bearer {institute_admin_token}"}
        )
        hods = get_response.json()
        created = next((h for h in hods if h["email"] == test_email), None)
        assert created is not None
        assert created["department"] == "Computer Engineering"
        print(f"✓ Verified HOD in list")
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/institute/hods/{hod_id}",
            headers={"Authorization": f"Bearer {institute_admin_token}"}
        )
    
    def test_update_hod(self, institute_admin_token):
        """PUT /api/institute/hods/:id updates HOD"""
        # Create test HOD
        test_email = f"test.update.hod.{uuid.uuid4().hex[:6]}@sginstitute.in"
        create_response = requests.post(
            f"{BASE_URL}/api/institute/hods",
            headers={"Authorization": f"Bearer {institute_admin_token}"},
            json={
                "name": "Original HOD Name",
                "email": test_email,
                "password": "TestHod@123",
                "department": "Computer Engineering"
            }
        )
        assert create_response.status_code == 200
        hod_id = create_response.json()["user_id"]
        
        # Update HOD
        update_response = requests.put(
            f"{BASE_URL}/api/institute/hods/{hod_id}",
            headers={"Authorization": f"Bearer {institute_admin_token}"},
            json={
                "name": "Updated HOD Name",
                "department": "Mechanical Engineering",
                "phone": "1234567890"
            }
        )
        assert update_response.status_code == 200, f"Update failed: {update_response.text}"
        print(f"✓ PUT /api/institute/hods/{hod_id} returned 200")
        
        # Verify update
        get_response = requests.get(
            f"{BASE_URL}/api/institute/hods",
            headers={"Authorization": f"Bearer {institute_admin_token}"}
        )
        hods = get_response.json()
        updated = next((h for h in hods if h["id"] == hod_id), None)
        assert updated is not None
        assert updated["name"] == "Updated HOD Name"
        assert updated["department"] == "Mechanical Engineering"
        assert updated["phone"] == "1234567890"
        print(f"✓ Verified HOD updated: name={updated['name']}, dept={updated['department']}")
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/institute/hods/{hod_id}",
            headers={"Authorization": f"Bearer {institute_admin_token}"}
        )
    
    def test_delete_hod(self, institute_admin_token):
        """DELETE /api/institute/hods/:id deletes HOD"""
        # Create test HOD
        test_email = f"test.delete.hod.{uuid.uuid4().hex[:6]}@sginstitute.in"
        create_response = requests.post(
            f"{BASE_URL}/api/institute/hods",
            headers={"Authorization": f"Bearer {institute_admin_token}"},
            json={
                "name": "To Be Deleted HOD",
                "email": test_email,
                "password": "TestHod@123",
                "department": "Computer Engineering"
            }
        )
        assert create_response.status_code == 200
        hod_id = create_response.json()["user_id"]
        
        # Delete HOD
        delete_response = requests.delete(
            f"{BASE_URL}/api/institute/hods/{hod_id}",
            headers={"Authorization": f"Bearer {institute_admin_token}"}
        )
        assert delete_response.status_code == 200
        print(f"✓ DELETE /api/institute/hods/{hod_id} returned 200")
        
        # Verify deletion
        get_response = requests.get(
            f"{BASE_URL}/api/institute/hods",
            headers={"Authorization": f"Bearer {institute_admin_token}"}
        )
        hods = get_response.json()
        deleted = next((h for h in hods if h["id"] == hod_id), None)
        assert deleted is None
        print(f"✓ Verified HOD deleted")


class TestHODLogin:
    """Test HOD login flow"""
    
    def test_hod_login_via_hod_tab(self):
        """HOD logs in via HOD tab after selecting vertical"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "hod",
            "vertical_id": ENGINEERING_VERTICAL_ID
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "access_token" in data
        assert data["user"]["role"] == "hod"
        assert data["user"]["vertical_id"] == ENGINEERING_VERTICAL_ID
        assert data["user"]["department"] == "Computer Engineering"
        print(f"✓ HOD login successful")
        print(f"  Name: {data['user']['name']}")
        print(f"  Department: {data['user']['department']}")
        print(f"  Vertical: {data['user']['vertical_name']}")


class TestVerticalDataScoping:
    """Test that data is properly scoped by vertical_id"""
    
    @pytest.fixture
    def super_admin_token(self):
        """Get Super Admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        return response.json()["access_token"]
    
    @pytest.fixture
    def institute_admin_token(self):
        """Get Institute Admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": INSTITUTE_ADMIN_EMAIL,
            "password": INSTITUTE_ADMIN_PASSWORD,
            "role": "principal",
            "vertical_id": ENGINEERING_VERTICAL_ID
        })
        return response.json()["access_token"]
    
    def test_institute_admin_sees_only_their_vertical_departments(self, institute_admin_token):
        """Institute Admin only sees departments from their vertical"""
        response = requests.get(
            f"{BASE_URL}/api/institute/departments",
            headers={"Authorization": f"Bearer {institute_admin_token}"}
        )
        assert response.status_code == 200
        depts = response.json()
        # All departments should have the same vertical_id
        for dept in depts:
            assert dept.get("vertical_id") == ENGINEERING_VERTICAL_ID, \
                f"Department {dept['name']} has wrong vertical_id"
        print(f"✓ All {len(depts)} departments belong to Engineering College vertical")
    
    def test_institute_admin_sees_only_their_vertical_hods(self, institute_admin_token):
        """Institute Admin only sees HODs from their vertical"""
        response = requests.get(
            f"{BASE_URL}/api/institute/hods",
            headers={"Authorization": f"Bearer {institute_admin_token}"}
        )
        assert response.status_code == 200
        hods = response.json()
        # All HODs should have the same vertical_id
        for hod in hods:
            assert hod.get("vertical_id") == ENGINEERING_VERTICAL_ID, \
                f"HOD {hod['name']} has wrong vertical_id"
        print(f"✓ All {len(hods)} HODs belong to Engineering College vertical")


class TestAccessControl:
    """Test role-based access control"""
    
    def test_unauthenticated_cannot_access_institute_admins(self):
        """Unauthenticated request to /api/institute-admins returns 403"""
        response = requests.get(f"{BASE_URL}/api/institute-admins")
        assert response.status_code in [401, 403]
        print(f"✓ Unauthenticated access denied (status: {response.status_code})")
    
    def test_hod_cannot_access_institute_admins(self):
        """HOD cannot access /api/institute-admins"""
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "hod",
            "vertical_id": ENGINEERING_VERTICAL_ID
        })
        token = login_response.json()["access_token"]
        
        response = requests.get(
            f"{BASE_URL}/api/institute-admins",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 403
        print(f"✓ HOD access to institute-admins denied (status: 403)")
    
    def test_hod_cannot_create_departments(self):
        """HOD cannot create departments (only Institute Admin can)"""
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "hod",
            "vertical_id": ENGINEERING_VERTICAL_ID
        })
        token = login_response.json()["access_token"]
        
        response = requests.post(
            f"{BASE_URL}/api/institute/departments",
            headers={"Authorization": f"Bearer {token}"},
            json={"name": "Unauthorized Dept"}
        )
        assert response.status_code == 403
        print(f"✓ HOD cannot create departments (status: 403)")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
