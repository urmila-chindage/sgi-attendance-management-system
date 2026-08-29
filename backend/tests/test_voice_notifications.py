"""
Voice Notifications API Tests
Tests for the voice notification system (MOCKED mode)
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestVoiceNotificationsAPI:
    """Voice Notifications endpoint tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - get auth token for HOD"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "hod.computer@sgipolytechnic.in",
            "password": "hod123",
            "role": "hod"
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        self.token = response.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_get_voice_settings(self):
        """Test GET /api/voice-notifications/settings"""
        response = requests.get(
            f"{BASE_URL}/api/voice-notifications/settings",
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify settings structure
        assert "absence_calls_enabled" in data
        assert "reminder_calls_enabled" in data
        assert "end_of_day_time" in data
        assert "reminder_delay_minutes" in data
        assert "call_language" in data
        
        # Verify default values
        assert isinstance(data["absence_calls_enabled"], bool)
        assert isinstance(data["reminder_calls_enabled"], bool)
        print(f"Voice settings: {data}")
    
    def test_update_voice_settings(self):
        """Test PUT /api/voice-notifications/settings"""
        new_settings = {
            "absence_calls_enabled": True,
            "reminder_calls_enabled": True,
            "end_of_day_time": "18:00",
            "reminder_delay_minutes": 20,
            "call_language": "english"
        }
        
        response = requests.put(
            f"{BASE_URL}/api/voice-notifications/settings",
            headers=self.headers,
            json=new_settings
        )
        assert response.status_code == 200
        
        # Verify settings were updated
        get_response = requests.get(
            f"{BASE_URL}/api/voice-notifications/settings",
            headers=self.headers
        )
        assert get_response.status_code == 200
        data = get_response.json()
        assert data["end_of_day_time"] == "18:00"
        assert data["reminder_delay_minutes"] == 20
        assert data["call_language"] == "english"
        print("Settings updated successfully")
        
        # Reset to default
        default_settings = {
            "absence_calls_enabled": True,
            "reminder_calls_enabled": True,
            "end_of_day_time": "17:30",
            "reminder_delay_minutes": 15,
            "call_language": "both"
        }
        requests.put(
            f"{BASE_URL}/api/voice-notifications/settings",
            headers=self.headers,
            json=default_settings
        )
    
    def test_get_voice_calls_history(self):
        """Test GET /api/voice-notifications/calls"""
        response = requests.get(
            f"{BASE_URL}/api/voice-notifications/calls",
            headers=self.headers,
            params={"limit": 10}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Should return a list (may be empty)
        assert isinstance(data, list)
        print(f"Call history count: {len(data)}")
    
    def test_get_pending_reminders(self):
        """Test GET /api/voice-notifications/pending-reminders"""
        response = requests.get(
            f"{BASE_URL}/api/voice-notifications/pending-reminders",
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "date" in data
        assert "current_time_ist" in data
        assert "pending_reminders" in data
        assert "total_pending" in data
        
        assert isinstance(data["pending_reminders"], list)
        assert isinstance(data["total_pending"], int)
        print(f"Pending reminders: {data['total_pending']}")
    
    def test_get_absent_today(self):
        """Test GET /api/voice-notifications/absent-today"""
        response = requests.get(
            f"{BASE_URL}/api/voice-notifications/absent-today",
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "date" in data
        assert "students_absent_all_day" in data
        assert "total_absent" in data
        
        assert isinstance(data["students_absent_all_day"], list)
        assert isinstance(data["total_absent"], int)
        print(f"Students absent all day: {data['total_absent']}")
    
    def test_trigger_absence_calls_mocked(self):
        """Test POST /api/voice-notifications/trigger-absence-calls (MOCKED)"""
        response = requests.post(
            f"{BASE_URL}/api/voice-notifications/trigger-absence-calls",
            headers=self.headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # Should return calls_made count
        assert "calls_made" in data
        print(f"Absence calls triggered (MOCKED): {data['calls_made']}")


class TestVoiceNotificationsAccessControl:
    """Test access control for voice notifications"""
    
    def test_principal_can_access(self):
        """Test Principal can access voice notifications"""
        # Login as Principal
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "principal@sgipolytechnic.in",
            "password": "principal123",
            "role": "principal"
        })
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Access voice settings
        response = requests.get(
            f"{BASE_URL}/api/voice-notifications/settings",
            headers=headers
        )
        assert response.status_code == 200
        print("Principal can access voice notifications")
    
    def test_lecturer_cannot_access(self):
        """Test Lecturer cannot access voice notifications"""
        # Login as Lecturer
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "lecturer1.computer@sgipolytechnic.in",
            "password": "lecturer123",
            "role": "lecturer"
        })
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Try to access voice settings - should be forbidden
        response = requests.get(
            f"{BASE_URL}/api/voice-notifications/settings",
            headers=headers
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("Lecturer correctly denied access to voice notifications")
    
    def test_student_cannot_access(self):
        """Test Student cannot access voice notifications"""
        # Login as Student
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "sgi2023ca001@sgipolytechnic.in",
            "password": "student123",
            "role": "student"
        })
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Try to access voice settings - should be forbidden
        response = requests.get(
            f"{BASE_URL}/api/voice-notifications/settings",
            headers=headers
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("Student correctly denied access to voice notifications")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
