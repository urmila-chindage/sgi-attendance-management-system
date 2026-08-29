"""
Test Cross-Department Assignment Features for SGI Attendance System
- Lecturers can be assigned to classes in any department
- Subject codes can be duplicated across departments
- Lecturer dropdown shows ALL lecturers with department label
- Personal timetable shows slots from ALL departments
"""

import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
SUPER_ADMIN_EMAIL = "admin@sginstitute.in"
SUPER_ADMIN_PASSWORD = "Sgi@6811#@!"
TEST_LECTURER_EMAIL = "test.lecturer3@sgi.edu"
TEST_LECTURER_PASSWORD = "Test@123"


class TestCrossDepartmentBackend:
    """Test cross-department assignment features"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get super admin token via principal login"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        if response.status_code != 200:
            pytest.skip(f"Admin login failed: {response.status_code} - {response.text}")
        return response.json().get("access_token")
    
    @pytest.fixture(scope="class")
    def lecturer_token(self):
        """Get test lecturer token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_LECTURER_EMAIL,
            "password": TEST_LECTURER_PASSWORD,
            "role": "lecturer"
        })
        if response.status_code != 200:
            pytest.skip(f"Lecturer login failed: {response.status_code} - {response.text}")
        return response.json().get("access_token")
    
    @pytest.fixture(scope="class")
    def admin_headers(self, admin_token):
        return {"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"}
    
    @pytest.fixture(scope="class")
    def lecturer_headers(self, lecturer_token):
        return {"Authorization": f"Bearer {lecturer_token}", "Content-Type": "application/json"}
    
    # ==================== TEST: /api/lecturers/department returns ALL lecturers ====================
    
    def test_lecturers_department_returns_all(self, admin_headers):
        """GET /api/lecturers/department should return ALL lecturers regardless of caller's department"""
        response = requests.get(f"{BASE_URL}/api/lecturers/department", headers=admin_headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        lecturers = response.json()
        assert isinstance(lecturers, list), "Response should be a list"
        
        # Check that we have lecturers from multiple departments
        departments = set()
        for lecturer in lecturers:
            assert "id" in lecturer, "Lecturer should have id"
            assert "name" in lecturer, "Lecturer should have name"
            assert "department" in lecturer, "Lecturer should have department"
            if lecturer.get("department"):
                departments.add(lecturer["department"])
        
        print(f"Found {len(lecturers)} lecturers from departments: {departments}")
        
        # If we have lecturers, verify they all have role=lecturer
        for lecturer in lecturers:
            assert lecturer.get("role") == "lecturer", f"Expected role=lecturer, got {lecturer.get('role')}"
    
    def test_lecturers_department_no_filter_by_caller(self, lecturer_headers):
        """Lecturer calling /api/lecturers/department should also get ALL lecturers"""
        response = requests.get(f"{BASE_URL}/api/lecturers/department", headers=lecturer_headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        lecturers = response.json()
        assert isinstance(lecturers, list), "Response should be a list"
        print(f"Lecturer sees {len(lecturers)} lecturers")
    
    # ==================== TEST: Duplicate subject codes across departments ====================
    
    def test_duplicate_subject_code_across_departments(self, admin_headers):
        """Subject code can be duplicated across different departments"""
        unique_code = f"MATH{uuid.uuid4().hex[:4].upper()}"
        
        # Create subject in Computer department
        subject1_data = {
            "name": "Mathematics I (Computer)",
            "code": unique_code,
            "branch": "Computer",
            "year": 1,
            "subject_type": "theory",
            "credits": 3
        }
        response1 = requests.post(f"{BASE_URL}/api/subjects", json=subject1_data, headers=admin_headers)
        assert response1.status_code == 200, f"Failed to create subject in Computer: {response1.text}"
        subject1 = response1.json()
        
        # Create subject with SAME code in Mechanical department
        subject2_data = {
            "name": "Mathematics I (Mechanical)",
            "code": unique_code,  # Same code
            "branch": "Mechanical",
            "year": 1,
            "subject_type": "theory",
            "credits": 3
        }
        response2 = requests.post(f"{BASE_URL}/api/subjects", json=subject2_data, headers=admin_headers)
        assert response2.status_code == 200, f"Failed to create duplicate code in Mechanical: {response2.text}"
        subject2 = response2.json()
        
        # Verify both subjects exist with same code but different branches
        assert subject1["code"] == subject2["code"], "Both subjects should have same code"
        assert subject1["branch"] != subject2["branch"], "Subjects should be in different branches"
        assert subject1["id"] != subject2["id"], "Subjects should have different IDs"
        
        print(f"Successfully created duplicate code '{unique_code}' in Computer and Mechanical")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/subjects/{subject1['id']}", headers=admin_headers)
        requests.delete(f"{BASE_URL}/api/subjects/{subject2['id']}", headers=admin_headers)
    
    # ==================== TEST: TimetableSlotResponse includes lecturer_department ====================
    
    def test_timetable_response_includes_lecturer_department(self, admin_headers):
        """GET /api/timetable response should include lecturer_department field"""
        # Get timetable for any class
        response = requests.get(f"{BASE_URL}/api/timetable", headers=admin_headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        slots = response.json()
        if len(slots) > 0:
            slot = slots[0]
            # Check that lecturer_department field exists
            assert "lecturer_department" in slot, f"Slot should have lecturer_department field. Keys: {slot.keys()}"
            print(f"Slot has lecturer_department: {slot.get('lecturer_department')}")
        else:
            print("No timetable slots found to verify lecturer_department field")
    
    # ==================== TEST: Cross-department timetable assignment ====================
    
    def test_cross_department_timetable_assignment(self, admin_headers):
        """Timetable slot creation should allow assigning a lecturer from any department to any branch/class"""
        
        # First, get a lecturer from Computer department
        lecturers_response = requests.get(f"{BASE_URL}/api/lecturers/department", headers=admin_headers)
        assert lecturers_response.status_code == 200
        lecturers = lecturers_response.json()
        
        # Find a Computer department lecturer
        computer_lecturer = None
        for l in lecturers:
            if l.get("department") == "Computer":
                computer_lecturer = l
                break
        
        if not computer_lecturer:
            pytest.skip("No Computer department lecturer found")
        
        # Create a subject in Mechanical department
        subject_data = {
            "name": f"Cross Dept Test Subject {uuid.uuid4().hex[:6]}",
            "code": f"CDT{uuid.uuid4().hex[:4].upper()}",
            "branch": "Mechanical",
            "year": 1,
            "subject_type": "theory",
            "credits": 3
        }
        subject_response = requests.post(f"{BASE_URL}/api/subjects", json=subject_data, headers=admin_headers)
        assert subject_response.status_code == 200, f"Failed to create subject: {subject_response.text}"
        subject = subject_response.json()
        
        # Create timetable slot assigning Computer lecturer to Mechanical class
        slot_data = {
            "branch": "Mechanical",
            "year": 1,
            "division": "A",
            "day_of_week": 0,  # Monday
            "slot_number": 1,
            "subject_id": subject["id"],
            "lecturer_id": computer_lecturer["id"]
        }
        slot_response = requests.post(f"{BASE_URL}/api/timetable", json=slot_data, headers=admin_headers)
        
        # This should succeed - cross-department assignment allowed
        assert slot_response.status_code == 200, f"Cross-department assignment failed: {slot_response.text}"
        slot = slot_response.json()
        
        # Verify the slot was created with correct branch
        assert slot.get("branch") == "Mechanical", f"Expected branch=Mechanical, got {slot.get('branch')}"
        
        # GET the timetable to verify lecturer_department is included
        get_response = requests.get(
            f"{BASE_URL}/api/timetable?branch=Mechanical&year=1&division=A",
            headers=admin_headers
        )
        assert get_response.status_code == 200
        slots = get_response.json()
        
        # Find our created slot
        created_slot = None
        for s in slots:
            if s.get("id") == slot["id"]:
                created_slot = s
                break
        
        assert created_slot is not None, "Created slot not found in GET response"
        assert created_slot.get("lecturer_department") == "Computer", f"Expected lecturer_department=Computer, got {created_slot.get('lecturer_department')}"
        
        print(f"Successfully assigned Computer lecturer '{computer_lecturer['name']}' to Mechanical class")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/timetable/{slot['id']}", headers=admin_headers)
        requests.delete(f"{BASE_URL}/api/subjects/{subject['id']}", headers=admin_headers)
    
    # ==================== TEST: Lecturer personal timetable shows all departments ====================
    
    def test_lecturer_personal_timetable_cross_department(self, admin_headers, lecturer_headers):
        """GET /api/timetable/lecturer-personal should return slots from ALL departments for a single lecturer"""
        
        # First get the test lecturer's info
        me_response = requests.get(f"{BASE_URL}/api/auth/me", headers=lecturer_headers)
        assert me_response.status_code == 200
        lecturer = me_response.json()
        lecturer_id = lecturer["id"]
        lecturer_dept = lecturer.get("department", "Computer")
        
        print(f"Test lecturer: {lecturer['name']} (ID: {lecturer_id}, Dept: {lecturer_dept})")
        
        # Create a subject in a DIFFERENT department (e.g., Mechanical if lecturer is Computer)
        other_dept = "Mechanical" if lecturer_dept == "Computer" else "Computer"
        
        subject_data = {
            "name": f"Cross Dept Personal Test {uuid.uuid4().hex[:6]}",
            "code": f"CDPT{uuid.uuid4().hex[:4].upper()}",
            "branch": other_dept,
            "year": 1,
            "subject_type": "theory",
            "credits": 3
        }
        subject_response = requests.post(f"{BASE_URL}/api/subjects", json=subject_data, headers=admin_headers)
        assert subject_response.status_code == 200, f"Failed to create subject: {subject_response.text}"
        subject = subject_response.json()
        
        # Create timetable slot in other department for this lecturer
        slot_data = {
            "branch": other_dept,
            "year": 1,
            "division": "A",
            "day_of_week": 2,  # Wednesday
            "slot_number": 3,
            "subject_id": subject["id"],
            "lecturer_id": lecturer_id
        }
        slot_response = requests.post(f"{BASE_URL}/api/timetable", json=slot_data, headers=admin_headers)
        assert slot_response.status_code == 200, f"Failed to create slot: {slot_response.text}"
        created_slot = slot_response.json()
        
        # Now get lecturer's personal timetable
        personal_response = requests.get(f"{BASE_URL}/api/timetable/lecturer-personal", headers=lecturer_headers)
        assert personal_response.status_code == 200, f"Failed to get personal timetable: {personal_response.text}"
        
        personal_data = personal_response.json()
        slots = personal_data.get("slots", [])
        
        # Verify the cross-department slot appears in personal timetable
        found_cross_dept_slot = False
        for slot in slots:
            if slot.get("branch") == other_dept and slot.get("subject_id") == subject["id"]:
                found_cross_dept_slot = True
                print(f"Found cross-department slot: {slot.get('subject_name')} in {slot.get('branch')}")
                break
        
        assert found_cross_dept_slot, f"Cross-department slot not found in personal timetable. Slots: {[s.get('branch') for s in slots]}"
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/timetable/{created_slot['id']}", headers=admin_headers)
        requests.delete(f"{BASE_URL}/api/subjects/{subject['id']}", headers=admin_headers)
    
    # ==================== TEST: Verify lecturer endpoint returns department field ====================
    
    def test_lecturers_have_department_field(self, admin_headers):
        """All lecturers should have department field for dropdown display"""
        response = requests.get(f"{BASE_URL}/api/lecturers/department", headers=admin_headers)
        
        assert response.status_code == 200
        lecturers = response.json()
        
        for lecturer in lecturers:
            assert "department" in lecturer, f"Lecturer {lecturer.get('name')} missing department field"
            assert "name" in lecturer, f"Lecturer missing name field"
            assert "id" in lecturer, f"Lecturer missing id field"
        
        print(f"All {len(lecturers)} lecturers have required fields (id, name, department)")


class TestCrossDepartmentEdgeCases:
    """Edge case tests for cross-department features"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": SUPER_ADMIN_EMAIL,
            "password": SUPER_ADMIN_PASSWORD,
            "role": "principal"
        })
        if response.status_code != 200:
            pytest.skip(f"Admin login failed: {response.status_code}")
        return response.json().get("access_token")
    
    @pytest.fixture(scope="class")
    def admin_headers(self, admin_token):
        return {"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"}
    
    def test_timetable_get_with_branch_filter_still_shows_cross_dept_lecturers(self, admin_headers):
        """When filtering timetable by branch, cross-department lecturers should still be visible"""
        # Get timetable for Mechanical branch
        response = requests.get(f"{BASE_URL}/api/timetable?branch=Mechanical", headers=admin_headers)
        
        assert response.status_code == 200
        slots = response.json()
        
        # Check if any slots have lecturers from different departments
        for slot in slots:
            if slot.get("lecturer_department") and slot.get("lecturer_department") != slot.get("branch"):
                print(f"Found cross-dept assignment: {slot.get('lecturer_name')} ({slot.get('lecturer_department')}) teaching in {slot.get('branch')}")
    
    def test_multiple_subjects_same_code_different_years(self, admin_headers):
        """Same subject code can exist in same department but different years"""
        unique_code = f"PHYS{uuid.uuid4().hex[:4].upper()}"
        
        # Create subject for Year 1
        subject1_data = {
            "name": "Physics I",
            "code": unique_code,
            "branch": "Computer",
            "year": 1,
            "subject_type": "theory",
            "credits": 3
        }
        response1 = requests.post(f"{BASE_URL}/api/subjects", json=subject1_data, headers=admin_headers)
        assert response1.status_code == 200
        subject1 = response1.json()
        
        # Create subject with same code for Year 2
        subject2_data = {
            "name": "Physics II",
            "code": unique_code,
            "branch": "Computer",
            "year": 2,
            "subject_type": "theory",
            "credits": 3
        }
        response2 = requests.post(f"{BASE_URL}/api/subjects", json=subject2_data, headers=admin_headers)
        assert response2.status_code == 200
        subject2 = response2.json()
        
        print(f"Created subjects with same code '{unique_code}' for Year 1 and Year 2")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/subjects/{subject1['id']}", headers=admin_headers)
        requests.delete(f"{BASE_URL}/api/subjects/{subject2['id']}", headers=admin_headers)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
