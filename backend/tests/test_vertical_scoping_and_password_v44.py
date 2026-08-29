"""Iteration 44 tests: password change + vertical scoping for remaining modules + dept rename cascade."""
import os
import uuid
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://kolhapur-attend.preview.emergentagent.com").rstrip("/")
VERTICAL_ID = "71ca9fa5-b145-4072-aafa-76cbd7649672"


@pytest.fixture(scope="module")
def super_admin_token():
    r = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": "admin@sginstitute.in",
        "password": "Sgi@6811#@!",
        "role": "super_admin",
    }, timeout=30)
    assert r.status_code == 200, f"Super admin login failed: {r.status_code} {r.text}"
    return r.json()["access_token"]


@pytest.fixture(scope="module")
def hod_token():
    r = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": "sagar@sginstitute.in",
        "password": "password",
        "role": "hod",
    }, timeout=30)
    assert r.status_code == 200, f"HOD login failed: {r.status_code} {r.text}"
    return r.json()["access_token"]


def _h(token, vid=True):
    h = {"Authorization": f"Bearer {token}"}
    if vid:
        h["X-Vertical-ID"] = VERTICAL_ID
    return h


# ==================== Password Change ====================

def test_change_password_unauthenticated():
    r = requests.post(f"{BASE_URL}/api/auth/change-password", json={
        "current_password": "x", "new_password": "yyyyyy"
    }, timeout=30)
    assert r.status_code in (401, 403), f"Expected 401/403, got {r.status_code} {r.text}"


def test_change_password_wrong_current(hod_token):
    r = requests.post(f"{BASE_URL}/api/auth/change-password",
                      headers={"Authorization": f"Bearer {hod_token}"},
                      json={"current_password": "wrongpass", "new_password": "newpass123"}, timeout=30)
    assert r.status_code == 400
    assert "incorrect" in r.text.lower()


def test_change_password_success_and_revert(hod_token):
    # HOD changes password to temp, then back
    r = requests.post(f"{BASE_URL}/api/auth/change-password",
                      headers={"Authorization": f"Bearer {hod_token}"},
                      json={"current_password": "password", "new_password": "TempPass@123"}, timeout=30)
    assert r.status_code == 200, r.text
    assert "success" in r.json().get("message", "").lower()

    # verify new password works
    login = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": "sagar@sginstitute.in", "password": "TempPass@123", "role": "hod"
    }, timeout=30)
    assert login.status_code == 200, f"Login with new password failed: {login.text}"
    new_token = login.json()["access_token"]

    # revert
    r2 = requests.post(f"{BASE_URL}/api/auth/change-password",
                       headers={"Authorization": f"Bearer {new_token}"},
                       json={"current_password": "TempPass@123", "new_password": "password"}, timeout=30)
    assert r2.status_code == 200, r2.text

    # verify original password works
    r3 = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": "sagar@sginstitute.in", "password": "password", "role": "hod"
    }, timeout=30)
    assert r3.status_code == 200


# ==================== Vertical Scoping – accept X-Vertical-ID header ====================

@pytest.mark.parametrize("path", [
    "/api/mentor-batches",
    "/api/notices",
    "/api/special-events",
    "/api/marks",
    "/api/invites",
    "/api/syllabus/plans",
    "/api/lecture-adjustments",
    "/api/hod/accounts-status",
])
def test_endpoint_accepts_vertical_header(super_admin_token, path):
    r = requests.get(f"{BASE_URL}{path}", headers=_h(super_admin_token), timeout=30)
    assert r.status_code == 200, f"{path} -> {r.status_code} {r.text[:200]}"
    # Response is either a list or a dict containing list
    body = r.json()
    assert isinstance(body, (list, dict))


# ==================== Department Rename Cascade ====================

def test_department_rename_cascades(super_admin_token):
    # Create temp department
    unique_suffix = uuid.uuid4().hex[:6]
    old_name = f"TEST_DEPT_{unique_suffix}"
    new_name = f"TEST_DEPT_R_{unique_suffix}"

    r = requests.post(f"{BASE_URL}/api/institute/departments",
                      headers=_h(super_admin_token),
                      json={"name": old_name, "vertical_id": VERTICAL_ID}, timeout=30)
    assert r.status_code in (200, 201), f"Create dept failed: {r.status_code} {r.text}"
    body = r.json()
    dept = body.get("department") or body
    dept_id = dept.get("id")
    assert dept_id, f"No id in create response: {body}"

    # Create a temp user referencing this department
    from datetime import datetime, timezone
    test_user_email = f"testcascade_{unique_suffix}@example.com"

    # We can't easily insert user without full flow; use invites collection or POST /users if available.
    # Try POST /api/users first
    created_user_id = None
    r_user = requests.post(f"{BASE_URL}/api/users",
                           headers=_h(super_admin_token),
                           json={
                               "email": test_user_email,
                               "name": "TEST Cascade User",
                               "password": "Sgi@123456",
                               "role": "lecturer",
                               "department": old_name,
                               "vertical_id": VERTICAL_ID,
                           }, timeout=30)

    try:
        if r_user.status_code in (200, 201):
            u = r_user.json()
            created_user_id = u.get("id") or (u.get("user") or {}).get("id")

        # Rename department
        r_up = requests.put(f"{BASE_URL}/api/institute/departments/{dept_id}",
                            headers=_h(super_admin_token),
                            json={"name": new_name}, timeout=30)
        assert r_up.status_code == 200, f"Rename failed: {r_up.status_code} {r_up.text}"

        # Verify cascade on users
        if created_user_id:
            r_get = requests.get(f"{BASE_URL}/api/users",
                                 headers=_h(super_admin_token, vid=False), timeout=30)
            assert r_get.status_code == 200
            users = r_get.json()
            match = [u for u in users if u.get("id") == created_user_id]
            assert match, "Created test user not found in listing"
            assert match[0].get("department") == new_name, \
                f"Cascade failed: user.department is {match[0].get('department')}, expected {new_name}"
    finally:
        # Cleanup
        if created_user_id:
            requests.delete(f"{BASE_URL}/api/users/{created_user_id}",
                            headers=_h(super_admin_token), timeout=15)
        requests.delete(f"{BASE_URL}/api/institute/departments/{dept_id}",
                        headers=_h(super_admin_token), timeout=15)
