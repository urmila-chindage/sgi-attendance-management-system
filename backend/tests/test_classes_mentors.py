"""
Backend API tests for Classes with Subjects and Mentor-Mentee Management
Tests the P0 features: Subject management within classes and Mentor-Mentee system
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
HOD_CREDENTIALS = {
    "email": "hod.computer@sgipolytechnic.in",
    "password": "hod123",
    "role": "hod"
}

LECTURER_CREDENTIALS = {
    "email": "lecturer1.computer@sgipolytechnic.in",
    "password": "lecturer123",
    "role": "lecturer"
}


@pytest.fixture(scope="module")
def api_client():
    """Shared requests session"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session


@pytest.fixture(scope="module")
def hod_token(api_client):
    """Get HOD authentication token"""
    response = api_client.post(f"{BASE_URL}/api/auth/login", json=HOD_CREDENTIALS)
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip("HOD authentication failed - skipping authenticated tests")


@pytest.fixture(scope="module")
def lecturer_token(api_client):
    """Get Lecturer authentication token"""
    response = api_client.post(f"{BASE_URL}/api/auth/login", json=LECTURER_CREDENTIALS)
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip("Lecturer authentication failed - skipping authenticated tests")


@pytest.fixture(scope="module")
def hod_client(api_client, hod_token):
    """Session with HOD auth header"""
    api_client.headers.update({"Authorization": f"Bearer {hod_token}"})
    return api_client


class TestAuthentication:
    """Authentication endpoint tests"""
    
    def test_hod_login_success(self, api_client):
        """Test HOD login with valid credentials"""
        response = api_client.post(f"{BASE_URL}/api/auth/login", json=HOD_CREDENTIALS)
        assert response.status_code == 200
        
        data = response.json()
        assert "access_token" in data
        assert "user" in data
        assert data["user"]["email"] == HOD_CREDENTIALS["email"]
        assert data["user"]["role"] == "hod"
        assert data["user"]["department"] == "Computer"
    
    def test_lecturer_login_success(self, api_client):
        """Test Lecturer login with valid credentials"""
        response = api_client.post(f"{BASE_URL}/api/auth/login", json=LECTURER_CREDENTIALS)
        assert response.status_code == 200
        
        data = response.json()
        assert "access_token" in data
        assert "user" in data
        assert data["user"]["email"] == LECTURER_CREDENTIALS["email"]
        assert data["user"]["role"] == "lecturer"
    
    def test_login_missing_role(self, api_client):
        """Test login fails without role field"""
        response = api_client.post(f"{BASE_URL}/api/auth/login", json={
            "email": "hod.computer@sgipolytechnic.in",
            "password": "hod123"
        })
        assert response.status_code == 422  # Validation error


