"""Test vertical scoping via X-Vertical-ID header for Super Admin."""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://kolhapur-attend.preview.emergentagent.com").rstrip("/")
VERTICAL_ID = "71ca9fa5-b145-4072-aafa-76cbd7649672"  # Engineering College


@pytest.fixture(scope="module")
def super_admin_token():
    r = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": "admin@sginstitute.in",
        "password": "Sgi@6811#@!",
        "role": "super_admin",
    }, timeout=30)
    assert r.status_code == 200, f"Login failed: {r.status_code} {r.text}"
    return r.json()["access_token"]


def _headers(token, with_vid=True):
    h = {"Authorization": f"Bearer {token}"}
    if with_vid:
        h["X-Vertical-ID"] = VERTICAL_ID
    return h


# ----- Users endpoint -----
def test_students_scoped_by_vertical(super_admin_token):
    r = requests.get(f"{BASE_URL}/api/users?role=student", headers=_headers(super_admin_token), timeout=30)
    assert r.status_code == 200, r.text
    data = r.json()
    assert isinstance(data, list)
    assert len(data) == 5, f"Expected 5 students in Engineering College, got {len(data)}"
    for u in data:
        assert u.get("vertical_id") == VERTICAL_ID, f"Student {u.get('id')} has vertical_id {u.get('vertical_id')}"


def test_students_unscoped_without_header(super_admin_token):
    r = requests.get(f"{BASE_URL}/api/users?role=student", headers=_headers(super_admin_token, with_vid=False), timeout=30)
    assert r.status_code == 200, r.text
    data = r.json()
    # Should include at least 5 (unscoped returns everyone)
    assert len(data) >= 5


def test_lecturers_scoped_by_vertical(super_admin_token):
    r = requests.get(f"{BASE_URL}/api/users?role=lecturer", headers=_headers(super_admin_token), timeout=30)
    assert r.status_code == 200, r.text
    data = r.json()
    for u in data:
        assert u.get("vertical_id") == VERTICAL_ID


# ----- Dashboard stats -----
def test_dashboard_stats_scoped(super_admin_token):
    r = requests.get(f"{BASE_URL}/api/dashboard/stats", headers=_headers(super_admin_token), timeout=30)
    assert r.status_code == 200, r.text
    data = r.json()
    # Expect students count = 5 for Engineering College
    students_count = data.get("total_students") or data.get("students") or data.get("students_count")
    assert students_count == 5, f"Expected 5 students in stats, got {students_count}. Full response: {data}"


# ----- Subjects -----
def test_subjects_scoped(super_admin_token):
    r = requests.get(f"{BASE_URL}/api/subjects", headers=_headers(super_admin_token), timeout=30)
    assert r.status_code == 200, r.text
    data = r.json()
    assert isinstance(data, list)
    for s in data:
        # vertical_id present on scoped items
        if "vertical_id" in s:
            assert s["vertical_id"] == VERTICAL_ID


# ----- Classes -----
def test_classes_scoped(super_admin_token):
    r = requests.get(f"{BASE_URL}/api/classes", headers=_headers(super_admin_token), timeout=30)
    assert r.status_code == 200, r.text
    data = r.json()
    assert isinstance(data, list)
    for c in data:
        if "vertical_id" in c:
            assert c["vertical_id"] == VERTICAL_ID


# ----- Departments -----
def test_departments_scoped(super_admin_token):
    r = requests.get(f"{BASE_URL}/api/institute/departments/my", headers=_headers(super_admin_token), timeout=30)
    assert r.status_code == 200, r.text
    data = r.json()
    assert isinstance(data, list)
    assert len(data) == 1, f"Expected 1 department for Engineering College, got {len(data)}: {data}"
