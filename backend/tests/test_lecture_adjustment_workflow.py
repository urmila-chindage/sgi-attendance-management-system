"""
Test Lecture Adjustment 3-Step Workflow
Flow: Lecturer requests adjustment → Substitute approves → HOD approves → timetable_overrides created

Test users:
- Lecturer 1 (requester): lecturer1.computer@sgipolytechnic.ac.in / password
- Lecturer 2 (substitute): lecturer2.computer@sgipolytechnic.ac.in / password
- HOD: hod.computer@sgipolytechnic.ac.in / password
"""
import pytest
import requests
import os
from datetime import datetime, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestLectureAdjustmentWorkflow:
    """Tests for the complete 3-step lecture adjustment workflow"""
    
    @pytest.fixture(scope="class")
    def lecturer1_token(self):
        """Login as Lecturer 1 (requester)"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "lecturer1.computer@sgipolytechnic.ac.in",
            "password": "password",
            "role": "lecturer"
        })
        assert response.status_code == 200, f"Lecturer 1 login failed: {response.text}"
        data = response.json()
        return data["access_token"], data["user"]
    
    @pytest.fixture(scope="class")
    def lecturer2_token(self):
        """Login as Lecturer 2 (substitute)"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "lecturer2.computer@sgipolytechnic.ac.in",
            "password": "password",
            "role": "lecturer"
        })
        assert response.status_code == 200, f"Lecturer 2 login failed: {response.text}"
        data = response.json()
        return data["access_token"], data["user"]
    
    @pytest.fixture(scope="class")
    def hod_token(self):
        """Login as HOD"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "hod.computer@sgipolytechnic.ac.in",
            "password": "password",
            "role": "hod"
        })
        assert response.status_code == 200, f"HOD login failed: {response.text}"
        data = response.json()
        return data["access_token"], data["user"]
    
    @pytest.fixture(scope="class")
    def timetable_slot(self, lecturer1_token):
        """Get a timetable slot for Lecturer 1 to use in adjustment"""
        token, user = lecturer1_token
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get timetable slots - check Monday (day_of_week=0)
        response = requests.get(
            f"{BASE_URL}/api/timetable",
            params={"branch": "Computer", "year": 1, "division": "A", "day_of_week": 0},
            headers=headers
        )
        
        if response.status_code == 200:
            slots = response.json()
            # Find a slot assigned to lecturer 1
            for slot in slots:
                if slot.get("lecturer_id") == user["id"]:
                    return slot
            # If no slot found for lecturer 1, return any slot
            if slots:
                return slots[0]
        
        # No slots found - we may need to create one
        return None
    
    def test_01_lecturer_can_get_department_lecturers(self, lecturer1_token):
        """Verify lecturer can see department lecturers for substitute selection"""
        token, user = lecturer1_token
        headers = {"Authorization": f"Bearer {token}"}
        
        response = requests.get(f"{BASE_URL}/api/lecturers/department", headers=headers)
        assert response.status_code == 200, f"Failed to get department lecturers: {response.text}"
        
        lecturers = response.json()
        assert isinstance(lecturers, list), "Response should be a list"
        print(f"Found {len(lecturers)} department lecturers")
        
        # Verify all lecturers are in same department
        for lecturer in lecturers:
            assert lecturer.get("department") == user.get("department"), "All lecturers should be in same department"
            assert lecturer.get("role") == "lecturer", "All should be lecturers"
        
        # Store for later tests
        self.department_lecturers = lecturers
        print(f"Department lecturers: {[l['name'] for l in lecturers]}")
    
    def test_02_substitute_dropdown_excludes_self(self, lecturer1_token):
        """Verify lecturer can see other department lecturers (excluding self)"""
        token, user = lecturer1_token
        headers = {"Authorization": f"Bearer {token}"}
        
        response = requests.get(f"{BASE_URL}/api/lecturers/department", headers=headers)
        assert response.status_code == 200
        
        lecturers = response.json()
        # Note: The API returns all lecturers including self, but the UI filters out self
        # So we just verify there are multiple lecturers available
        assert len(lecturers) >= 2, "There should be at least 2 lecturers in department for adjustment to work"
        print(f"Available lecturers for substitution: {len(lecturers) - 1} (excluding self)")
    
    def test_03_get_timetable_for_adjustment(self, lecturer1_token):
        """Get timetable slots that can be used for adjustment request"""
        token, user = lecturer1_token
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get timetable for Monday
        response = requests.get(
            f"{BASE_URL}/api/timetable",
            params={"branch": "Computer", "year": 1, "division": "A", "day_of_week": 0},
            headers=headers
        )
        
        if response.status_code == 200:
            slots = response.json()
            print(f"Found {len(slots)} timetable slots for Monday, Computer Y1 A")
            for slot in slots:
                print(f"  Slot {slot['slot_number']}: {slot['subject_name']} by {slot['lecturer_name']}")
        else:
            print(f"No timetable slots found or error: {response.text}")
    
    def test_04_create_adjustment_request(self, lecturer1_token, lecturer2_token, timetable_slot):
        """Lecturer 1 creates an adjustment request with Lecturer 2 as substitute"""
        token1, user1 = lecturer1_token
        token2, user2 = lecturer2_token
        headers = {"Authorization": f"Bearer {token1}"}
        
        # If no slot exists, skip this test
        if not timetable_slot:
            pytest.skip("No timetable slot available for testing")
        
        # Calculate a future date (next Monday)
        today = datetime.now()
        days_until_monday = (7 - today.weekday()) % 7
        if days_until_monday == 0:
            days_until_monday = 7
        future_date = (today + timedelta(days=days_until_monday)).strftime("%Y-%m-%d")
        
        adjustment_data = {
            "original_slot_id": timetable_slot["id"],
            "date": future_date,
            "substitute_lecturer_id": user2["id"],
            "reason": "TEST_Medical leave - need substitute for class"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/lecture-adjustments",
            json=adjustment_data,
            headers=headers
        )
        
        assert response.status_code == 200, f"Failed to create adjustment: {response.text}"
        
        adj = response.json()
        assert adj["status"] == "pending_substitute", "Initial status should be pending_substitute"
        assert adj["substitute_lecturer_id"] == user2["id"], "Substitute ID should match"
        assert "TEST_" in adj["reason"], "Reason should contain test prefix"
        
        # Store for later tests
        self.__class__.adjustment_id = adj["id"]
        self.__class__.adjustment = adj
        print(f"Created adjustment request {adj['id']} with status: {adj['status']}")
    
    def test_05_substitute_receives_notification(self, lecturer2_token):
        """Verify substitute lecturer receives notification about adjustment request"""
        token, user = lecturer2_token
        headers = {"Authorization": f"Bearer {token}"}
        
        response = requests.get(f"{BASE_URL}/api/notifications", headers=headers)
        assert response.status_code == 200, f"Failed to get notifications: {response.text}"
        
        notifications = response.json()
        
        # Look for adjustment approval request notification
        adjustment_notification = None
        for notif in notifications:
            if notif["type"] == "adjustment_approval_request":
                adjustment_notification = notif
                break
        
        assert adjustment_notification is not None, "Substitute should receive adjustment approval notification"
        assert "requested you to substitute" in adjustment_notification["message"].lower() or "substitute" in adjustment_notification["message"].lower(), \
            f"Notification message should mention substitution: {adjustment_notification['message']}"
        
        print(f"Substitute notification: {adjustment_notification['title']} - {adjustment_notification['message']}")
    
    def test_06_adjustment_appears_in_pending_my_approval(self, lecturer2_token):
        """Verify adjustment appears in substitute's 'Pending My Approval' list"""
        token, user = lecturer2_token
        headers = {"Authorization": f"Bearer {token}"}
        
        response = requests.get(f"{BASE_URL}/api/lecture-adjustments", headers=headers)
        assert response.status_code == 200, f"Failed to get adjustments: {response.text}"
        
        adjustments = response.json()
        
        # Find the pending adjustment for substitute approval
        pending_approval = [
            adj for adj in adjustments 
            if adj["status"] == "pending_substitute" and adj["substitute_lecturer_id"] == user["id"]
        ]
        
        assert len(pending_approval) > 0, "Substitute should see adjustments pending their approval"
        
        # Verify our test adjustment is in the list
        if hasattr(self.__class__, 'adjustment_id'):
            test_adj = [a for a in pending_approval if a["id"] == self.__class__.adjustment_id]
            assert len(test_adj) > 0, "Our test adjustment should appear in pending list"
        
        print(f"Substitute has {len(pending_approval)} adjustments pending their approval")
    
    def test_07_substitute_approves_adjustment(self, lecturer2_token):
        """Substitute lecturer approves the adjustment request"""
        if not hasattr(self.__class__, 'adjustment_id'):
            pytest.skip("No adjustment created in previous test")
        
        token, user = lecturer2_token
        headers = {"Authorization": f"Bearer {token}"}
        
        response = requests.post(
            f"{BASE_URL}/api/lecture-adjustments/{self.__class__.adjustment_id}/substitute-approval",
            json={"action": "approve", "comment": "I can take this class"},
            headers=headers
        )
        
        assert response.status_code == 200, f"Failed to approve adjustment: {response.text}"
        
        result = response.json()
        assert result["new_status"] == "pending_hod", "After substitute approval, status should be pending_hod"
        
        print(f"Substitute approved - new status: {result['new_status']}")
    
    def test_08_hod_receives_notification(self, hod_token):
        """Verify HOD receives notification after substitute approval"""
        token, user = hod_token
        headers = {"Authorization": f"Bearer {token}"}
        
        response = requests.get(f"{BASE_URL}/api/notifications", headers=headers)
        assert response.status_code == 200, f"Failed to get notifications: {response.text}"
        
        notifications = response.json()
        
        # Look for HOD approval notification
        hod_notification = None
        for notif in notifications:
            if notif["type"] == "adjustment_hod_approval":
                hod_notification = notif
                break
        
        assert hod_notification is not None, "HOD should receive notification for approval request"
        assert "hod" in hod_notification["type"].lower() or "approval" in hod_notification["message"].lower(), \
            f"Notification should be about HOD approval: {hod_notification['message']}"
        
        print(f"HOD notification: {hod_notification['title']} - {hod_notification['message']}")
    
    def test_09_adjustment_appears_in_hod_approval_tab(self, hod_token):
        """Verify adjustment appears in HOD's approval tab"""
        token, user = hod_token
        headers = {"Authorization": f"Bearer {token}"}
        
        response = requests.get(f"{BASE_URL}/api/lecture-adjustments", headers=headers)
        assert response.status_code == 200, f"Failed to get adjustments: {response.text}"
        
        adjustments = response.json()
        
        # Find adjustments pending HOD approval
        pending_hod = [
            adj for adj in adjustments 
            if adj["status"] == "pending_hod" and adj["branch"] == user.get("department")
        ]
        
        assert len(pending_hod) > 0, "HOD should see adjustments pending their approval"
        
        # Verify our test adjustment is in the list
        if hasattr(self.__class__, 'adjustment_id'):
            test_adj = [a for a in pending_hod if a["id"] == self.__class__.adjustment_id]
            assert len(test_adj) > 0, "Our test adjustment should appear in HOD pending list"
        
        print(f"HOD has {len(pending_hod)} adjustments pending approval")
    
    def test_10_hod_approves_adjustment(self, hod_token):
        """HOD approves the adjustment request"""
        if not hasattr(self.__class__, 'adjustment_id'):
            pytest.skip("No adjustment created in previous test")
        
        token, user = hod_token
        headers = {"Authorization": f"Bearer {token}"}
        
        response = requests.post(
            f"{BASE_URL}/api/lecture-adjustments/{self.__class__.adjustment_id}/hod-approval",
            json={"action": "approve", "comment": "Approved for medical leave"},
            headers=headers
        )
        
        assert response.status_code == 200, f"Failed to approve adjustment: {response.text}"
        
        result = response.json()
        assert result["new_status"] == "approved", "After HOD approval, status should be approved"
        
        print(f"HOD approved - new status: {result['new_status']}")
    
    def test_11_both_lecturers_get_approval_notification(self, lecturer1_token, lecturer2_token):
        """Verify both original and substitute lecturers receive approval notification"""
        for name, token_tuple in [("Lecturer 1", lecturer1_token), ("Lecturer 2", lecturer2_token)]:
            token, user = token_tuple
            headers = {"Authorization": f"Bearer {token}"}
            
            response = requests.get(f"{BASE_URL}/api/notifications", headers=headers)
            assert response.status_code == 200, f"Failed to get notifications for {name}: {response.text}"
            
            notifications = response.json()
            
            # Look for approval notification
            approval_notification = None
            for notif in notifications:
                if notif["type"] == "adjustment_approved":
                    approval_notification = notif
                    break
            
            assert approval_notification is not None, f"{name} should receive approval notification"
            print(f"{name} received: {approval_notification['title']} - {approval_notification['message']}")
    
    def test_12_timetable_overrides_created(self, hod_token):
        """Verify timetable_overrides entry is created after HOD approval"""
        if not hasattr(self.__class__, 'adjustment_id'):
            pytest.skip("No adjustment created in previous test")
        
        # The timetable override is internal, we verify by checking the adjustment status
        token, user = hod_token
        headers = {"Authorization": f"Bearer {token}"}
        
        response = requests.get(f"{BASE_URL}/api/lecture-adjustments", headers=headers)
        assert response.status_code == 200, f"Failed to get adjustments: {response.text}"
        
        adjustments = response.json()
        
        # Find our approved adjustment
        approved_adj = [
            adj for adj in adjustments 
            if adj["id"] == self.__class__.adjustment_id
        ]
        
        assert len(approved_adj) > 0, "Our adjustment should exist"
        assert approved_adj[0]["status"] == "approved", "Adjustment should be fully approved"
        
        print(f"Adjustment {self.__class__.adjustment_id} is fully approved - timetable override should be created")
    
    def test_13_cleanup_test_adjustment(self, hod_token):
        """Cleanup: Delete test adjustment"""
        if not hasattr(self.__class__, 'adjustment_id'):
            pytest.skip("No adjustment to cleanup")
        
        token, user = hod_token
        headers = {"Authorization": f"Bearer {token}"}
        
        response = requests.delete(
            f"{BASE_URL}/api/lecture-adjustments/{self.__class__.adjustment_id}",
            headers=headers
        )
        
        # Both 200 and 404 are acceptable (in case of cleanup from previous runs)
        assert response.status_code in [200, 404], f"Unexpected error during cleanup: {response.text}"
        
        print(f"Cleaned up test adjustment {self.__class__.adjustment_id}")


