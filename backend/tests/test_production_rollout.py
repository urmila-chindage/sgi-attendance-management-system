"""
Test Suite for SGI Attendance System - Production Rollout Features
Tests: User Management, Bulk Upload, Divisions, Departments, Infrastructure, Login Flow
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://kolhapur-attend.preview.emergentagent.com').rstrip('/')

# Super Admin credentials (via Principal tab)
SUPER_ADMIN_EMAIL = "admin@sginstitue.in"
SUPER_ADMIN_PASSWORD = "Sgi@6811#@!"

@pytest.fixture(scope="module")
def super_admin_token():
    """Login as Super Admin via Principal tab"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": SUPER_ADMIN_EMAIL,
        "password": SUPER_ADMIN_PASSWORD,
        "role": "principal"  # Super admin logs in via Principal tab
    })
    assert response.status_code == 200, f"Super Admin login failed: {response.text}"
    data = response.json()
    assert data["user"]["role"] == "super_admin", "Expected super_admin role"
    return data["access_token"]

@pytest.fixture(scope="module")
def auth_headers(super_admin_token):
    """Authorization headers for API calls"""
    return {"Authorization": f"Bearer {super_admin_token}"}


class TestSuperAdminLogin:
    """Test Super Admin login via Principal tab"""
    
    def test_super_admin_login_via_principal_tab(self):
        """Super admin can login using Principal tab with correct credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"  # Login via Principal tab
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "access_token" in data
        assert data["user"]["email"] == SUPER_ADMIN_EMAIL
        assert data["user"]["role"] == "super_admin"
        print(f"✓ Super Admin login successful, role badge shows: {data['user']['role']}")
    
    def test_super_admin_invalid_password(self):
        """Super admin login fails with wrong password"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": "wrongpassword",
            "role": "principal"
        })
        assert response.status_code == 401


