"""
Test Syllabus Completion Tracking Module
Tests for:
- POST /api/syllabus/plans - Create syllabus plan
- GET /api/syllabus/plans - Get plans for lecturer
- GET /api/syllabus/template/{plan_id} - Download Excel template
- POST /api/syllabus/plans/{plan_id}/upload - Upload filled template
- POST /api/syllabus/coverage - Mark topics as completed
- GET /api/syllabus/analytics - Get completion analytics
- GET /api/syllabus/report/download - HOD report download
"""

import pytest
import requests
import os
import io
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
LECTURER_EMAIL = "sagar.chavan@sginstitute.in"
LECTURER_PASSWORD = "password"
HOD_EMAIL = "sagar.chavan@sginstitute.in"
HOD_PASSWORD = "password"


@pytest.fixture(scope="module")
def lecturer_token():
    """Get lecturer auth token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": LECTURER_EMAIL,
        "password": LECTURER_PASSWORD,
        "role": "lecturer"
    })
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip("Lecturer authentication failed")


@pytest.fixture(scope="module")
def hod_token():
    """Get HOD auth token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": HOD_EMAIL,
        "password": HOD_PASSWORD,
        "role": "hod"
    })
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip("HOD authentication failed")


@pytest.fixture(scope="module")
def lecturer_headers(lecturer_token):
    return {"Authorization": f"Bearer {lecturer_token}", "Content-Type": "application/json"}


@pytest.fixture(scope="module")
def hod_headers(hod_token):
    return {"Authorization": f"Bearer {hod_token}", "Content-Type": "application/json"}


@pytest.fixture(scope="module")
def existing_plan_id():
    """Return the existing test plan ID"""
    return "52ec156c-87d1-4c18-a023-bd14eec69b5b"


@pytest.fixture(scope="module")
def test_subject_id(lecturer_headers):
    """Get a subject ID for testing"""
    response = requests.get(f"{BASE_URL}/api/subjects?branch=Computer&year=1", headers=lecturer_headers)
    if response.status_code == 200:
        subjects = response.json()
        # Find a theory subject
        for s in subjects:
            if s.get("subject_type") == "theory":
                return s["id"]
        if subjects:
            return subjects[0]["id"]
    pytest.skip("No subjects found for testing")