class TestClassesWithSubjects:
    """Tests for Classes API with subject management"""
    
    def test_get_classes_returns_subjects(self, api_client, hod_token):
        """Test GET /api/classes returns classes with subjects"""
        api_client.headers.update({"Authorization": f"Bearer {hod_token}"})
        response = api_client.get(f"{BASE_URL}/api/classes")
        
        assert response.status_code == 200
        classes = response.json()
        assert isinstance(classes, list)
        assert len(classes) > 0
        
        # Verify class structure
        first_class = classes[0]
        assert "id" in first_class
        assert "branch" in first_class
        assert "year" in first_class
        assert "division" in first_class
        assert "student_count" in first_class
        assert "subjects" in first_class
        
        # Verify subjects structure
        if first_class["subjects"]:
            subject = first_class["subjects"][0]
            assert "id" in subject
            assert "name" in subject
            assert "code" in subject
            assert "subject_type" in subject
            assert subject["subject_type"] in ["theory", "practical"]
            assert "credits" in subject
    
    def test_subjects_have_correct_types(self, api_client, hod_token):
        """Test subjects have theory (1hr) or practical (2hr) types"""
        api_client.headers.update({"Authorization": f"Bearer {hod_token}"})
        response = api_client.get(f"{BASE_URL}/api/classes")
        
        assert response.status_code == 200
        classes = response.json()
        
        theory_found = False
        practical_found = False
        
        for cls in classes:
            for subject in cls.get("subjects", []):
                if subject["subject_type"] == "theory":
                    theory_found = True
                elif subject["subject_type"] == "practical":
                    practical_found = True
        
        assert theory_found, "No theory subjects found"
        assert practical_found, "No practical subjects found"
    
    def test_add_subject_to_class(self, api_client, hod_token):
        """Test adding a subject to an existing class"""
        api_client.headers.update({"Authorization": f"Bearer {hod_token}"})
        
        # Get a class ID
        classes_response = api_client.get(f"{BASE_URL}/api/classes")
        assert classes_response.status_code == 200
        classes = classes_response.json()
        assert len(classes) > 0
        class_id = classes[0]["id"]
        
        # Add a test subject
        subject_data = {
            "name": "TEST_Python Programming",
            "code": "TEST_PY101",
            "subject_type": "theory",
            "credits": 3
        }
        
        response = api_client.post(
            f"{BASE_URL}/api/classes/{class_id}/subjects",
            json=subject_data
        )
        
        assert response.status_code == 200
        created_subject = response.json()
        assert created_subject["name"] == subject_data["name"]
        assert created_subject["code"] == subject_data["code"]
        assert created_subject["subject_type"] == "theory"
        assert "id" in created_subject
        
        # Cleanup - delete the test subject
        delete_response = api_client.delete(f"{BASE_URL}/api/subjects/{created_subject['id']}")
        assert delete_response.status_code == 200
    
    def test_add_practical_subject_to_class(self, api_client, hod_token):
        """Test adding a practical subject (2hr type) to a class"""
        api_client.headers.update({"Authorization": f"Bearer {hod_token}"})
        
        # Get a class ID
        classes_response = api_client.get(f"{BASE_URL}/api/classes")
        class_id = classes_response.json()[0]["id"]
        
        # Add a practical subject
        subject_data = {
            "name": "TEST_Python Lab",
            "code": "TEST_PYL101",
            "subject_type": "practical",
            "credits": 2
        }
        
        response = api_client.post(
            f"{BASE_URL}/api/classes/{class_id}/subjects",
            json=subject_data
        )
        
        assert response.status_code == 200
        created_subject = response.json()
        assert created_subject["subject_type"] == "practical"
        
        # Cleanup
        api_client.delete(f"{BASE_URL}/api/subjects/{created_subject['id']}")


