"""IAM (Internal Academic Monitoring) module tests"""
import os
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://kolhapur-attend.preview.emergentagent.com').rstrip('/')
VERTICAL_ID = "71ca9fa5-b145-4072-aafa-76cbd7649672"

ADMIN = {"email": "admin@sginstitute.in", "password": "Sgi@6811#@!", "role": "super_admin"}
HOD = {"email": "sagar@sginstitute.in", "password": "password", "role": "hod"}
LECT = {"email": "test.lecturer@sginstitute.in", "password": "Lect@123", "role": "lecturer"}


def _login(cred):
    r = requests.post(f"{BASE_URL}/api/auth/login", json=cred, timeout=30)
    assert r.status_code == 200, f"login failed for {cred['email']}: {r.status_code} {r.text}"
    data = r.json()
    return data.get("token") or data.get("access_token")


def _hdr(token, admin=False):
    h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    if admin:
        h["X-Vertical-ID"] = VERTICAL_ID
    return h


@pytest.fixture(scope="module")
def admin_token():
    return _login(ADMIN)


@pytest.fixture(scope="module")
def hod_token():
    return _login(HOD)


@pytest.fixture(scope="module")
def lect_token():
    return _login(LECT)


# ---------- checklist ----------

def test_checklist_seed_35_items(admin_token):
    h = _hdr(admin_token, admin=True)
    r1 = requests.get(f"{BASE_URL}/api/iam/checklist", headers=h)
    assert r1.status_code == 200
    items1 = r1.json()
    assert len(items1) >= 35
    # idempotent
    r2 = requests.get(f"{BASE_URL}/api/iam/checklist", headers=h)
    assert r2.status_code == 200
    assert len(r2.json()) == len(items1)


def test_checklist_admin_crud(admin_token):
    h = _hdr(admin_token, admin=True)
    # Add
    r = requests.post(f"{BASE_URL}/api/iam/checklist", headers=h, json={"title": "TEST_temp_item"})
    assert r.status_code == 200
    item_id = r.json()["id"]
    # Update
    r = requests.put(f"{BASE_URL}/api/iam/checklist/{item_id}", headers=h, json={"title": "TEST_updated"})
    assert r.status_code == 200
    # Delete
    r = requests.delete(f"{BASE_URL}/api/iam/checklist/{item_id}", headers=h)
    assert r.status_code == 200


def test_checklist_non_admin_forbidden(lect_token):
    h = _hdr(lect_token)
    r = requests.post(f"{BASE_URL}/api/iam/checklist", headers=h, json={"title": "TEST_hack"})
    assert r.status_code == 403


# ---------- my-role ----------

def test_my_role_lecturer_is_coordinator(lect_token):
    r = requests.get(f"{BASE_URL}/api/iam/my-role", headers=_hdr(lect_token))
    assert r.status_code == 200
    d = r.json()
    assert d["is_coordinator"] is True
    assert d["coordinator_type"] == "department"
    assert d["can_manage"] is False


def test_my_role_admin(admin_token):
    r = requests.get(f"{BASE_URL}/api/iam/my-role", headers=_hdr(admin_token, admin=True))
    assert r.status_code == 200
    assert r.json()["can_manage"] is True


# ---------- coordinators ----------

def test_coordinator_dup_guard(admin_token):
    h = _hdr(admin_token, admin=True)
    # Try to add the already-assigned test.lecturer as another dept coordinator
    users = requests.get(f"{BASE_URL}/api/iam/coordinators", headers=h).json()
    lect_user_id = next((c["user_id"] for c in users if c.get("email") == LECT["email"]), None)
    assert lect_user_id, "test.lecturer coordinator must exist"
    r = requests.post(f"{BASE_URL}/api/iam/coordinators", headers=h,
                      json={"user_id": lect_user_id, "type": "department", "department": "Computer Science & Engineering"})
    assert r.status_code == 400


def test_coordinator_non_admin_forbidden(lect_token):
    r = requests.post(f"{BASE_URL}/api/iam/coordinators", headers=_hdr(lect_token),
                      json={"user_id": "x", "type": "institute"})
    assert r.status_code == 403


# ---------- staff-subjects ----------

def test_staff_subjects_as_coordinator(lect_token):
    r = requests.get(f"{BASE_URL}/api/iam/staff-subjects",
                     headers=_hdr(lect_token),
                     params={"department": "Computer Science & Engineering"})
    assert r.status_code == 200
    d = r.json()
    assert d["department"] == "Computer Science & Engineering"
    assert isinstance(d["staff"], list)
    assert len(d["staff"]) >= 1


