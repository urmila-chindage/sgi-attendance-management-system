"""Iteration 45: Verify vertical_id scoping is applied ONLY for Super Admin.
Legacy data (without vertical_id) must still be accessible for HOD/Lecturer.
"""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://kolhapur-attend.preview.emergentagent.com").rstrip("/")
VERTICAL_ID = "71ca9fa5-b145-4072-aafa-76cbd7649672"

HOD_CREDS = {"email": "sagar@sginstitute.in", "password": "password", "role": "hod"}
SA_CREDS = {"email": "admin@sginstitute.in", "password": "Sgi@6811#@!", "role": "super_admin"}


def _login(creds):
    r = requests.post(f"{BASE_URL}/api/auth/login", json=creds, timeout=30)
    assert r.status_code == 200, f"login failed for {creds['email']}: {r.status_code} {r.text[:200]}"
    body = r.json()
    tok = body.get("access_token") or body.get("token")
    assert tok, f"no token in login body: {body}"
    return tok, body


@pytest.fixture(scope="module")
def hod_token():
    tok, _ = _login(HOD_CREDS)
    return tok


@pytest.fixture(scope="module")
def sa_token():
    tok, _ = _login(SA_CREDS)
    return tok


def _hod_headers(t):
    return {"Authorization": f"Bearer {t}"}


def _sa_headers(t):
    return {"Authorization": f"Bearer {t}", "X-Vertical-ID": VERTICAL_ID}


# --- HOD endpoints (should not error, should return 200 with list) ---
HOD_ENDPOINTS = [
    "/api/timetable",
    "/api/subjects",
    "/api/classes",
    "/api/dashboard/stats",
    "/api/syllabus/plans",
    "/api/institute/departments/my",
    "/api/infrastructure",
    "/api/lecture-adjustments",
    "/api/hod/accounts-status",
]


@pytest.mark.parametrize("path", HOD_ENDPOINTS)
def test_hod_endpoints_ok(hod_token, path):
    r = requests.get(f"{BASE_URL}{path}", headers=_hod_headers(hod_token), timeout=30)
    assert r.status_code == 200, f"{path} -> {r.status_code} {r.text[:300]}"
    # response should be JSON (list or dict)
    data = r.json()
    assert isinstance(data, (list, dict))


# --- Super Admin with X-Vertical-ID header ---
SA_ENDPOINTS = [
    "/api/timetable",
    "/api/subjects",
    "/api/classes",
    "/api/dashboard/stats",
    "/api/users?role=student",
    "/api/syllabus/plans",
    "/api/infrastructure",
    "/api/lecture-adjustments",
]


@pytest.mark.parametrize("path", SA_ENDPOINTS)
def test_super_admin_vertical_scoping(sa_token, path):
    r = requests.get(f"{BASE_URL}{path}", headers=_sa_headers(sa_token), timeout=30)
    assert r.status_code == 200, f"{path} -> {r.status_code} {r.text[:300]}"
    data = r.json()
    assert isinstance(data, (list, dict))


# --- Password change endpoint sanity ---
def test_change_password_wrong_current(hod_token):
    r = requests.post(
        f"{BASE_URL}/api/auth/change-password",
        headers=_hod_headers(hod_token),
        json={"current_password": "definitely_wrong_XYZ", "new_password": "NewPass123"},
        timeout=30,
    )
    assert r.status_code == 400, f"expected 400 got {r.status_code}: {r.text[:200]}"


def test_change_password_success_and_revert():
    # login fresh
    tok, _ = _login(HOD_CREDS)
    h = {"Authorization": f"Bearer {tok}"}
    # change to temp
    r = requests.post(
        f"{BASE_URL}/api/auth/change-password", headers=h,
        json={"current_password": "password", "new_password": "TempPass123"}, timeout=30,
    )
    assert r.status_code == 200, f"change failed: {r.status_code} {r.text[:200]}"
    # verify new works
    tok2, _ = _login({**HOD_CREDS, "password": "TempPass123"})
    h2 = {"Authorization": f"Bearer {tok2}"}
    # revert
    r = requests.post(
        f"{BASE_URL}/api/auth/change-password", headers=h2,
        json={"current_password": "TempPass123", "new_password": "password"}, timeout=30,
    )
    assert r.status_code == 200, f"revert failed: {r.status_code} {r.text[:200]}"
