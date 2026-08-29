"""
Backend API tests for new features:
- Infrastructure Management (Classroom, Laboratory, Tutorial Room, Workshop)
- Lecture Adjustment (substitute faculty when unavailable)
- Special Events (Seminar, Expert Lecture, Workshop, College Event)
"""
import pytest
import requests
import os
from datetime import datetime, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
HOD_EMAIL = "hod.computer@sgipolytechnic.in"
HOD_PASSWORD = "hod123"

class TestAuthentication:
    """Test HOD login"""
    
    def test_hod_login(self):
        """Test HOD can login successfully"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "hod"
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "access_token" in data
        assert data["user"]["role"] == "hod"
        assert data["user"]["department"] == "Computer"
        print(f"HOD login successful: {data['user']['name']}")


class TestInfrastructureManagement:
    """Test Infrastructure CRUD operations"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get auth token before each test"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "hod"
        })
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_get_infrastructure_list(self):
        """Test fetching infrastructure list"""
        response = requests.get(f"{BASE_URL}/api/infrastructure", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"Found {len(data)} infrastructure items")
    
    def test_get_infrastructure_by_type_classroom(self):
        """Test filtering infrastructure by type - Classroom"""
        response = requests.get(
            f"{BASE_URL}/api/infrastructure",
            params={"room_type": "classroom"},
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        for item in data:
            assert item["room_type"] == "classroom"
        print(f"Found {len(data)} classrooms")
    
    def test_get_infrastructure_by_type_laboratory(self):
        """Test filtering infrastructure by type - Laboratory"""
        response = requests.get(
            f"{BASE_URL}/api/infrastructure",
            params={"room_type": "laboratory"},
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        for item in data:
            assert item["room_type"] == "laboratory"
        print(f"Found {len(data)} laboratories")
    
    def test_create_infrastructure_classroom(self):
        """Test creating a new classroom"""
        room_data = {
            "name": "TEST_Room_101",
            "room_type": "classroom",
            "building": "Main Building",
            "floor": 1,
            "capacity": 60,
            "has_projector": True,
            "has_ac": False,
            "department": None
        }
        response = requests.post(
            f"{BASE_URL}/api/infrastructure",
            json=room_data,
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "TEST_Room_101"
        assert data["room_type"] == "classroom"
        assert data["capacity"] == 60
        assert data["has_projector"] == True
        assert "id" in data
        print(f"Created classroom: {data['name']} with ID: {data['id']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/infrastructure/{data['id']}", headers=self.headers)
    
    def test_create_infrastructure_laboratory(self):
        """Test creating a new laboratory"""
        room_data = {
            "name": "TEST_Computer_Lab_2",
            "room_type": "laboratory",
            "building": "Tech Block",
            "floor": 2,
            "capacity": 40,
            "has_projector": True,
            "has_ac": True,
            "department": "Computer"
        }
        response = requests.post(
            f"{BASE_URL}/api/infrastructure",
            json=room_data,
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "TEST_Computer_Lab_2"
        assert data["room_type"] == "laboratory"
        assert data["department"] == "Computer"
        print(f"Created laboratory: {data['name']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/infrastructure/{data['id']}", headers=self.headers)
    
    def test_create_infrastructure_tutorial_room(self):
        """Test creating a tutorial room"""
        room_data = {
            "name": "TEST_Tutorial_Room_1",
            "room_type": "tutorial_room",
            "building": "Main Building",
            "floor": 0,
            "capacity": 30,
            "has_projector": False,
            "has_ac": False,
            "department": None
        }
        response = requests.post(
            f"{BASE_URL}/api/infrastructure",
            json=room_data,
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["room_type"] == "tutorial_room"
        print(f"Created tutorial room: {data['name']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/infrastructure/{data['id']}", headers=self.headers)
    
    def test_create_infrastructure_workshop(self):
        """Test creating a workshop"""
        room_data = {
            "name": "TEST_Mechanical_Workshop",
            "room_type": "workshop",
            "building": "Workshop Block",
            "floor": 0,
            "capacity": 50,
            "has_projector": False,
            "has_ac": False,
            "department": "Mechanical"
        }
        response = requests.post(
            f"{BASE_URL}/api/infrastructure",
            json=room_data,
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["room_type"] == "workshop"
        print(f"Created workshop: {data['name']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/infrastructure/{data['id']}", headers=self.headers)
    
    def test_update_infrastructure(self):
        """Test updating infrastructure"""
        # First create
        room_data = {
            "name": "TEST_Room_Update",
            "room_type": "classroom",
            "building": "Old Building",
            "floor": 1,
            "capacity": 50,
            "has_projector": False,
            "has_ac": False,
            "department": None
        }
        create_response = requests.post(
            f"{BASE_URL}/api/infrastructure",
            json=room_data,
            headers=self.headers
        )
        room_id = create_response.json()["id"]
        
        # Update
        updated_data = {
            "name": "TEST_Room_Updated",
            "room_type": "classroom",
            "building": "New Building",
            "floor": 2,
            "capacity": 70,
            "has_projector": True,
            "has_ac": True,
            "department": None
        }
        update_response = requests.put(
            f"{BASE_URL}/api/infrastructure/{room_id}",
            json=updated_data,
            headers=self.headers
        )
        assert update_response.status_code == 200
        data = update_response.json()
        assert data["name"] == "TEST_Room_Updated"
        assert data["capacity"] == 70
        assert data["has_projector"] == True
        print(f"Updated infrastructure: {data['name']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/infrastructure/{room_id}", headers=self.headers)
    
    def test_delete_infrastructure(self):
        """Test deleting infrastructure"""
        # First create
        room_data = {
            "name": "TEST_Room_Delete",
            "room_type": "classroom",
            "building": "Test Building",
            "floor": 1,
            "capacity": 40,
            "has_projector": False,
            "has_ac": False,
            "department": None
        }
        create_response = requests.post(
            f"{BASE_URL}/api/infrastructure",
            json=room_data,
            headers=self.headers
        )
        room_id = create_response.json()["id"]
        
        # Delete
        delete_response = requests.delete(
            f"{BASE_URL}/api/infrastructure/{room_id}",
            headers=self.headers
        )
        assert delete_response.status_code == 200
        print(f"Deleted infrastructure: {room_id}")
        
        # Verify deletion
        get_response = requests.get(
            f"{BASE_URL}/api/infrastructure/{room_id}",
            headers=self.headers
        )
        assert get_response.status_code == 404


class TestSpecialEvents:
    """Test Special Events CRUD operations"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get auth token before each test"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "hod"
        })
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_get_special_events(self):
        """Test fetching special events list"""
        response = requests.get(f"{BASE_URL}/api/special-events", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"Found {len(data)} special events")
    
    def test_create_seminar_event(self):
        """Test creating a seminar event"""
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        event_data = {
            "title": "TEST_AI_Seminar",
            "event_type": "seminar",
            "date": tomorrow,
            "slot_numbers": [1, 2],
            "branch": "Computer",
            "year": 2,
            "division": "A",
            "room_id": None,
            "speaker_name": "Dr. Test Speaker",
            "description": "Test seminar on AI",
            "replaces_regular_lecture": True,
            "attendance_required": True
        }
        response = requests.post(
            f"{BASE_URL}/api/special-events",
            json=event_data,
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "TEST_AI_Seminar"
        assert data["event_type"] == "seminar"
        assert data["slot_numbers"] == [1, 2]
        print(f"Created seminar: {data['title']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/special-events/{data['id']}", headers=self.headers)
    
    def test_create_expert_lecture_event(self):
        """Test creating an expert lecture event"""
        tomorrow = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d")
        event_data = {
            "title": "TEST_Industry_Expert_Talk",
            "event_type": "expert_lecture",
            "date": tomorrow,
            "slot_numbers": [3, 4],
            "branch": "Computer",
            "year": 3,
            "division": None,
            "room_id": None,
            "speaker_name": "Mr. Industry Expert",
            "description": "Expert lecture on industry practices",
            "replaces_regular_lecture": True,
            "attendance_required": True
        }
        response = requests.post(
            f"{BASE_URL}/api/special-events",
            json=event_data,
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["event_type"] == "expert_lecture"
        print(f"Created expert lecture: {data['title']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/special-events/{data['id']}", headers=self.headers)
    
    def test_create_workshop_event(self):
        """Test creating a workshop event"""
        tomorrow = (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%d")
        event_data = {
            "title": "TEST_Python_Workshop",
            "event_type": "workshop",
            "date": tomorrow,
            "slot_numbers": [1, 2, 3, 4],
            "branch": "Computer",
            "year": 1,
            "division": "A",
            "room_id": None,
            "speaker_name": None,
            "description": "Hands-on Python workshop",
            "replaces_regular_lecture": True,
            "attendance_required": True
        }
        response = requests.post(
            f"{BASE_URL}/api/special-events",
            json=event_data,
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["event_type"] == "workshop"
        assert len(data["slot_numbers"]) == 4
        print(f"Created workshop: {data['title']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/special-events/{data['id']}", headers=self.headers)
    
    def test_create_college_event(self):
        """Test creating a college event (institute-wide)"""
        tomorrow = (datetime.now() + timedelta(days=4)).strftime("%Y-%m-%d")
        event_data = {
            "title": "TEST_Annual_Day",
            "event_type": "college_event",
            "date": tomorrow,
            "slot_numbers": [1, 2, 3, 4, 5, 6],
            "branch": None,  # Institute-wide
            "year": None,
            "division": None,
            "room_id": None,
            "speaker_name": None,
            "description": "Annual day celebration",
            "replaces_regular_lecture": True,
            "attendance_required": False
        }
        response = requests.post(
            f"{BASE_URL}/api/special-events",
            json=event_data,
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["event_type"] == "college_event"
        assert data["branch"] is None  # Institute-wide
        print(f"Created college event: {data['title']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/special-events/{data['id']}", headers=self.headers)
    
    def test_delete_special_event(self):
        """Test deleting a special event"""
        tomorrow = (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%d")
        event_data = {
            "title": "TEST_Event_To_Delete",
            "event_type": "seminar",
            "date": tomorrow,
            "slot_numbers": [1],
            "branch": "Computer",
            "year": 1,
            "division": "A",
            "replaces_regular_lecture": True,
            "attendance_required": True
        }
        create_response = requests.post(
            f"{BASE_URL}/api/special-events",
            json=event_data,
            headers=self.headers
        )
        event_id = create_response.json()["id"]
        
        # Delete
        delete_response = requests.delete(
            f"{BASE_URL}/api/special-events/{event_id}",
            headers=self.headers
        )
        assert delete_response.status_code == 200
        print(f"Deleted event: {event_id}")


class TestLectureAdjustments:
    """Test Lecture Adjustment operations"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get auth token before each test"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "hod"
        })
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_get_lecture_adjustments(self):
        """Test fetching lecture adjustments list"""
        response = requests.get(f"{BASE_URL}/api/lecture-adjustments", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"Found {len(data)} lecture adjustments")
    
    def test_get_lecturers_for_substitute(self):
        """Test fetching lecturers list for substitute selection"""
        response = requests.get(
            f"{BASE_URL}/api/users",
            params={"role": "lecturer"},
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        lecturers = [u for u in data if u["role"] == "lecturer"]
        print(f"Found {len(lecturers)} lecturers available for substitution")
    
    def test_get_timetable_for_adjustment(self):
        """Test fetching timetable slots for adjustment"""
        # Get timetable for Monday (day_of_week=0)
        response = requests.get(
            f"{BASE_URL}/api/timetable",
            params={
                "branch": "Computer",
                "year": 1,
                "division": "A",
                "day_of_week": 0
            },
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"Found {len(data)} timetable slots for Computer Y1 Div A on Monday")


class TestEffectiveTimetable:
    """Test effective timetable endpoint that considers adjustments and events"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Get auth token before each test"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": "hod"
        })
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_get_effective_timetable(self):
        """Test fetching effective timetable for a date"""
        today = datetime.now().strftime("%Y-%m-%d")
        response = requests.get(
            f"{BASE_URL}/api/timetable/effective",
            params={
                "date": today,
                "branch": "Computer",
                "year": 1,
                "division": "A"
            },
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # Response is a dict with slots and events
        assert isinstance(data, dict)
        assert "slots" in data
        assert "events" in data
        assert "date" in data
        assert "branch" in data
        
        slots = data["slots"]
        assert isinstance(slots, list)
        print(f"Effective timetable has {len(slots)} slots for today")
        
        # Check slot types
        for slot in slots:
            assert "slot_number" in slot
            assert "type" in slot
            assert slot["type"] in ["regular", "adjusted", "event"]
            print(f"  Slot {slot['slot_number']}: {slot['type']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