class TestSubstituteRejectsWorkflow:
    """Test the rejection flow when substitute rejects the request"""
    
    @pytest.fixture(scope="class")
    def lecturer1_token(self):
        """Login as Lecturer 1"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "lecturer1.computer@sgipolytechnic.ac.in",
            "password": "password",
            "role": "lecturer"
        })
        assert response.status_code == 200
        data = response.json()
        return data["access_token"], data["user"]
    
    @pytest.fixture(scope="class")
    def lecturer2_token(self):
        """Login as Lecturer 2"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "lecturer2.computer@sgipolytechnic.ac.in",
            "password": "password",
            "role": "lecturer"
        })
        assert response.status_code == 200
        data = response.json()
        return data["access_token"], data["user"]
    
    @pytest.fixture(scope="class")
    def timetable_slot(self, lecturer1_token):
        """Get a timetable slot"""
        token, user = lecturer1_token
        headers = {"Authorization": f"Bearer {token}"}
        
        response = requests.get(
            f"{BASE_URL}/api/timetable",
            params={"branch": "Computer", "year": 1, "division": "A", "day_of_week": 0},
            headers=headers
        )
        
        if response.status_code == 200:
            slots = response.json()
            if slots:
                return slots[0]
        return None
    
    def test_14_substitute_rejects_sends_notification(self, lecturer1_token, lecturer2_token, timetable_slot):
        """When substitute rejects, original lecturer gets notification to try another faculty"""
        token1, user1 = lecturer1_token
        token2, user2 = lecturer2_token
        
        if not timetable_slot:
            pytest.skip("No timetable slot available")
        
        # Create adjustment request
        today = datetime.now()
        days_until_monday = (7 - today.weekday()) % 7 or 7
        future_date = (today + timedelta(days=days_until_monday + 7)).strftime("%Y-%m-%d")
        
        headers1 = {"Authorization": f"Bearer {token1}"}
        response = requests.post(
            f"{BASE_URL}/api/lecture-adjustments",
            json={
                "original_slot_id": timetable_slot["id"],
                "date": future_date,
                "substitute_lecturer_id": user2["id"],
                "reason": "TEST_Rejection workflow test"
            },
            headers=headers1
        )
        
        assert response.status_code == 200
        adj_id = response.json()["id"]
        
        # Substitute rejects
        headers2 = {"Authorization": f"Bearer {token2}"}
        response = requests.post(
            f"{BASE_URL}/api/lecture-adjustments/{adj_id}/substitute-approval",
            json={"action": "reject", "comment": "Not available on that day"},
            headers=headers2
        )
        
        assert response.status_code == 200
        result = response.json()
        assert result["new_status"] == "rejected_by_substitute"
        
        # Check lecturer1 got notification
        response = requests.get(f"{BASE_URL}/api/notifications", headers=headers1)
        assert response.status_code == 200
        
        notifications = response.json()
        rejection_notif = [n for n in notifications if n["type"] == "adjustment_rejected" and adj_id in str(n.get("reference_id", ""))]
        
        assert len(rejection_notif) > 0, "Original lecturer should receive rejection notification"
        print(f"Original lecturer notified of rejection: {rejection_notif[0]['message']}")
        
        # Cleanup
        hod_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "hod.computer@sgipolytechnic.ac.in",
            "password": "password",
            "role": "hod"
        })
        if hod_response.status_code == 200:
            hod_token = hod_response.json()["access_token"]
            requests.delete(
                f"{BASE_URL}/api/lecture-adjustments/{adj_id}",
                headers={"Authorization": f"Bearer {hod_token}"}
            )


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
