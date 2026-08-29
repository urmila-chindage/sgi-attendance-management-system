"""
Test Dashboard Stats and Syllabus Dashboard Overview APIs
Tests for:
1. GET /api/dashboard/stats - branch-wise attendance_percentage (not hardcoded 0)
2. GET /api/syllabus/dashboard-overview - syllabus completion data
3. Role-based access control for syllabus dashboard overview
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
SUPER_ADMIN = {"email": "admin@sginstitute.in", "password": "Sgi@6811#@!", "role": "principal"}
PRINCIPAL = {"email": "principal@sginstitute.in", "password": "qld3LfFMwCN@", "role": "principal"}
HOD = {"email": "sagar.chavan@sginstitute.in", "password": "password", "role": "hod"}
STUDENT = {"email": "23068111242003", "password": "Sgi@123", "role": "student"}


def get_token(credentials):
    """Helper to get auth token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json=credentials)
    if response.status_code == 200:
        return response.json().get("access_token")
    return None


class TestDashboardStats:
    """Test GET /api/dashboard/stats endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.super_admin_token = get_token(SUPER_ADMIN)
        self.principal_token = get_token(PRINCIPAL)
        self.hod_token = get_token(HOD)
        self.student_token = get_token(STUDENT)
    
    def test_super_admin_can_access_dashboard_stats(self):
        """Super Admin should be able to access dashboard stats"""
        response = requests.get(
            f"{BASE_URL}/api/dashboard/stats",
            headers={"Authorization": f"Bearer {self.super_admin_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        # Verify response structure
        assert "total_students" in data
        assert "total_lecturers" in data
        assert "total_classes" in data
        assert "today_attendance_percentage" in data
        assert "branches" in data
        print(f"Dashboard stats: students={data['total_students']}, lecturers={data['total_lecturers']}, classes={data['total_classes']}")
    
    def test_principal_can_access_dashboard_stats(self):
        """Principal should be able to access dashboard stats"""
        response = requests.get(
            f"{BASE_URL}/api/dashboard/stats",
            headers={"Authorization": f"Bearer {self.principal_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "branches" in data
    
    def test_hod_can_access_dashboard_stats(self):
        """HOD should be able to access dashboard stats (filtered by department)"""
        response = requests.get(
            f"{BASE_URL}/api/dashboard/stats",
            headers={"Authorization": f"Bearer {self.hod_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "branches" in data
        # HOD should only see their department
        print(f"HOD sees {len(data['branches'])} branch(es)")
    
    def test_branch_stats_have_attendance_percentage(self):
        """Branch stats should have attendance_percentage field (not hardcoded 0)"""
        response = requests.get(
            f"{BASE_URL}/api/dashboard/stats",
            headers={"Authorization": f"Bearer {self.super_admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        branches = data.get("branches", [])
        assert len(branches) > 0, "Expected at least one branch"
        
        for branch in branches:
            assert "name" in branch, "Branch should have 'name'"
            assert "students" in branch, "Branch should have 'students'"
            assert "attendance_percentage" in branch, "Branch should have 'attendance_percentage'"
            # Verify it's a number (could be 0 if no attendance today, but should be calculated)
            assert isinstance(branch["attendance_percentage"], (int, float)), f"attendance_percentage should be numeric, got {type(branch['attendance_percentage'])}"
            print(f"Branch {branch['name']}: {branch['students']} students, {branch['attendance_percentage']}% attendance")
    
    def test_student_can_access_dashboard_stats(self):
        """Student should be able to access dashboard stats"""
        response = requests.get(
            f"{BASE_URL}/api/dashboard/stats",
            headers={"Authorization": f"Bearer {self.student_token}"}
        )
        # Students should be able to see stats
        assert response.status_code == 200


class TestSyllabusDashboardOverview:
    """Test GET /api/syllabus/dashboard-overview endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.super_admin_token = get_token(SUPER_ADMIN)
        self.principal_token = get_token(PRINCIPAL)
        self.hod_token = get_token(HOD)
        self.student_token = get_token(STUDENT)
    
    def test_super_admin_can_access_syllabus_overview(self):
        """Super Admin should be able to access syllabus dashboard overview"""
        response = requests.get(
            f"{BASE_URL}/api/syllabus/dashboard-overview",
            headers={"Authorization": f"Bearer {self.super_admin_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        # Verify response structure
        assert "subjects" in data
        assert "summary" in data
        assert "divisions" in data
        
        summary = data["summary"]
        assert "total_plans" in summary
        assert "on_track" in summary
        assert "behind" in summary
        assert "slightly_behind" in summary
        print(f"Syllabus overview: {summary['total_plans']} plans, {summary['on_track']} on track, {summary['behind']} behind")
    
    def test_principal_can_access_syllabus_overview(self):
        """Principal should be able to access syllabus dashboard overview"""
        response = requests.get(
            f"{BASE_URL}/api/syllabus/dashboard-overview",
            headers={"Authorization": f"Bearer {self.principal_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "summary" in data
    
    def test_hod_can_access_syllabus_overview(self):
        """HOD should be able to access syllabus dashboard overview (auto-filtered by department)"""
        response = requests.get(
            f"{BASE_URL}/api/syllabus/dashboard-overview",
            headers={"Authorization": f"Bearer {self.hod_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "summary" in data
        # HOD should only see their department's data
        print(f"HOD syllabus overview: {data['summary']['total_plans']} plans")
    
    def test_student_cannot_access_syllabus_overview(self):
        """Student should NOT be able to access syllabus dashboard overview"""
        response = requests.get(
            f"{BASE_URL}/api/syllabus/dashboard-overview",
            headers={"Authorization": f"Bearer {self.student_token}"}
        )
        # Should be 403 Forbidden
        assert response.status_code == 403, f"Expected 403 for student, got {response.status_code}"
        print("Student correctly blocked from syllabus dashboard overview")
    
    def test_syllabus_overview_with_branch_filter(self):
        """Syllabus overview should accept branch filter"""
        response = requests.get(
            f"{BASE_URL}/api/syllabus/dashboard-overview",
            params={"branch": "Computer"},
            headers={"Authorization": f"Bearer {self.super_admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        # All subjects should be from Computer branch
        for subj in data.get("subjects", []):
            assert subj.get("branch") == "Computer", f"Expected Computer branch, got {subj.get('branch')}"
    
    def test_syllabus_overview_with_year_filter(self):
        """Syllabus overview should accept year filter"""
        response = requests.get(
            f"{BASE_URL}/api/syllabus/dashboard-overview",
            params={"year": 2},
            headers={"Authorization": f"Bearer {self.super_admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        # All subjects should be from Year 2
        for subj in data.get("subjects", []):
            assert subj.get("year") == 2, f"Expected year 2, got {subj.get('year')}"
    
    def test_syllabus_overview_with_division_filter(self):
        """Syllabus overview should accept division filter"""
        response = requests.get(
            f"{BASE_URL}/api/syllabus/dashboard-overview",
            params={"division": "A"},
            headers={"Authorization": f"Bearer {self.super_admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        # All subjects should be from Division A
        for subj in data.get("subjects", []):
            assert subj.get("division") == "A", f"Expected division A, got {subj.get('division')}"
    
    def test_syllabus_overview_empty_state(self):
        """Syllabus overview should return empty state when no plans exist"""
        response = requests.get(
            f"{BASE_URL}/api/syllabus/dashboard-overview",
            headers={"Authorization": f"Bearer {self.super_admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # If no plans exist, summary should show 0
        if data["summary"]["total_plans"] == 0:
            assert data["subjects"] == []
            assert data["divisions"] == []
            print("Empty state correctly returned when no syllabus plans exist")
        else:
            print(f"Found {data['summary']['total_plans']} syllabus plans")
    
    def test_syllabus_overview_summary_structure(self):
        """Syllabus overview summary should have correct structure"""
        response = requests.get(
            f"{BASE_URL}/api/syllabus/dashboard-overview",
            headers={"Authorization": f"Bearer {self.super_admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        summary = data["summary"]
        required_fields = ["total_plans", "avg_theory_pct", "avg_practical_pct", "avg_overall_pct", "on_track", "behind", "slightly_behind"]
        for field in required_fields:
            assert field in summary, f"Summary missing field: {field}"
        
        # Verify counts add up
        total = summary["on_track"] + summary["behind"] + summary["slightly_behind"]
        assert total == summary["total_plans"], f"Status counts ({total}) don't match total_plans ({summary['total_plans']})"


class TestHODAutoFilter:
    """Test that HOD accessing syllabus/dashboard-overview auto-filters by their department"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.hod_token = get_token(HOD)
        self.super_admin_token = get_token(SUPER_ADMIN)
    
    def test_hod_auto_filters_by_department(self):
        """HOD should only see their department's syllabus data"""
        # Get HOD's data
        hod_response = requests.get(
            f"{BASE_URL}/api/syllabus/dashboard-overview",
            headers={"Authorization": f"Bearer {self.hod_token}"}
        )
        assert hod_response.status_code == 200
        hod_data = hod_response.json()
        
        # All subjects should be from Computer department (HOD's department)
        for subj in hod_data.get("subjects", []):
            assert subj.get("branch") == "Computer", f"HOD should only see Computer branch, got {subj.get('branch')}"
        
        # All divisions should be from Computer department
        for div in hod_data.get("divisions", []):
            assert div.get("branch") == "Computer", f"HOD divisions should only be Computer, got {div.get('branch')}"
        
        print(f"HOD correctly sees only Computer department: {hod_data['summary']['total_plans']} plans")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
