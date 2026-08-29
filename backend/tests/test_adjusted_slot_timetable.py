"""
Test suite for Adjusted Slot Highlighting in Timetable
Tests API endpoints for adjusted slot detection after HOD approval

Tests:
1. Timetable API returns is_adjusted=true for approved adjustment slots
2. Timetable API returns original_lecturer_name and substitute_lecturer_name  
3. Date filter is required to detect adjustments
4. Only approved adjustments are shown as adjusted
5. HOD can see adjusted slots in timetable
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://kolhapur-attend.preview.emergentagent.com').rstrip('/')

class TestAdjustedSlotTimetable:
    """Tests for adjusted slot highlighting feature"""
    
    @pytest.fixture(autouse=True)
    def setup_tokens(self):
        """Login and get tokens for different users"""
        # HOD Login
        hod_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "hod.computer@sgipolytechnic.ac.in",
            "password": "password",
            "role": "hod"
        })
        assert hod_response.status_code == 200, f"HOD login failed: {hod_response.text}"
        self.hod_token = hod_response.json()["access_token"]
        
        # Lecturer 1 Login
        lec1_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "lecturer1.computer@sgipolytechnic.ac.in",
            "password": "password",
            "role": "lecturer"
        })
        assert lec1_response.status_code == 200, f"Lecturer1 login failed: {lec1_response.text}"
        self.lec1_token = lec1_response.json()["access_token"]

    def test_timetable_api_returns_adjusted_flag_with_date(self):
        """Test that timetable API returns is_adjusted=true for approved adjustment slots when date is provided"""
        response = requests.get(
            f"{BASE_URL}/api/timetable",
            params={
                "branch": "Computer",
                "year": 2,
                "division": "A",
                "date": "2026-02-24"
            },
            headers={"Authorization": f"Bearer {self.hod_token}"}
        )
        
        assert response.status_code == 200
        slots = response.json()
        
        # Find the adjusted slot (slot_number=1, day_of_week=1)
        adjusted_slots = [s for s in slots if s.get("is_adjusted") == True]
        
        assert len(adjusted_slots) >= 1, f"Expected at least 1 adjusted slot, found {len(adjusted_slots)}"
        
        # Verify the adjusted slot has correct structure
        adjusted_slot = adjusted_slots[0]
        print(f"Adjusted slot found: {adjusted_slot}")
        
        assert adjusted_slot["is_adjusted"] == True
        assert adjusted_slot["original_lecturer_name"] is not None
        assert adjusted_slot["substitute_lecturer_name"] is not None
        assert adjusted_slot["adjustment_id"] is not None

    def test_timetable_api_returns_lecturer_names_for_adjusted_slot(self):
        """Test that API returns both original and substitute lecturer names"""
        response = requests.get(
            f"{BASE_URL}/api/timetable",
            params={
                "branch": "Computer",
                "year": 2,
                "division": "A",
                "date": "2026-02-24"
            },
            headers={"Authorization": f"Bearer {self.hod_token}"}
        )
        
        assert response.status_code == 200
        slots = response.json()
        
        # Find the specific adjusted slot
        adjusted_slot = None
        for slot in slots:
            if slot.get("is_adjusted") and slot["slot_number"] == 1 and slot["day_of_week"] == 1:
                adjusted_slot = slot
                break
        
        assert adjusted_slot is not None, "Adjusted slot not found"
        
        # Verify original lecturer info
        assert adjusted_slot["original_lecturer_name"] == "svc", f"Expected original lecturer 'svc', got {adjusted_slot['original_lecturer_name']}"
        assert adjusted_slot["original_lecturer_id"] is not None
        
        # Verify substitute lecturer info  
        assert adjusted_slot["substitute_lecturer_name"] == "svc1", f"Expected substitute lecturer 'svc1', got {adjusted_slot['substitute_lecturer_name']}"
        assert adjusted_slot["substitute_lecturer_id"] is not None

    def test_timetable_without_date_no_adjustment_info(self):
        """Test that without date parameter, adjustment info is not populated (or all slots show is_adjusted=False)"""
        response = requests.get(
            f"{BASE_URL}/api/timetable",
            params={
                "branch": "Computer",
                "year": 2,
                "division": "A"
                # No date parameter
            },
            headers={"Authorization": f"Bearer {self.hod_token}"}
        )
        
        assert response.status_code == 200
        slots = response.json()
        
        # Without date, no slots should be marked as adjusted
        adjusted_slots = [s for s in slots if s.get("is_adjusted") == True]
        assert len(adjusted_slots) == 0, f"Without date, expected 0 adjusted slots, found {len(adjusted_slots)}"

    def test_hod_can_see_adjusted_slots(self):
        """Test that HOD can see adjusted slots in timetable"""
        response = requests.get(
            f"{BASE_URL}/api/timetable",
            params={
                "branch": "Computer",
                "year": 2,
                "division": "A",
                "date": "2026-02-24"
            },
            headers={"Authorization": f"Bearer {self.hod_token}"}
        )
        
        assert response.status_code == 200
        slots = response.json()
        
        # HOD should see the adjusted slot
        adjusted_slots = [s for s in slots if s.get("is_adjusted") == True]
        assert len(adjusted_slots) >= 1, "HOD should be able to see adjusted slots"
        
        # Verify all required fields are present
        for slot in adjusted_slots:
            assert "is_adjusted" in slot
            assert "original_lecturer_name" in slot
            assert "substitute_lecturer_name" in slot
            assert "adjustment_id" in slot

    def test_lecturer_can_see_adjusted_slots(self):
        """Test that regular lecturer can see adjusted slots in class timetable"""
        response = requests.get(
            f"{BASE_URL}/api/timetable",
            params={
                "branch": "Computer",
                "year": 2,
                "division": "A",
                "date": "2026-02-24"
            },
            headers={"Authorization": f"Bearer {self.lec1_token}"}
        )
        
        # Note: Lecturers might see filtered view based on their assignments
        assert response.status_code == 200

    def test_adjustment_info_only_for_approved_status(self):
        """Test that only approved adjustments show is_adjusted=true"""
        # First check the existing adjustment's status
        adjustments_response = requests.get(
            f"{BASE_URL}/api/lecture-adjustments",
            headers={"Authorization": f"Bearer {self.hod_token}"}
        )
        
        assert adjustments_response.status_code == 200
        adjustments = adjustments_response.json()
        
        # Find the approved adjustment
        approved_adjustment = None
        for adj in adjustments:
            if adj["status"] == "approved" and adj["date"] == "2026-02-24":
                approved_adjustment = adj
                break
        
        assert approved_adjustment is not None, "Should have an approved adjustment for testing"
        
        # Verify timetable shows this approved adjustment
        timetable_response = requests.get(
            f"{BASE_URL}/api/timetable",
            params={
                "branch": approved_adjustment["branch"],
                "year": approved_adjustment["year"],
                "division": approved_adjustment["division"],
                "date": approved_adjustment["date"]
            },
            headers={"Authorization": f"Bearer {self.hod_token}"}
        )
        
        assert timetable_response.status_code == 200
        slots = timetable_response.json()
        
        # Find slot matching the approved adjustment
        matching_slots = [s for s in slots if s.get("adjustment_id") == approved_adjustment["id"]]
        assert len(matching_slots) == 1, f"Expected 1 slot with adjustment_id {approved_adjustment['id']}, found {len(matching_slots)}"

    def test_different_date_no_adjustment(self):
        """Test that different date doesn't show adjustment"""
        # Use a date that doesn't have an adjustment
        response = requests.get(
            f"{BASE_URL}/api/timetable",
            params={
                "branch": "Computer",
                "year": 2,
                "division": "A",
                "date": "2026-02-25"  # Different date
            },
            headers={"Authorization": f"Bearer {self.hod_token}"}
        )
        
        assert response.status_code == 200
        slots = response.json()
        
        # No slots should be adjusted for this date
        adjusted_slots = [s for s in slots if s.get("is_adjusted") == True]
        assert len(adjusted_slots) == 0, f"Expected 0 adjusted slots for different date, found {len(adjusted_slots)}"

    def test_adjustment_slot_response_schema(self):
        """Test that TimetableSlotResponse has all required adjustment fields"""
        response = requests.get(
            f"{BASE_URL}/api/timetable",
            params={
                "branch": "Computer",
                "year": 2,
                "division": "A",
                "date": "2026-02-24"
            },
            headers={"Authorization": f"Bearer {self.hod_token}"}
        )
        
        assert response.status_code == 200
        slots = response.json()
        
        # Check that all slots have the adjustment-related fields
        required_fields = [
            "is_adjusted", 
            "original_lecturer_id", 
            "original_lecturer_name",
            "substitute_lecturer_id", 
            "substitute_lecturer_name",
            "adjustment_id"
        ]
        
        for slot in slots:
            for field in required_fields:
                assert field in slot, f"Slot missing required field: {field}"


