"""Tests for SuperAdmin unified dashboard - new executive endpoints (iter 41)."""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    # fallback for backend-side env
    with open("/app/frontend/.env") as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL="):
                BASE_URL = line.split("=", 1)[1].strip().rstrip("/")

VERTICAL_ID = "71ca9fa5-b145-4072-aafa-76cbd7649672"
SUPER_ADMIN = {"email": "admin@sginstitute.in", "password": "Sgi@6811#@!", "role": "super_admin"}


@pytest.fixture(scope="module")
def token():
    r = requests.post(f"{BASE_URL}/api/auth/login", json=SUPER_ADMIN, timeout=15)
    assert r.status_code == 200, f"login failed {r.status_code} {r.text}"
    return r.json()["access_token"] if "access_token" in r.json() else r.json().get("token")


@pytest.fixture(scope="module")
def headers(token):
    return {"Authorization": f"Bearer {token}"}


# ---- staff-tracking ----
def test_staff_tracking_shape(headers):
    r = requests.get(f"{BASE_URL}/api/executive/staff-tracking/{VERTICAL_ID}", headers=headers, timeout=20)
    assert r.status_code == 200, r.text
    d = r.json()
    for k in ["logged_in_count", "not_logged_in_count", "filled_count", "not_filled_count",
              "logged_in", "not_logged_in", "filled_attendance", "not_filled_attendance"]:
        assert k in d, f"missing {k}"
    assert isinstance(d["logged_in"], list)
    assert isinstance(d["not_logged_in_count"], int)


# ---- class-attendance ----
def test_class_attendance_shape(headers):
    r = requests.get(f"{BASE_URL}/api/executive/class-attendance/{VERTICAL_ID}", headers=headers, timeout=20)
    assert r.status_code == 200, r.text
    d = r.json()
    assert "classes" in d and isinstance(d["classes"], list)
    if d["classes"]:
        c0 = d["classes"][0]
        for k in ["department", "year", "division", "present", "absent", "percentage"]:
            assert k in c0


# ---- syllabus-overview ----
def test_syllabus_overview_shape(headers):
    r = requests.get(f"{BASE_URL}/api/executive/syllabus-overview/{VERTICAL_ID}", headers=headers, timeout=20)
    assert r.status_code == 200, r.text
    d = r.json()
    for k in ["departments", "classes", "summary"]:
        assert k in d
    for k in ["total", "on_track", "behind", "avg_completion"]:
        assert k in d["summary"]


# ---- defaulter-staff ----
def test_defaulter_staff_shape(headers):
    r = requests.get(f"{BASE_URL}/api/executive/defaulter-staff/{VERTICAL_ID}?days=7", headers=headers, timeout=20)
    assert r.status_code == 200, r.text
    d = r.json()
    assert "defaulters" in d and isinstance(d["defaulters"], list)
    assert d.get("period_days") == 7


# ---- AI insights ----
def test_ai_insights(headers):
    r = requests.get(f"{BASE_URL}/api/executive/ai-insights/{VERTICAL_ID}", headers=headers, timeout=60)
    assert r.status_code == 200, r.text
    d = r.json()
    assert "insights" in d
    assert "generated" in d
    # Should be generated=True if EMERGENT_LLM_KEY exists
    if d["generated"]:
        assert isinstance(d["insights"], str) and len(d["insights"]) > 20


# ---- role guard ----
def test_staff_tracking_requires_auth():
    r = requests.get(f"{BASE_URL}/api/executive/staff-tracking/{VERTICAL_ID}", timeout=10)
    assert r.status_code in (401, 403)


# ---- existing endpoints still working (regression) ----
def test_all_verticals_summary(headers):
    r = requests.get(f"{BASE_URL}/api/executive/all-verticals-summary", headers=headers, timeout=20)
    assert r.status_code == 200
    d = r.json()
    assert "verticals" in d and "grand_totals" in d
    gt = d["grand_totals"]
    assert gt["verticals"] >= 1


def test_vertical_stats(headers):
    r = requests.get(f"{BASE_URL}/api/executive/vertical-stats/{VERTICAL_ID}", headers=headers, timeout=20)
    assert r.status_code == 200
    d = r.json()
    assert "counts" in d and "departments" in d
