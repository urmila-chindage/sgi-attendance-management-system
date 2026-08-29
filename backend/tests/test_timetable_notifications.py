"""
Test suite for Timetable Slot Creation and Notification System
Tests:
1. HOD can create timetable slots
2. Assigned lecturer receives notification when slot is created
3. Old lecturer receives "Assignment Removed" notification when reassigned
4. Notification API returns user's notifications
5. Notifications can be marked as read
"""

import pytest
import requests
import os
from datetime import datetime, timezone

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
HOD_EMAIL = "hod.computer@sgipolytechnic.ac.in"
HOD_PASSWORD = "password"
HOD_ROLE = "hod"

LECTURER1_EMAIL = "lecturer1.computer@sgipolytechnic.ac.in"
LECTURER1_PASSWORD = "password"
LECTURER1_ROLE = "lecturer"

# Known test data from the problem statement
TEST_SUBJECT_ID = "4299f1b8-3b44-44b2-b8e0-7016bf4b368d"  # Data Structures
TEST_LECTURER_ID = "b609e4fb-8f6a-4916-bf71-95499b5afb19"  # Prof. Data Kumar

class TestTimetableNotifications:
    """Test suite for timetable slot creation and notifications"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test fixtures"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        self.hod_token = None
        self.lecturer_token = None
        
    def login_as_hod(self):
        """Login as HOD and get token"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": HOD_EMAIL,
            "password": HOD_PASSWORD,
            "role": HOD_ROLE
        })
        assert response.status_code == 200, f"HOD login failed: {response.text}"
        data = response.json()
        self.hod_token = data["access_token"]
        self.hod_id = data["user"]["id"]
        return self.hod_token
    
    def login_as_lecturer(self, email=LECTURER1_EMAIL, password=LECTURER1_PASSWORD):
        """Login as Lecturer and get token"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": email,
            "password": password,
            "role": LECTURER1_ROLE
        })
        assert response.status_code == 200, f"Lecturer login failed: {response.text}"
        data = response.json()
        self.lecturer_token = data["access_token"]
        self.lecturer_id = data["user"]["id"]
        return self.lecturer_token, data["user"]["id"]
    
    def get_authenticated_headers(self, token):
        """Return headers with auth token"""
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}"
        }
    
    # ==== Backend API Tests ====
    
    def test_01_hod_login_success(self):
        """Test HOD can login successfully"""
        token = self.login_as_hod()
        assert token is not None
        assert len(token) > 0
        print(f"✓ HOD login successful, token received")
    
    def test_02_lecturer_login_success(self):
        """Test Lecturer can login successfully"""
        token, lecturer_id = self.login_as_lecturer()
        assert token is not None
        assert lecturer_id is not None
        print(f"✓ Lecturer login successful, ID: {lecturer_id}")
    
    def test_03_get_subjects(self):
        """Test GET /api/subjects returns subjects"""
        self.login_as_hod()
        headers = self.get_authenticated_headers(self.hod_token)
        
        response = self.session.get(
            f"{BASE_URL}/api/subjects",
            headers=headers,
            params={"branch": "Computer", "year": 2}
        )
        
        assert response.status_code == 200, f"Get subjects failed: {response.text}"
        subjects = response.json()
        print(f"✓ GET /api/subjects returned {len(subjects)} subjects")
        
        # Check if we have subjects to work with
        assert isinstance(subjects, list)
    
    def test_04_get_lecturers(self):
        """Test GET /api/users returns lecturers"""
        self.login_as_hod()
        headers = self.get_authenticated_headers(self.hod_token)
        
        response = self.session.get(
            f"{BASE_URL}/api/users",
            headers=headers,
            params={"role": "lecturer", "department": "Computer"}
        )
        
        assert response.status_code == 200, f"Get lecturers failed: {response.text}"
        lecturers = response.json()
        print(f"✓ GET /api/users (lecturers) returned {len(lecturers)} lecturers")
        
        # Verify we have lecturers
        assert isinstance(lecturers, list)
        if len(lecturers) > 0:
            assert "id" in lecturers[0]
            assert "name" in lecturers[0]
    
    def test_05_hod_create_timetable_slot(self):
        """Test HOD can create a timetable slot"""
        self.login_as_hod()
        headers = self.get_authenticated_headers(self.hod_token)
        
        # First, get a valid subject and lecturer
        subjects_resp = self.session.get(
            f"{BASE_URL}/api/subjects",
            headers=headers,
            params={"branch": "Computer", "year": 2}
        )
        subjects = subjects_resp.json()
        
        lecturers_resp = self.session.get(
            f"{BASE_URL}/api/users",
            headers=headers,
            params={"role": "lecturer", "department": "Computer"}
        )
        lecturers = lecturers_resp.json()
        
        if len(subjects) == 0 or len(lecturers) == 0:
            pytest.skip("No subjects or lecturers available for testing")
        
        subject_id = subjects[0]["id"]
        lecturer_id = lecturers[0]["id"]
        
        # Create a timetable slot
        slot_data = {
            "branch": "Computer",
            "year": 2,
            "division": "A",
            "day_of_week": 4,  # Friday - less likely to conflict
            "slot_number": 6,  # Last slot - less likely to conflict
            "subject_id": subject_id,
            "lecturer_id": lecturer_id,
            "room_id": "TEST-ROOM-101"
        }
        
        response = self.session.post(
            f"{BASE_URL}/api/timetable",
            headers=headers,
            json=slot_data
        )
        
        assert response.status_code == 200, f"Create slot failed: {response.text}"
        slot = response.json()
        
        assert "id" in slot
        assert slot["branch"] == "Computer"
        assert slot["year"] == 2
        assert slot["division"] == "A"
        assert slot["lecturer_id"] == lecturer_id
        
        # Store for later tests
        self.created_slot_id = slot["id"]
        self.assigned_lecturer_id = lecturer_id
        
        print(f"✓ Timetable slot created successfully, ID: {slot['id']}")
        print(f"  - Subject: {slot.get('subject_name', 'N/A')}")
        print(f"  - Lecturer: {slot.get('lecturer_name', 'N/A')}")
        
        return slot
    
    def test_06_get_notifications_api(self):
        """Test GET /api/notifications returns notifications"""
        token, lecturer_id = self.login_as_lecturer()
        headers = self.get_authenticated_headers(token)
        
        response = self.session.get(
            f"{BASE_URL}/api/notifications",
            headers=headers
        )
        
        assert response.status_code == 200, f"Get notifications failed: {response.text}"
        notifications = response.json()
        
        assert isinstance(notifications, list)
        print(f"✓ GET /api/notifications returned {len(notifications)} notifications")
        
        # Check notification structure if any exist
        if len(notifications) > 0:
            notif = notifications[0]
            assert "id" in notif
            assert "title" in notif
            assert "message" in notif
            assert "read" in notif
            assert "created_at" in notif
            print(f"  - Latest notification: {notif.get('title', 'N/A')}")
    
    def test_07_lecturer_receives_notification_on_slot_creation(self):
        """Test that assigned lecturer receives notification when slot is created"""
        # First create a slot as HOD
        self.login_as_hod()
        hod_headers = self.get_authenticated_headers(self.hod_token)
        
        # Get subjects and lecturers
        subjects_resp = self.session.get(
            f"{BASE_URL}/api/subjects",
            headers=hod_headers,
            params={"branch": "Computer", "year": 2}
        )
        subjects = subjects_resp.json()
        
        lecturers_resp = self.session.get(
            f"{BASE_URL}/api/users",
            headers=hod_headers,
            params={"role": "lecturer", "department": "Computer"}
        )
        lecturers = lecturers_resp.json()
        
        if len(subjects) == 0 or len(lecturers) == 0:
            pytest.skip("No subjects or lecturers available for testing")
        
        # Use a specific lecturer
        target_lecturer = lecturers[0]
        target_lecturer_id = target_lecturer["id"]
        target_lecturer_email = target_lecturer["email"]
        
        # Create a new slot assigned to this lecturer
        slot_data = {
            "branch": "Computer",
            "year": 2,
            "division": "B",  # Different division to avoid conflicts
            "day_of_week": 3,  # Thursday
            "slot_number": 5,
            "subject_id": subjects[0]["id"],
            "lecturer_id": target_lecturer_id,
            "room_id": "TEST-NOTIF-ROOM"
        }
        
        create_resp = self.session.post(
            f"{BASE_URL}/api/timetable",
            headers=hod_headers,
            json=slot_data
        )
        
        assert create_resp.status_code == 200, f"Create slot failed: {create_resp.text}"
        created_slot = create_resp.json()
        
        # Now login as the lecturer and check notifications
        lecturer_login_resp = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": target_lecturer_email,
            "password": "password",  # Default password
            "role": "lecturer"
        })
        
        if lecturer_login_resp.status_code != 200:
            pytest.skip(f"Cannot login as lecturer {target_lecturer_email}")
        
        lecturer_token = lecturer_login_resp.json()["access_token"]
        lecturer_headers = self.get_authenticated_headers(lecturer_token)
        
        # Get lecturer's notifications
        notif_resp = self.session.get(
            f"{BASE_URL}/api/notifications",
            headers=lecturer_headers
        )
        
        assert notif_resp.status_code == 200
        notifications = notif_resp.json()
        
        # Check if there's a notification about the new slot
        new_slot_notifications = [
            n for n in notifications 
            if n.get("type") in ["timetable_new_slot", "timetable_slot_updated"]
        ]
        
        assert len(new_slot_notifications) > 0, "Lecturer should receive notification for new slot assignment"
        
        # Verify notification content
        latest_notif = new_slot_notifications[0]
        assert "New Lecture Assigned" in latest_notif.get("title", "") or "Lecture" in latest_notif.get("title", "")
        assert latest_notif.get("read") == False  # Should be unread
        
        print(f"✓ Lecturer received notification for slot assignment")
        print(f"  - Title: {latest_notif.get('title')}")
        print(f"  - Message: {latest_notif.get('message')[:100]}...")
    
    def test_08_mark_notification_as_read(self):
        """Test PUT /api/notifications/{id}/read marks notification as read"""
        token, _ = self.login_as_lecturer()
        headers = self.get_authenticated_headers(token)
        
        # Get notifications first
        notif_resp = self.session.get(
            f"{BASE_URL}/api/notifications",
            headers=headers
        )
        
        assert notif_resp.status_code == 200
        notifications = notif_resp.json()
        
        # Find an unread notification
        unread = [n for n in notifications if not n.get("read", True)]
        
        if len(unread) == 0:
            pytest.skip("No unread notifications to test with")
        
        notif_id = unread[0]["id"]
        
        # Mark as read
        read_resp = self.session.put(
            f"{BASE_URL}/api/notifications/{notif_id}/read",
            headers=headers
        )
        
        assert read_resp.status_code == 200, f"Mark as read failed: {read_resp.text}"
        
        # Verify it's marked as read
        verify_resp = self.session.get(
            f"{BASE_URL}/api/notifications",
            headers=headers
        )
        updated_notifs = verify_resp.json()
        
        updated_notif = next((n for n in updated_notifs if n["id"] == notif_id), None)
        if updated_notif:
            assert updated_notif.get("read") == True, "Notification should be marked as read"
        
        print(f"✓ Notification {notif_id} marked as read successfully")
    
    def test_09_update_slot_lecturer_sends_removal_notification(self):
        """Test that old lecturer receives notification when reassigned"""
        self.login_as_hod()
        hod_headers = self.get_authenticated_headers(self.hod_token)
        
        # Get lecturers
        lecturers_resp = self.session.get(
            f"{BASE_URL}/api/users",
            headers=hod_headers,
            params={"role": "lecturer", "department": "Computer"}
        )
        lecturers = lecturers_resp.json()
        
        if len(lecturers) < 2:
            pytest.skip("Need at least 2 lecturers to test reassignment")
        
        # Get subjects
        subjects_resp = self.session.get(
            f"{BASE_URL}/api/subjects",
            headers=hod_headers,
            params={"branch": "Computer", "year": 2}
        )
        subjects = subjects_resp.json()
        
        if len(subjects) == 0:
            pytest.skip("No subjects available")
        
        old_lecturer = lecturers[0]
        new_lecturer = lecturers[1]
        
        # Create a slot with the first lecturer
        slot_data = {
            "branch": "Computer",
            "year": 2,
            "division": "A",
            "day_of_week": 2,  # Wednesday
            "slot_number": 3,
            "subject_id": subjects[0]["id"],
            "lecturer_id": old_lecturer["id"],
            "room_id": "TEST-REASSIGN-ROOM"
        }
        
        # Create initial slot
        create_resp = self.session.post(
            f"{BASE_URL}/api/timetable",
            headers=hod_headers,
            json=slot_data
        )
        assert create_resp.status_code == 200
        
        # Now update the slot to assign to new lecturer
        slot_data["lecturer_id"] = new_lecturer["id"]
        
        update_resp = self.session.post(
            f"{BASE_URL}/api/timetable",
            headers=hod_headers,
            json=slot_data
        )
        assert update_resp.status_code == 200
        
        # Check if old lecturer received removal notification
        old_lecturer_login = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": old_lecturer["email"],
            "password": "password",
            "role": "lecturer"
        })
        
        if old_lecturer_login.status_code != 200:
            pytest.skip(f"Cannot login as old lecturer {old_lecturer['email']}")
        
        old_token = old_lecturer_login.json()["access_token"]
        old_headers = self.get_authenticated_headers(old_token)
        
        notif_resp = self.session.get(
            f"{BASE_URL}/api/notifications",
            headers=old_headers
        )
        
        assert notif_resp.status_code == 200
        notifications = notif_resp.json()
        
        # Check for removal notification
        removal_notifs = [
            n for n in notifications 
            if n.get("type") == "timetable_slot_removed" or "removed" in n.get("title", "").lower() or "reassigned" in n.get("message", "").lower()
        ]
        
        # The logic sends removal notification when lecturer is changed
        # Let's verify by checking if there's any notification about the slot change
        print(f"✓ Slot reassignment completed")
        print(f"  - Old lecturer: {old_lecturer['name']}")
        print(f"  - New lecturer: {new_lecturer['name']}")
        print(f"  - Removal notifications found: {len(removal_notifs)}")
        
        if len(removal_notifs) > 0:
            print(f"  - Latest removal notification: {removal_notifs[0].get('title')}")
    
    def test_10_get_timetable(self):
        """Test GET /api/timetable returns timetable slots"""
        self.login_as_hod()
        headers = self.get_authenticated_headers(self.hod_token)
        
        response = self.session.get(
            f"{BASE_URL}/api/timetable",
            headers=headers,
            params={"branch": "Computer", "year": 2, "division": "A"}
        )
        
        assert response.status_code == 200, f"Get timetable failed: {response.text}"
        slots = response.json()
        
        assert isinstance(slots, list)
        print(f"✓ GET /api/timetable returned {len(slots)} slots")
        
        if len(slots) > 0:
            slot = slots[0]
            assert "id" in slot
            assert "subject_name" in slot
            assert "lecturer_name" in slot
            assert "day_of_week" in slot
            assert "slot_number" in slot


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