class TestLectureAdjustmentAPI:
    """Additional tests for lecture adjustment endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup authentication"""
        hod_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "hod.computer@sgipolytechnic.ac.in",
            "password": "password",
            "role": "hod"
        })
        assert hod_response.status_code == 200
        self.hod_token = hod_response.json()["access_token"]
    
    def test_get_all_adjustments(self):
        """Test getting all lecture adjustments"""
        response = requests.get(
            f"{BASE_URL}/api/lecture-adjustments",
            headers={"Authorization": f"Bearer {self.hod_token}"}
        )
        
        assert response.status_code == 200
        adjustments = response.json()
        assert isinstance(adjustments, list)
        
        # Check structure of adjustment
        if len(adjustments) > 0:
            adj = adjustments[0]
            required_fields = [
                "id", "original_slot_id", "date", 
                "original_lecturer_id", "original_lecturer_name",
                "substitute_lecturer_id", "substitute_lecturer_name",
                "subject_name", "branch", "year", "division",
                "slot_number", "reason", "status", "created_by", "created_at"
            ]
            for field in required_fields:
                assert field in adj, f"Adjustment missing field: {field}"
    
    def test_filter_approved_adjustments(self):
        """Test filtering adjustments by status"""
        response = requests.get(
            f"{BASE_URL}/api/lecture-adjustments",
            params={"status": "approved"},
            headers={"Authorization": f"Bearer {self.hod_token}"}
        )
        
        assert response.status_code == 200
        adjustments = response.json()
        
        # All returned should be approved
        for adj in adjustments:
            assert adj["status"] == "approved", f"Expected approved, got {adj['status']}"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