class TestSyllabusPlansAPI:
    """Test syllabus plan CRUD operations"""
    
    def test_get_plans_lecturer(self, lecturer_headers):
        """GET /api/syllabus/plans returns plans for lecturer"""
        response = requests.get(f"{BASE_URL}/api/syllabus/plans", headers=lecturer_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # Verify existing plan is returned
        plan_ids = [p["id"] for p in data]
        assert "52ec156c-87d1-4c18-a023-bd14eec69b5b" in plan_ids
        print(f"✓ GET /api/syllabus/plans returned {len(data)} plans")
    
    def test_get_plans_hod(self, hod_headers):
        """GET /api/syllabus/plans returns department plans for HOD"""
        response = requests.get(f"{BASE_URL}/api/syllabus/plans", headers=hod_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # HOD should see plans from their department
        for plan in data:
            assert plan.get("branch") == "Computer"
        print(f"✓ HOD GET /api/syllabus/plans returned {len(data)} department plans")
    
    def test_get_single_plan(self, lecturer_headers, existing_plan_id):
        """GET /api/syllabus/plans/{plan_id} returns plan details"""
        response = requests.get(f"{BASE_URL}/api/syllabus/plans/{existing_plan_id}", headers=lecturer_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == existing_plan_id
        assert "subject_name" in data
        assert "theory_topics" in data
        assert "practical_topics" in data
        assert "total_weeks" in data
        print(f"✓ GET /api/syllabus/plans/{existing_plan_id} returned plan: {data['subject_name']}")
    
    def test_create_plan_calculates_weeks(self, lecturer_headers, test_subject_id):
        """POST /api/syllabus/plans creates plan with calculated weeks and lectures"""
        # Create a new plan with unique division to avoid conflict
        unique_div = f"T{str(uuid.uuid4())[:4]}"
        plan_data = {
            "subject_id": test_subject_id,
            "branch": "Computer",
            "year": 1,
            "division": unique_div,
            "term_start": "2026-01-01",
            "term_end": "2026-06-30",
            "weekly_theory_hours": 3,
            "weekly_practical_hours": 2
        }
        response = requests.post(f"{BASE_URL}/api/syllabus/plans", json=plan_data, headers=lecturer_headers)
        assert response.status_code == 200
        data = response.json()
        
        # Verify calculated fields
        assert "id" in data
        assert data["total_weeks"] > 0
        assert data["total_theory_lectures"] == data["total_weeks"] * 3
        assert data["total_practical_sessions"] == data["total_weeks"] * 2
        assert data["status"] == "active"
        
        # Cleanup - delete the plan
        plan_id = data["id"]
        requests.delete(f"{BASE_URL}/api/syllabus/plans/{plan_id}", headers=lecturer_headers)
        print(f"✓ POST /api/syllabus/plans created plan with {data['total_weeks']} weeks, {data['total_theory_lectures']} theory lectures")
    
    def test_create_plan_requires_fields(self, lecturer_headers):
        """POST /api/syllabus/plans validates required fields"""
        # Missing subject_id
        response = requests.post(f"{BASE_URL}/api/syllabus/plans", json={
            "branch": "Computer",
            "year": 1,
            "term_start": "2026-01-01",
            "term_end": "2026-06-30"
        }, headers=lecturer_headers)
        assert response.status_code == 400
        print("✓ POST /api/syllabus/plans validates required fields")
    
    def test_create_duplicate_plan_fails(self, lecturer_headers, existing_plan_id):
        """POST /api/syllabus/plans rejects duplicate active plan"""
        # Get existing plan details
        plan_response = requests.get(f"{BASE_URL}/api/syllabus/plans/{existing_plan_id}", headers=lecturer_headers)
        existing_plan = plan_response.json()
        
        # Try to create duplicate
        response = requests.post(f"{BASE_URL}/api/syllabus/plans", json={
            "subject_id": existing_plan["subject_id"],
            "branch": existing_plan["branch"],
            "year": existing_plan["year"],
            "division": existing_plan["division"],
            "term_start": "2026-01-01",
            "term_end": "2026-06-30",
            "weekly_theory_hours": 3,
            "weekly_practical_hours": 2
        }, headers=lecturer_headers)
        assert response.status_code == 400
        assert "already exists" in response.json().get("detail", "").lower()
        print("✓ POST /api/syllabus/plans rejects duplicate active plan")


class TestSyllabusTemplateAPI:
    """Test template download and upload"""
    
    def test_download_template(self, lecturer_headers, existing_plan_id):
        """GET /api/syllabus/template/{plan_id} downloads Excel template"""
        response = requests.get(
            f"{BASE_URL}/api/syllabus/template/{existing_plan_id}",
            headers={"Authorization": lecturer_headers["Authorization"]}
        )
        assert response.status_code == 200
        assert "spreadsheet" in response.headers.get("content-type", "").lower() or \
               "octet-stream" in response.headers.get("content-type", "").lower()
        assert len(response.content) > 0
        print(f"✓ GET /api/syllabus/template/{existing_plan_id} downloaded {len(response.content)} bytes")
    
    def test_download_template_not_found(self, lecturer_headers):
        """GET /api/syllabus/template/{invalid_id} returns 404"""
        response = requests.get(
            f"{BASE_URL}/api/syllabus/template/invalid-plan-id",
            headers={"Authorization": lecturer_headers["Authorization"]}
        )
        assert response.status_code == 404
        print("✓ GET /api/syllabus/template/invalid-id returns 404")
    
    def test_upload_template(self, lecturer_headers, existing_plan_id):
        """POST /api/syllabus/plans/{plan_id}/upload parses Excel file"""
        # Create a minimal Excel file with openpyxl
        try:
            from openpyxl import Workbook
            wb = Workbook()
            
            # Lesson Plan sheet
            ws_theory = wb.active
            ws_theory.title = "Lesson Plan"
            ws_theory["A1"] = "Subject:"
            ws_theory["B1"] = "Test Subject"
            ws_theory["A5"] = "Sr. No"
            ws_theory["B5"] = "Unit/Module"
            ws_theory["C5"] = "Topic Title"
            ws_theory["D5"] = "Planned Hours"
            # Add test topics starting from row 6
            ws_theory["A6"] = 1
            ws_theory["B6"] = "Unit 1"
            ws_theory["C6"] = "TEST_Introduction to Programming"
            ws_theory["D6"] = 2
            ws_theory["A7"] = 2
            ws_theory["B7"] = "Unit 1"
            ws_theory["C7"] = "TEST_Variables and Data Types"
            ws_theory["D7"] = 2
            
            # Practical Plan sheet
            ws_prac = wb.create_sheet("Practical Plan")
            ws_prac["A1"] = "Subject:"
            ws_prac["B1"] = "Test Subject"
            ws_prac["A5"] = "Sr. No"
            ws_prac["B5"] = "Practical Title"
            ws_prac["C5"] = "Planned Hours"
            ws_prac["A6"] = 1
            ws_prac["B6"] = "TEST_Lab 1: Setup Environment"
            ws_prac["C6"] = 2
            
            # Save to bytes
            output = io.BytesIO()
            wb.save(output)
            output.seek(0)
            
            # Upload
            files = {"file": ("test_plan.xlsx", output, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
            response = requests.post(
                f"{BASE_URL}/api/syllabus/plans/{existing_plan_id}/upload",
                headers={"Authorization": lecturer_headers["Authorization"]},
                files=files
            )
            assert response.status_code == 200
            data = response.json()
            assert "theory_count" in data
            assert "practical_count" in data
            assert data["theory_count"] >= 2
            assert data["practical_count"] >= 1
            print(f"✓ POST /api/syllabus/plans/{existing_plan_id}/upload parsed {data['theory_count']} theory, {data['practical_count']} practical topics")
            
        except ImportError:
            pytest.skip("openpyxl not available for test")


class TestSyllabusCoverageAPI:
    """Test coverage marking"""
    
    def test_mark_coverage_theory(self, lecturer_headers, existing_plan_id):
        """POST /api/syllabus/coverage marks theory topics as completed"""
        response = requests.post(f"{BASE_URL}/api/syllabus/coverage", json={
            "plan_id": existing_plan_id,
            "topics_covered": [1],
            "practicals_covered": [],
            "type": "theory",
            "date": "2026-01-13"
        }, headers=lecturer_headers)
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert data["message"] == "Coverage recorded"
        print(f"✓ POST /api/syllabus/coverage recorded theory coverage: {data['id']}")
    
    def test_mark_coverage_practical(self, lecturer_headers, existing_plan_id):
        """POST /api/syllabus/coverage marks practical topics as completed"""
        response = requests.post(f"{BASE_URL}/api/syllabus/coverage", json={
            "plan_id": existing_plan_id,
            "topics_covered": [],
            "practicals_covered": [1],
            "type": "practical",
            "date": "2026-01-13"
        }, headers=lecturer_headers)
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        print(f"✓ POST /api/syllabus/coverage recorded practical coverage: {data['id']}")
    
    def test_mark_coverage_requires_plan_id(self, lecturer_headers):
        """POST /api/syllabus/coverage validates plan_id"""
        response = requests.post(f"{BASE_URL}/api/syllabus/coverage", json={
            "topics_covered": [1],
            "type": "theory"
        }, headers=lecturer_headers)
        assert response.status_code == 400
        print("✓ POST /api/syllabus/coverage validates plan_id required")
    
    def test_get_coverage_history(self, lecturer_headers, existing_plan_id):
        """GET /api/syllabus/coverage/{plan_id} returns coverage history"""
        response = requests.get(f"{BASE_URL}/api/syllabus/coverage/{existing_plan_id}", headers=lecturer_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ GET /api/syllabus/coverage/{existing_plan_id} returned {len(data)} coverage records")


class TestSyllabusAnalyticsAPI:
    """Test analytics endpoints"""
    
    def test_get_analytics_lecturer(self, lecturer_headers):
        """GET /api/syllabus/analytics returns completion analytics for lecturer"""
        response = requests.get(f"{BASE_URL}/api/syllabus/analytics", headers=lecturer_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        
        if data:
            analytics = data[0]
            # Verify analytics fields
            assert "plan_id" in analytics
            assert "subject_name" in analytics
            assert "theory_completion_pct" in analytics
            assert "practical_completion_pct" in analytics
            assert "time_progress" in analytics
            assert "status" in analytics
            assert analytics["status"] in ["on_track", "slightly_behind", "behind"]
            print(f"✓ GET /api/syllabus/analytics returned {len(data)} analytics records")
            print(f"  First plan: {analytics['subject_name']} - Theory: {analytics['theory_completion_pct']}%, Status: {analytics['status']}")
    
    def test_get_analytics_hod_with_filters(self, hod_headers):
        """GET /api/syllabus/analytics with HOD filters"""
        response = requests.get(f"{BASE_URL}/api/syllabus/analytics?year=1", headers=hod_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # All returned plans should be year 1
        for a in data:
            assert a["year"] == 1
        print(f"✓ HOD GET /api/syllabus/analytics?year=1 returned {len(data)} filtered analytics")


class TestSyllabusReportAPI:
    """Test HOD report download"""
    
    def test_download_report_hod(self, hod_headers):
        """GET /api/syllabus/report/download returns Excel report for HOD"""
        response = requests.get(
            f"{BASE_URL}/api/syllabus/report/download",
            headers={"Authorization": hod_headers["Authorization"]}
        )
        assert response.status_code == 200
        assert "spreadsheet" in response.headers.get("content-type", "").lower() or \
               "octet-stream" in response.headers.get("content-type", "").lower()
        assert len(response.content) > 0
        print(f"✓ HOD GET /api/syllabus/report/download downloaded {len(response.content)} bytes")
    
    def test_download_report_lecturer_forbidden(self, lecturer_headers):
        """GET /api/syllabus/report/download forbidden for lecturer"""
        response = requests.get(
            f"{BASE_URL}/api/syllabus/report/download",
            headers={"Authorization": lecturer_headers["Authorization"]}
        )
        # Should be 403 Forbidden for lecturer
        assert response.status_code in [403, 401]
        print("✓ GET /api/syllabus/report/download forbidden for lecturer")


class TestSyllabusPlanUpdate:
    """Test plan update operations"""
    
    def test_update_plan_topics(self, lecturer_headers, existing_plan_id):
        """PUT /api/syllabus/plans/{plan_id} updates topics"""
        response = requests.put(f"{BASE_URL}/api/syllabus/plans/{existing_plan_id}", json={
            "weekly_theory_hours": 4,
            "weekly_practical_hours": 2
        }, headers=lecturer_headers)
        assert response.status_code == 200
        print(f"✓ PUT /api/syllabus/plans/{existing_plan_id} updated plan")
    
    def test_delete_plan(self, lecturer_headers, test_subject_id):
        """DELETE /api/syllabus/plans/{plan_id} deactivates plan"""
        # Create a plan to delete
        unique_div = f"D{str(uuid.uuid4())[:4]}"
        create_response = requests.post(f"{BASE_URL}/api/syllabus/plans", json={
            "subject_id": test_subject_id,
            "branch": "Computer",
            "year": 1,
            "division": unique_div,
            "term_start": "2026-01-01",
            "term_end": "2026-06-30",
            "weekly_theory_hours": 2,
            "weekly_practical_hours": 1
        }, headers=lecturer_headers)
        
        if create_response.status_code == 200:
            plan_id = create_response.json()["id"]
            
            # Delete it
            delete_response = requests.delete(f"{BASE_URL}/api/syllabus/plans/{plan_id}", headers=lecturer_headers)
            assert delete_response.status_code == 200
            
            # Verify it's deactivated (not returned in active plans)
            plans_response = requests.get(f"{BASE_URL}/api/syllabus/plans", headers=lecturer_headers)
            plan_ids = [p["id"] for p in plans_response.json()]
            assert plan_id not in plan_ids
            print(f"✓ DELETE /api/syllabus/plans/{plan_id} deactivated plan")
        else:
            pytest.skip("Could not create plan for delete test")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
