"""Tests for Day-wise Attendance Register endpoints (iteration 42)."""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    # fallback to frontend .env
    with open("/app/frontend/.env") as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL="):
                BASE_URL = line.split("=", 1)[1].strip().rstrip("/")

API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def super_admin_token():
    r = requests.post(f"{API}/auth/login", json={
        "email": "admin@sginstitute.in",
        "password": "Sgi@6811#@!",
        "role": "super_admin",
    }, timeout=15)
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
    return r.json().get("access_token") or r.json().get("token")


@pytest.fixture(scope="module")
def sa_headers(super_admin_token):
    return {"Authorization": f"Bearer {super_admin_token}"}


def test_daywise_register_requires_auth():
    r = requests.get(f"{API}/reports/daywise-register", params={
        "subject_id": "fake",
        "from_date": "2026-07-01",
        "to_date": "2026-07-03",
    }, timeout=10)
    assert r.status_code in (401, 403), f"expected 401/403, got {r.status_code}"


def test_daywise_register_export_requires_auth():
    r = requests.get(f"{API}/reports/daywise-register/export", params={
        "subject_id": "fake",
        "from_date": "2026-07-01",
        "to_date": "2026-07-03",
    }, timeout=10)
    assert r.status_code in (401, 403)


def test_daywise_register_fake_subject_returns_404(sa_headers):
    r = requests.get(f"{API}/reports/daywise-register", params={
        "subject_id": "fake",
        "from_date": "2026-07-01",
        "to_date": "2026-07-03",
    }, headers=sa_headers, timeout=15)
    assert r.status_code == 404, f"expected 404, got {r.status_code} body={r.text[:200]}"
    body = r.json()
    detail = body.get("detail") or body.get("message") or ""
    assert "not found" in detail.lower() or "subject" in detail.lower()


def test_daywise_register_export_fake_subject_returns_404(sa_headers):
    r = requests.get(f"{API}/reports/daywise-register/export", params={
        "subject_id": "fake",
        "from_date": "2026-07-01",
        "to_date": "2026-07-03",
    }, headers=sa_headers, timeout=15)
    assert r.status_code == 404, f"expected 404, got {r.status_code} body={r.text[:200]}"


def test_daywise_register_missing_params(sa_headers):
    # Missing subject_id, from_date, to_date -> 422
    r = requests.get(f"{API}/reports/daywise-register", headers=sa_headers, timeout=10)
    assert r.status_code == 422
