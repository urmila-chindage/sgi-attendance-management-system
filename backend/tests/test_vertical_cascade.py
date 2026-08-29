"""Tests for vertical cascade delete, orphaned data cleanup, strict vertical scoping."""
import os
import uuid
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    # fallback: read from frontend/.env
    with open("/app/frontend/.env") as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL"):
                BASE_URL = line.split("=", 1)[1].strip().rstrip("/")

SUPER_ADMIN = {"email": "admin@sginstitute.in", "password": "Sgi@6811#@!", "role": "super_admin"}
HOD = {"email": "sagar@sginstitute.in", "password": "password", "role": "hod"}
ENG_VERTICAL_ID = "71ca9fa5-b145-4072-aafa-76cbd7649672"


def _login(creds):
    r = requests.post(f"{BASE_URL}/api/auth/login", json=creds, timeout=15)
    assert r.status_code == 200, f"Login failed: {r.status_code} {r.text}"
    return r.json()["access_token"] if "access_token" in r.json() else r.json().get("token")


@pytest.fixture(scope="module")
def sa_token():
    return _login(SUPER_ADMIN)


@pytest.fixture(scope="module")
def hod_token():
    return _login(HOD)


@pytest.fixture(scope="module")
def sa_headers(sa_token):
    return {"Authorization": f"Bearer {sa_token}", "Content-Type": "application/json"}


@pytest.fixture(scope="module")
def hod_headers(hod_token):
    return {"Authorization": f"Bearer {hod_token}", "Content-Type": "application/json"}


# ---------- Cascade delete ----------
class TestVerticalCascade:
    def test_cascade_delete_vertical_removes_department(self, sa_headers):
        # Create temp vertical
        v_payload = {"name": f"TEST_VERT_{uuid.uuid4().hex[:8]}", "short_name": f"TV{uuid.uuid4().hex[:2].upper()}"}
        r = requests.post(f"{BASE_URL}/api/verticals", headers=sa_headers, json=v_payload, timeout=15)
        assert r.status_code in (200, 201), f"Create vertical: {r.status_code} {r.text}"
        body = r.json()
        vertical = body.get("vertical", body)
        vid = vertical.get("id") or vertical.get("_id")
        assert vid, f"No vid in response: {body}"

        # Add department to vertical - pass vertical_id in body
        dept_payload = {"name": f"TEST_DEPT_{uuid.uuid4().hex[:6]}", "vertical_id": vid}
        rd = requests.post(f"{BASE_URL}/api/institute/departments", headers=sa_headers, json=dept_payload, timeout=15)
        assert rd.status_code in (200, 201), f"Create dept: {rd.status_code} {rd.text}"
        dept_body = rd.json()
        dept = dept_body.get("department", dept_body)
        dept_id = dept.get("id")
        assert dept_id, f"No dept id: {dept_body}"

        # Verify dept exists in this vertical
        r_verify = requests.get(f"{BASE_URL}/api/institute/departments/by-vertical/{vid}", headers=sa_headers, timeout=15)
        assert r_verify.status_code == 200
        assert any(d.get("id") == dept_id for d in r_verify.json()), "Dept not created"

        # Delete vertical
        rdel = requests.delete(f"{BASE_URL}/api/verticals/{vid}", headers=sa_headers, timeout=30)
        assert rdel.status_code in (200, 204), f"Delete vertical: {rdel.status_code} {rdel.text}"
        if rdel.status_code == 200:
            body = rdel.json()
            print("Cascade delete response:", body)

        # Verify dept cascade-deleted
        r_after = requests.get(f"{BASE_URL}/api/institute/departments/by-vertical/{vid}", headers=sa_headers, timeout=15)
        assert r_after.status_code == 200
        assert not any(d.get("id") == dept_id for d in r_after.json()), "Department not cascade-deleted"


# ---------- Orphaned Data ----------
class TestOrphanedData:
    def test_scan_orphaned_data(self, sa_headers):
        r = requests.get(f"{BASE_URL}/api/executive/orphaned-data", headers=sa_headers, timeout=30)
        assert r.status_code == 200, f"{r.status_code} {r.text}"
        data = r.json()
        # Expect dict with counts per collection
        assert isinstance(data, dict)
        print("Orphaned data scan:", data)

    def test_cleanup_wrong_confirm(self, sa_headers):
        r = requests.post(f"{BASE_URL}/api/executive/cleanup-orphaned",
                          headers=sa_headers, json={"confirm": "WRONG"}, timeout=15)
        assert r.status_code == 400, f"Expected 400 got {r.status_code}: {r.text}"

    def test_cleanup_missing_confirm(self, sa_headers):
        r = requests.post(f"{BASE_URL}/api/executive/cleanup-orphaned",
                          headers=sa_headers, json={}, timeout=15)
        assert r.status_code == 400


# ---------- Strict Vertical scoping ----------
class TestStrictScoping:
    def test_users_students_strict_vertical(self, sa_headers):
        h = {**sa_headers, "X-Vertical-ID": ENG_VERTICAL_ID}
        r = requests.get(f"{BASE_URL}/api/users?role=student", headers=h, timeout=15)
        assert r.status_code == 200, r.text
        users = r.json()
        # All returned users must have exact vertical_id match
        for u in users:
            assert u.get("vertical_id") == ENG_VERTICAL_ID, f"Non-matching vertical_id: {u.get('vertical_id')}"

    def test_dashboard_stats_strict_vertical(self, sa_headers):
        h = {**sa_headers, "X-Vertical-ID": ENG_VERTICAL_ID}
        r = requests.get(f"{BASE_URL}/api/dashboard/stats", headers=h, timeout=15)
        assert r.status_code == 200, r.text


# ---------- HOD queries still work (no vertical filter) ----------
class TestHODQueries:
    def test_hod_timetable(self, hod_headers):
        r = requests.get(f"{BASE_URL}/api/timetable", headers=hod_headers, timeout=15)
        assert r.status_code == 200, f"{r.status_code} {r.text}"

    def test_hod_subjects(self, hod_headers):
        r = requests.get(f"{BASE_URL}/api/subjects", headers=hod_headers, timeout=15)
        assert r.status_code == 200, f"{r.status_code} {r.text}"

    def test_hod_classes(self, hod_headers):
        r = requests.get(f"{BASE_URL}/api/classes", headers=hod_headers, timeout=15)
        assert r.status_code == 200, f"{r.status_code} {r.text}"
