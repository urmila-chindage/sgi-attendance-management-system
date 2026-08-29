"""Executive Dashboard endpoints - backend tests"""
import os
import json
import csv
import io
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://kolhapur-attend.preview.emergentagent.com').rstrip('/')
VERTICAL_ID = "71ca9fa5-b145-4072-aafa-76cbd7649672"
SUPER_ADMIN_EMAIL = "admin@sginstitute.in"
SUPER_ADMIN_PASSWORD = "Sgi@6811#@!"


@pytest.fixture(scope="module")
def token():
    r = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": SUPER_ADMIN_EMAIL,
        "password": SUPER_ADMIN_PASSWORD,
        "role": "super_admin",
    }, timeout=30)
    assert r.status_code == 200, f"Login failed: {r.status_code} {r.text}"
    data = r.json()
    tok = data.get("access_token") or data.get("token")
    assert tok, f"No token in response: {data}"
    return tok


@pytest.fixture(scope="module")
def headers(token):
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


# ---------- all-verticals-summary ----------
def test_all_verticals_summary(headers):
    r = requests.get(f"{BASE_URL}/api/executive/all-verticals-summary", headers=headers, timeout=30)
    assert r.status_code == 200, r.text
    data = r.json()
    assert "verticals" in data and isinstance(data["verticals"], list)
    assert "grand_totals" in data
    gt = data["grand_totals"]
    for k in ["students", "lecturers", "departments", "verticals"]:
        assert k in gt
    # Engineering vertical should be present
    assert any(v["id"] == VERTICAL_ID for v in data["verticals"])


def test_all_verticals_summary_requires_auth():
    r = requests.get(f"{BASE_URL}/api/executive/all-verticals-summary", timeout=30)
    assert r.status_code in (401, 403)


# ---------- vertical-stats ----------
def test_vertical_stats(headers):
    r = requests.get(f"{BASE_URL}/api/executive/vertical-stats/{VERTICAL_ID}", headers=headers, timeout=30)
    assert r.status_code == 200, r.text
    data = r.json()
    for k in ["vertical", "counts", "today_attendance", "departments", "year_distribution"]:
        assert k in data
    counts = data["counts"]
    for k in ["students", "lecturers", "hods", "departments", "subjects", "classes"]:
        assert k in counts
    assert counts["students"] >= 0
    # Depts should include Computer Science & Engineering
    dept_names = [d["name"] for d in data["departments"]]
    assert "Computer Science & Engineering" in dept_names


def test_vertical_stats_not_found(headers):
    r = requests.get(f"{BASE_URL}/api/executive/vertical-stats/nonexistent-id", headers=headers, timeout=30)
    assert r.status_code == 404


# ---------- attendance-trends ----------
def test_attendance_trends_default_7_days(headers):
    r = requests.get(f"{BASE_URL}/api/executive/attendance-trends/{VERTICAL_ID}?days=7", headers=headers, timeout=30)
    assert r.status_code == 200, r.text
    data = r.json()
    assert "trends" in data and "department_trends" in data
    # Trends should have 7 entries when students exist
    if data["trends"]:
        assert len(data["trends"]) == 7
        for t in data["trends"]:
            for k in ["date", "day", "total", "present", "percentage"]:
                assert k in t


# ---------- backup JSON ----------
def test_backup_json(headers):
    r = requests.get(f"{BASE_URL}/api/executive/backup/{VERTICAL_ID}", headers=headers, timeout=60)
    assert r.status_code == 200, r.text
    data = json.loads(r.content)
    assert "vertical" in data and "collections" in data and "exported_at" in data
    assert "users" in data["collections"]


# ---------- backup CSV ----------
def test_backup_csv(headers):
    r = requests.get(f"{BASE_URL}/api/executive/backup-csv/{VERTICAL_ID}", headers=headers, timeout=60)
    assert r.status_code == 200, r.text
    text = r.content.decode('utf-8')
    reader = csv.reader(io.StringIO(text))
    rows = list(reader)
    assert len(rows) >= 1
    expected_header = ["name", "email", "mobile", "role", "department", "year", "division", "roll_number", "prn"]
    assert rows[0] == expected_header
    # Should have some user rows
    assert len(rows) > 1, "Expected user data rows in CSV"


# ---------- reset ----------
def test_reset_wrong_confirm_returns_400(headers):
    r = requests.post(
        f"{BASE_URL}/api/executive/reset/{VERTICAL_ID}",
        headers=headers,
        json={"confirm": "WRONG_NAME"},
        timeout=30,
    )
    assert r.status_code == 400, r.text
    detail = r.json().get("detail", "")
    assert "institute name" in detail.lower() or "confirm" in detail.lower()


def test_reset_empty_confirm_returns_400(headers):
    r = requests.post(
        f"{BASE_URL}/api/executive/reset/{VERTICAL_ID}",
        headers=headers,
        json={},
        timeout=30,
    )
    assert r.status_code == 400


def test_reset_nonexistent_vertical(headers):
    r = requests.post(
        f"{BASE_URL}/api/executive/reset/nonexistent",
        headers=headers,
        json={"confirm": "x"},
        timeout=30,
    )
    assert r.status_code == 404