class TestMentorBatchManagement:
    """Tests for Mentor-Mentee batch management"""
    
    def test_get_available_students(self, api_client, hod_token):
        """Test fetching available students for mentor assignment"""
        api_client.headers.update({"Authorization": f"Bearer {hod_token}"})
        
        response = api_client.get(
            f"{BASE_URL}/api/available-students-for-mentor",
            params={"branch": "Computer", "year": 1, "division": "A"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "available" in data
        assert isinstance(data["available"], list)
        
        if data["available"]:
            student = data["available"][0]
            assert "id" in student
            assert "name" in student
            assert "enrollment_no" in student
    
    def test_get_lecturers_for_mentor_selection(self, api_client, hod_token):
        """Test fetching lecturers for mentor selection"""
        api_client.headers.update({"Authorization": f"Bearer {hod_token}"})
        
        response = api_client.get(
            f"{BASE_URL}/api/users",
            params={"role": "lecturer"}
        )
        
        assert response.status_code == 200
        lecturers = response.json()
        assert isinstance(lecturers, list)
        assert len(lecturers) > 0
        
        lecturer = lecturers[0]
        assert lecturer["role"] == "lecturer"
        assert "id" in lecturer
        assert "name" in lecturer
        assert "email" in lecturer
    
    def test_create_mentor_batch(self, api_client, hod_token):
        """Test creating a mentor batch with students"""
        api_client.headers.update({"Authorization": f"Bearer {hod_token}"})
        
        # Get available students
        students_response = api_client.get(
            f"{BASE_URL}/api/available-students-for-mentor",
            params={"branch": "Computer", "year": 1, "division": "A"}
        )
        students = students_response.json()["available"]
        assert len(students) >= 3, "Need at least 3 available students for test"
        
        # Get a lecturer
        lecturers_response = api_client.get(
            f"{BASE_URL}/api/users",
            params={"role": "lecturer"}
        )
        lecturers = lecturers_response.json()
        assert len(lecturers) > 0
        lecturer_id = lecturers[0]["id"]
        
        # Create mentor batch
        batch_data = {
            "name": "TEST_Mentor Batch Alpha",
            "branch": "Computer",
            "year": 1,
            "division": "A",
            "mentor_id": lecturer_id,
            "student_ids": [s["id"] for s in students[:3]]
        }
        
        response = api_client.post(f"{BASE_URL}/api/mentor-batches", json=batch_data)
        
        assert response.status_code == 200
        batch = response.json()
        assert batch["name"] == batch_data["name"]
        assert batch["mentor_id"] == lecturer_id
        assert len(batch["students"]) == 3
        assert "mentor_name" in batch
        assert "mentor_email" in batch
        
        # Verify batch was created - GET to confirm persistence
        get_response = api_client.get(f"{BASE_URL}/api/mentor-batches/{batch['id']}")
        assert get_response.status_code == 200
        fetched_batch = get_response.json()
        assert fetched_batch["name"] == batch_data["name"]
        
        # Cleanup
        delete_response = api_client.delete(f"{BASE_URL}/api/mentor-batches/{batch['id']}")
        assert delete_response.status_code == 200
    
    def test_get_mentor_batches(self, api_client, hod_token):
        """Test fetching mentor batches"""
        api_client.headers.update({"Authorization": f"Bearer {hod_token}"})
        
        response = api_client.get(f"{BASE_URL}/api/mentor-batches")
        
        assert response.status_code == 200
        batches = response.json()
        assert isinstance(batches, list)
    
    def test_create_batch_requires_students(self, api_client, hod_token):
        """Test that creating a batch without students fails"""
        api_client.headers.update({"Authorization": f"Bearer {hod_token}"})
        
        # Get a lecturer
        lecturers_response = api_client.get(
            f"{BASE_URL}/api/users",
            params={"role": "lecturer"}
        )
        lecturer_id = lecturers_response.json()[0]["id"]
        
        # Try to create batch with empty students
        batch_data = {
            "name": "TEST_Empty Batch",
            "branch": "Computer",
            "year": 1,
            "division": "A",
            "mentor_id": lecturer_id,
            "student_ids": []
        }
        
        response = api_client.post(f"{BASE_URL}/api/mentor-batches", json=batch_data)
        # Should fail validation
        assert response.status_code in [400, 422]


class TestLecturerAccess:
    """Tests for lecturer role access"""
    
    def test_lecturer_can_view_mentor_batches(self, api_client, lecturer_token):
        """Test lecturer can view their assigned mentor batches"""
        api_client.headers.update({"Authorization": f"Bearer {lecturer_token}"})
        
        response = api_client.get(f"{BASE_URL}/api/mentor-batches")
        
        assert response.status_code == 200
        # Lecturer should only see batches where they are the mentor
        batches = response.json()
        assert isinstance(batches, list)
    
    def test_lecturer_cannot_create_mentor_batch(self, api_client, lecturer_token):
        """Test lecturer cannot create mentor batches (HOD only)"""
        api_client.headers.update({"Authorization": f"Bearer {lecturer_token}"})
        
        batch_data = {
            "name": "TEST_Unauthorized Batch",
            "branch": "Computer",
            "year": 1,
            "division": "A",
            "mentor_id": "some-id",
            "student_ids": ["student-1"]
        }
        
        response = api_client.post(f"{BASE_URL}/api/mentor-batches", json=batch_data)
        
        # Should be forbidden for lecturer
        assert response.status_code == 403


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
