"""
Test suite for Dynamic Practical Batch Count feature
- ClassResponse includes practical_batch_count field
- GET /api/classes/batch-count returns batch count by branch/year/division
- PUT /api/classes/{class_id}/batch-count updates batch count (1, 2, or 3)
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestPracticalBatchCount:
    """Tests for dynamic practical batch count per class"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as HOD for testing"""
        self.session = requests.Session()
        self.session.headers.update({'Content-Type': 'application/json'})
        
        # Login as HOD
        login_resp = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "hod.computer@sgipolytechnic.ac.in",
            "password": "password",
            "role": "hod"
        })
        if login_resp.status_code == 200:
            token = login_resp.json().get('access_token')
            self.session.headers.update({'Authorization': f'Bearer {token}'})
            self.hod_token = token
        else:
            pytest.skip("HOD login failed - skipping tests")
    
    def test_class_response_includes_practical_batch_count(self):
        """Test that GET /api/classes returns practical_batch_count in ClassResponse"""
        response = self.session.get(f"{BASE_URL}/api/classes")
        
        assert response.status_code == 200, f"Failed to get classes: {response.text}"
        classes = response.json()
        
        if len(classes) > 0:
            # Verify practical_batch_count field exists in response
            first_class = classes[0]
            assert 'practical_batch_count' in first_class, "practical_batch_count field missing from ClassResponse"
            assert first_class['practical_batch_count'] in [1, 2, 3], f"Invalid batch count: {first_class['practical_batch_count']}"
            print(f"SUCCESS: Class {first_class['branch']} Y{first_class['year']} {first_class['division']} has practical_batch_count={first_class['practical_batch_count']}")
        else:
            print("No classes found - creating test class to verify schema")
            # Create a test class
            create_resp = self.session.post(f"{BASE_URL}/api/classes", json={
                "branch": "Computer",
                "year": 3,
                "division": "B",
                "practical_batch_count": 2
            })
            assert create_resp.status_code == 200, f"Failed to create class: {create_resp.text}"
            created = create_resp.json()
            assert 'practical_batch_count' in created, "practical_batch_count missing from create response"
            assert created['practical_batch_count'] == 2, f"Expected 2, got {created['practical_batch_count']}"
            print(f"SUCCESS: Created class with practical_batch_count=2")
    
    def test_get_batch_count_by_params(self):
        """Test GET /api/classes/batch-count with branch/year/division params"""
        # First get existing classes to find valid params
        classes_resp = self.session.get(f"{BASE_URL}/api/classes")
        classes = classes_resp.json()
        
        if len(classes) > 0:
            test_class = classes[0]
            branch = test_class['branch']
            year = test_class['year']
            division = test_class['division']
        else:
            # Use default values
            branch = "Computer"
            year = 1
            division = "A"
        
        response = self.session.get(f"{BASE_URL}/api/classes/batch-count", params={
            "branch": branch,
            "year": year,
            "division": division
        })
        
        assert response.status_code == 200, f"Failed to get batch count: {response.text}"
        data = response.json()
        
        assert 'practical_batch_count' in data, "practical_batch_count field missing from response"
        assert data['practical_batch_count'] in [1, 2, 3], f"Invalid batch count: {data['practical_batch_count']}"
        assert data['branch'] == branch, f"Branch mismatch: {data['branch']} != {branch}"
        assert data['year'] == year, f"Year mismatch: {data['year']} != {year}"
        assert data['division'] == division, f"Division mismatch: {data['division']} != {division}"
        
        print(f"SUCCESS: GET /api/classes/batch-count returns practical_batch_count={data['practical_batch_count']} for {branch} Y{year} {division}")
    
    def test_get_batch_count_nonexistent_class(self):
        """Test GET /api/classes/batch-count returns default 3 for non-existent class"""
        response = self.session.get(f"{BASE_URL}/api/classes/batch-count", params={
            "branch": "NonExistent",
            "year": 99,
            "division": "Z"
        })
        
        # Should return 200 with default batch count of 3
        assert response.status_code == 200, f"Unexpected status code: {response.status_code}"
        data = response.json()
        assert data['practical_batch_count'] == 3, f"Expected default 3, got {data['practical_batch_count']}"
        print("SUCCESS: Non-existent class returns default practical_batch_count=3")
    
    def test_update_batch_count_to_2(self):
        """Test PUT /api/classes/{class_id}/batch-count to update to 2 batches"""
        # Get or create a class
        classes_resp = self.session.get(f"{BASE_URL}/api/classes")
        classes = classes_resp.json()
        
        if len(classes) > 0:
            test_class = classes[0]
            class_id = test_class['id']
        else:
            # Create test class
            create_resp = self.session.post(f"{BASE_URL}/api/classes", json={
                "branch": "Computer",
                "year": 3,
                "division": "A",
                "practical_batch_count": 3
            })
            assert create_resp.status_code == 200, f"Failed to create class: {create_resp.text}"
            class_id = create_resp.json()['id']
        
        # Update batch count to 2
        response = self.session.put(f"{BASE_URL}/api/classes/{class_id}/batch-count", params={"batch_count": 2})
        
        assert response.status_code == 200, f"Failed to update batch count: {response.text}"
        data = response.json()
        assert data['practical_batch_count'] == 2, f"Expected 2, got {data['practical_batch_count']}"
        assert data['class_id'] == class_id, "Class ID mismatch"
        print(f"SUCCESS: Updated batch count to 2 for class {class_id}")
        
        # Verify by getting class again
        verify_resp = self.session.get(f"{BASE_URL}/api/classes/{class_id}")
        assert verify_resp.status_code == 200
        assert verify_resp.json()['practical_batch_count'] == 2, "Batch count not persisted"
        print("SUCCESS: Verified batch count persisted correctly")
    
    def test_update_batch_count_to_1(self):
        """Test PUT /api/classes/{class_id}/batch-count to update to 1 batch (all students together)"""
        # Get or create a class
        classes_resp = self.session.get(f"{BASE_URL}/api/classes")
        classes = classes_resp.json()
        
        if len(classes) > 0:
            test_class = classes[0]
            class_id = test_class['id']
        else:
            pytest.skip("No classes available for testing")
        
        # Update batch count to 1
        response = self.session.put(f"{BASE_URL}/api/classes/{class_id}/batch-count", params={"batch_count": 1})
        
        assert response.status_code == 200, f"Failed to update batch count: {response.text}"
        data = response.json()
        assert data['practical_batch_count'] == 1, f"Expected 1, got {data['practical_batch_count']}"
        print(f"SUCCESS: Updated batch count to 1 for class {class_id}")
    
    def test_update_batch_count_to_3(self):
        """Test PUT /api/classes/{class_id}/batch-count to update to 3 batches (A, B, C)"""
        classes_resp = self.session.get(f"{BASE_URL}/api/classes")
        classes = classes_resp.json()
        
        if len(classes) > 0:
            test_class = classes[0]
            class_id = test_class['id']
        else:
            pytest.skip("No classes available for testing")
        
        # Update batch count to 3
        response = self.session.put(f"{BASE_URL}/api/classes/{class_id}/batch-count", params={"batch_count": 3})
        
        assert response.status_code == 200, f"Failed to update batch count: {response.text}"
        data = response.json()
        assert data['practical_batch_count'] == 3, f"Expected 3, got {data['practical_batch_count']}"
        print(f"SUCCESS: Updated batch count to 3 (default A, B, C)")
    
    def test_update_batch_count_invalid_value(self):
        """Test PUT /api/classes/{class_id}/batch-count rejects invalid values"""
        classes_resp = self.session.get(f"{BASE_URL}/api/classes")
        classes = classes_resp.json()
        
        if len(classes) > 0:
            test_class = classes[0]
            class_id = test_class['id']
        else:
            pytest.skip("No classes available for testing")
        
        # Try to set invalid batch count (0)
        response = self.session.put(f"{BASE_URL}/api/classes/{class_id}/batch-count", params={"batch_count": 0})
        assert response.status_code == 400, f"Expected 400 for batch_count=0, got {response.status_code}"
        print("SUCCESS: batch_count=0 rejected with 400")
        
        # Try to set invalid batch count (4)
        response = self.session.put(f"{BASE_URL}/api/classes/{class_id}/batch-count", params={"batch_count": 4})
        assert response.status_code == 400, f"Expected 400 for batch_count=4, got {response.status_code}"
        print("SUCCESS: batch_count=4 rejected with 400")
    
    def test_create_class_with_batch_count(self):
        """Test creating a class with specific practical_batch_count"""
        # Create a new class with batch_count=2
        response = self.session.post(f"{BASE_URL}/api/classes", json={
            "branch": "Computer",
            "year": 2,
            "division": "B",
            "practical_batch_count": 2
        })
        
        assert response.status_code == 200, f"Failed to create class: {response.text}"
        data = response.json()
        assert data['practical_batch_count'] == 2, f"Expected batch_count=2, got {data['practical_batch_count']}"
        print(f"SUCCESS: Created class with practical_batch_count=2")
        
        # Clean up - delete the test class
        delete_resp = self.session.delete(f"{BASE_URL}/api/classes/{data['id']}")
        print(f"Cleaned up test class: {delete_resp.status_code}")
    
    def test_get_single_class_batch_count(self):
        """Test GET /api/classes/{class_id}/batch-count endpoint"""
        classes_resp = self.session.get(f"{BASE_URL}/api/classes")
        classes = classes_resp.json()
        
        if len(classes) > 0:
            test_class = classes[0]
            class_id = test_class['id']
        else:
            pytest.skip("No classes available for testing")
        
        response = self.session.get(f"{BASE_URL}/api/classes/{class_id}/batch-count")
        
        assert response.status_code == 200, f"Failed to get batch count: {response.text}"
        data = response.json()
        assert 'practical_batch_count' in data, "practical_batch_count field missing"
        assert data['class_id'] == class_id, "Class ID mismatch"
        assert data['practical_batch_count'] in [1, 2, 3], f"Invalid batch count: {data['practical_batch_count']}"
        print(f"SUCCESS: GET /api/classes/{class_id}/batch-count returns {data['practical_batch_count']}")