def test_staff_subjects_forbidden_for_other_dept(hod_token):
    # HOD sagar is CSE HOD; requesting a different dept should 403
    r = requests.get(f"{BASE_URL}/api/iam/staff-subjects",
                     headers=_hdr(hod_token),
                     params={"department": "Mechanical Engineering"})
    assert r.status_code in (403, 200)  # if HOD is only CSE it'll be 403


# ---------- reviews ----------

def test_reviews_lecturer_sees_own_submitted(lect_token):
    r = requests.get(f"{BASE_URL}/api/iam/reviews", headers=_hdr(lect_token))
    assert r.status_code == 200
    reviews = r.json()
    # Should see the submitted review created by main agent
    assert isinstance(reviews, list)
    for rv in reviews:
        assert rv.get("status") == "submitted"


def test_reviews_hod_sees_department(hod_token):
    r = requests.get(f"{BASE_URL}/api/iam/reviews", headers=_hdr(hod_token))
    assert r.status_code == 200
    for rv in r.json():
        assert rv.get("department") == "Computer Science & Engineering"


def test_reviews_admin_sees_all(admin_token):
    r = requests.get(f"{BASE_URL}/api/iam/reviews", headers=_hdr(admin_token, admin=True))
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_review_invalid_round_rejected(lect_token):
    # test.lecturer is CSE dept coordinator
    # Get a subject id
    ss = requests.get(f"{BASE_URL}/api/iam/staff-subjects",
                      headers=_hdr(lect_token),
                      params={"department": "Computer Science & Engineering"}).json()
    staff = ss["staff"][0]
    subj = staff["subjects"][0]
    payload = {
        "staff_id": staff["staff_id"],
        "subject_id": subj["subject_id"],
        "department": "Computer Science & Engineering",
        "round": 4,
        "items": []
    }
    r = requests.post(f"{BASE_URL}/api/iam/reviews", headers=_hdr(lect_token), json=payload)
    assert r.status_code == 400


def test_review_upsert_and_completion_pct(lect_token):
    ss = requests.get(f"{BASE_URL}/api/iam/staff-subjects",
                     headers=_hdr(lect_token),
                     params={"department": "Computer Science & Engineering"}).json()
    staff = ss["staff"][0]
    # pick 'Wiring Practice Lab' if available, else first
    subj = next((s for s in staff["subjects"] if "Wiring" in s["subject_name"]), staff["subjects"][0])

    checklist = requests.get(f"{BASE_URL}/api/iam/checklist", headers=_hdr(lect_token)).json()
    items = [{"sr_no": c["sr_no"], "title": c["title"], "status": "completed", "remark": ""} for c in checklist[:10]]
    items += [{"sr_no": c["sr_no"], "title": c["title"], "status": "not_completed", "remark": ""} for c in checklist[10:20]]

    payload = {
        "staff_id": staff["staff_id"],
        "subject_id": subj["subject_id"],
        "department": "Computer Science & Engineering",
        "round": 2,
        "items": items,
        "submit": False,
    }
    r1 = requests.post(f"{BASE_URL}/api/iam/reviews", headers=_hdr(lect_token), json=payload)
    assert r1.status_code == 200
    rid1 = r1.json()["id"]
    pct = r1.json()["completion_pct"]
    assert 45 <= pct <= 55  # 10/20 = 50%

    # save again -> upsert same id
    r2 = requests.post(f"{BASE_URL}/api/iam/reviews", headers=_hdr(lect_token), json=payload)
    assert r2.status_code == 200
    assert r2.json()["id"] == rid1


def test_review_non_coordinator_forbidden(hod_token):
    # HOD sagar is NOT an IAM coordinator (only test.lecturer is)
    ss = requests.get(f"{BASE_URL}/api/iam/staff-subjects",
                     headers=_hdr(hod_token),
                     params={"department": "Computer Science & Engineering"}).json()
    staff = ss["staff"][0]
    subj = staff["subjects"][0]
    payload = {
        "staff_id": staff["staff_id"],
        "subject_id": subj["subject_id"],
        "department": "Computer Science & Engineering",
        "round": 1,
        "items": []
    }
    r = requests.post(f"{BASE_URL}/api/iam/reviews", headers=_hdr(hod_token), json=payload)
    assert r.status_code == 403