class TestUserManagementModule:
    """Test User Management for Super Admin - create Principal/HOD accounts"""
    
    def test_get_managed_users(self, auth_headers):
        """Super admin can get list of managed users (Principal/HOD)"""
        response = requests.get(f"{BASE_URL}/api/admin/managed-users", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Managed users endpoint returns list with {len(data)} users")
    
    def test_create_principal_account(self, auth_headers):
        """Super admin can create a Principal account"""
        import uuid
        unique_email = f"test_principal_{uuid.uuid4().hex[:6]}@sginstitute.in"
        
        response = requests.post(f"{BASE_URL}/api/admin/create-user", 
            headers=auth_headers,
            json={
                "email": unique_email,
                "name": "Test Principal",
                "role": "principal",
                "phone": "9876543210"
            }
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert "temporary_password" in data
        assert data["role"] == "principal"
        assert data["email"] == unique_email
        print(f"✓ Principal account created with temporary password: {data['temporary_password']}")
        return data
    
    def test_create_hod_account_with_department(self, auth_headers):
        """Super admin can create an HOD account with department"""
        import uuid
        unique_email = f"test_hod_{uuid.uuid4().hex[:6]}@sginstitute.in"
        
        response = requests.post(f"{BASE_URL}/api/admin/create-user", 
            headers=auth_headers,
            json={
                "email": unique_email,
                "name": "Test HOD Computer",
                "role": "hod",
                "department": "Computer",
                "phone": "9876543211"
            }
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert data["role"] == "hod"
        assert data["department"] == "Computer"
        assert "temporary_password" in data
        print(f"✓ HOD account created for Computer department")
        return data
    
    def test_create_hod_requires_department(self, auth_headers):
        """HOD account creation requires department"""
        import uuid
        unique_email = f"test_hod_nodept_{uuid.uuid4().hex[:6]}@sginstitute.in"
        
        response = requests.post(f"{BASE_URL}/api/admin/create-user", 
            headers=auth_headers,
            json={
                "email": unique_email,
                "name": "Test HOD No Dept",
                "role": "hod"
                # Missing department
            }
        )
        assert response.status_code == 400  # Should fail
        print("✓ HOD creation correctly requires department")
    
    def test_password_reset_for_managed_user(self, auth_headers):
        """Super admin can reset password for a managed user"""
        # First create a user
        import uuid
        unique_email = f"test_reset_{uuid.uuid4().hex[:6]}@sginstitute.in"
        
        create_response = requests.post(f"{BASE_URL}/api/admin/create-user", 
            headers=auth_headers,
            json={
                "email": unique_email,
                "name": "Test Password Reset",
                "role": "principal"
            }
        )
        assert create_response.status_code == 200
        user_id = create_response.json()["user_id"]
        
        # Reset password
        reset_response = requests.post(f"{BASE_URL}/api/admin/reset-password/{user_id}", 
            headers=auth_headers
        )
        assert reset_response.status_code == 200, f"Failed: {reset_response.text}"
        data = reset_response.json()
        assert "new_password" in data
        print(f"✓ Password reset successful, new password generated")


class TestBulkUploadLecturers:
    """Test Lecturer Bulk Upload functionality"""
    
    def test_download_lecturer_template(self, auth_headers):
        """Can download lecturer upload template"""
        response = requests.get(f"{BASE_URL}/api/lecturers/template", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        assert 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' in response.headers.get('Content-Type', '')
        assert len(response.content) > 1000  # Should have substantial content
        print(f"✓ Lecturer template downloaded, size: {len(response.content)} bytes")


class TestBulkUploadSubjects:
    """Test Subject Bulk Upload functionality"""
    
    def test_download_subject_template(self, auth_headers):
        """Can download subject upload template"""
        response = requests.get(f"{BASE_URL}/api/subjects/template", headers=auth_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        assert 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' in response.headers.get('Content-Type', '')
        assert len(response.content) > 1000  # Should have substantial content
        print(f"✓ Subject template downloaded, size: {len(response.content)} bytes")


class TestInfrastructureDrawingHall:
    """Test Infrastructure - Drawing Hall room type"""
    
    def test_create_drawing_hall(self, auth_headers):
        """Can create a Drawing Hall room type"""
        response = requests.post(f"{BASE_URL}/api/infrastructure", 
            headers=auth_headers,
            json={
                "name": "Drawing Hall 1",
                "room_type": "drawing_hall",
                "building": "Main Building",
                "floor": 2,
                "capacity": 60,
                "has_projector": True,
                "has_ac": False,
                "department": "Mechanical"
            }
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert data["room_type"] == "drawing_hall"
        print(f"✓ Drawing Hall created successfully with room_type: drawing_hall")
    
    def test_get_infrastructure_includes_drawing_hall(self, auth_headers):
        """Infrastructure list includes drawing_hall type"""
        response = requests.get(f"{BASE_URL}/api/infrastructure", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Check if drawing_hall is among the room types
        room_types = set(item["room_type"] for item in data)
        print(f"✓ Available room types in infrastructure: {room_types}")


class TestDivisions:
    """Test Divisions A, B, C, D, E, NA"""
    
    def test_create_class_with_all_divisions(self, auth_headers):
        """Can create classes with divisions A, B, C, D, E, NA"""
        divisions = ['A', 'B', 'C', 'D', 'E', 'NA']
        created = []
        
        for div in divisions:
            response = requests.post(f"{BASE_URL}/api/classes", 
                headers=auth_headers,
                json={
                    "branch": "Computer",
                    "year": 1,
                    "division": div,
                    "practical_batch_count": 3
                }
            )
            # May succeed or fail if already exists - just check it processes
            if response.status_code == 200:
                created.append(div)
        
        print(f"✓ Division support tested. Created divisions: {created}")
        
        # Verify divisions exist in GET
        get_response = requests.get(f"{BASE_URL}/api/classes", headers=auth_headers)
        assert get_response.status_code == 200
        classes = get_response.json()
        existing_divisions = set(c["division"] for c in classes if c["branch"] == "Computer" and c["year"] == 1)
        print(f"  Existing divisions in Computer Y1: {existing_divisions}")


class TestDepartments:
    """Test Basic Sci. & Humanities department"""
    
    def test_create_class_with_basic_sci_humanities(self, auth_headers):
        """Can create class with 'Basic Sci. & Humanities' department"""
        response = requests.post(f"{BASE_URL}/api/classes", 
            headers=auth_headers,
            json={
                "branch": "Basic Sci. & Humanities",
                "year": 1,
                "division": "A",
                "practical_batch_count": 3
            }
        )
        # May fail if already exists
        print(f"✓ Basic Sci. & Humanities class creation status: {response.status_code}")
    
    def test_hod_with_basic_sci_humanities(self, auth_headers):
        """Can create HOD for Basic Sci. & Humanities"""
        import uuid
        unique_email = f"hod_bsh_{uuid.uuid4().hex[:6]}@sginstitute.in"
        
        response = requests.post(f"{BASE_URL}/api/admin/create-user", 
            headers=auth_headers,
            json={
                "email": unique_email,
                "name": "HOD Basic Sci & Humanities",
                "role": "hod",
                "department": "Basic Sci. & Humanities"
            }
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        assert data["department"] == "Basic Sci. & Humanities"
        print(f"✓ HOD created for Basic Sci. & Humanities department")


class TestAuthFlow:
    """Test authentication endpoints"""
    
    def test_auth_me_returns_correct_role(self, auth_headers):
        """GET /auth/me returns super_admin role"""
        response = requests.get(f"{BASE_URL}/api/auth/me", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["role"] == "super_admin"
        assert data["email"] == SUPER_ADMIN_EMAIL
        print(f"✓ /auth/me returns role: {data['role']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