class TestSuperAdminBatchCount:
    """Tests for Super Admin batch count access"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as Super Admin"""
        self.session = requests.Session()
        self.session.headers.update({'Content-Type': 'application/json'})
        
        login_resp = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "superadmin@sgipolytechnic.ac.in",
            "password": "Sgi@555#@!",
            "role": "super_admin"
        })
        if login_resp.status_code == 200:
            token = login_resp.json().get('access_token')
            self.session.headers.update({'Authorization': f'Bearer {token}'})
        else:
            pytest.skip("Super Admin login failed - skipping tests")
    
    def test_super_admin_can_update_batch_count(self):
        """Test that super admin can update batch count for any class"""
        classes_resp = self.session.get(f"{BASE_URL}/api/classes")
        classes = classes_resp.json()
        
        if len(classes) > 0:
            test_class = classes[0]
            class_id = test_class['id']
        else:
            pytest.skip("No classes available for testing")
        
        # Super admin updates batch count
        response = self.session.put(f"{BASE_URL}/api/classes/{class_id}/batch-count", params={"batch_count": 2})
        
        assert response.status_code == 200, f"Super admin failed to update batch count: {response.text}"
        data = response.json()
        assert data['practical_batch_count'] == 2, f"Expected 2, got {data['practical_batch_count']}"
        print("SUCCESS: Super Admin can update batch count")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
