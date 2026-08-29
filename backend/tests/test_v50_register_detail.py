"""
Iteration 50 tests:
1) GET /api/attendance/my-register (lecturer): day-wise entries incl merged practical slots
2) GET /api/executive/class-attendance-detail: super admin / HOD same / HOD other / lecturer 403
3) GET /api/staff-accountability tolerant matching
"""
import os
import uuid
import pytest
import requests
from datetime import datetime, timezone, timedelta

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
VERTICAL_ID = "71ca9fa5-b145-4072-aafa-76cbd7649672"

CREDS = {
    "super_admin": {"email": "admin@sginstitute.in", "password": "Sgi@6811#@!", "role": "super_admin"},
    "hod": {"email": "sagar@sginstitute.in", "password": "password", "role": "hod"},
    "lecturer": {"email": "test.lecturer@sginstitute.in", "password": "Lect@123", "role": "lecturer"},
}


def _login(role_key):
    r = requests.post(f"{BASE_URL}/api/auth/login", json=CREDS[role_key])
    assert r.status_code == 200, f"login {role_key} failed: {r.status_code} {r.text}"
    return r.json()["access_token"]


@pytest.fixture(scope="module")
def tokens():
    return {k: _login(k) for k in CREDS}


def _h(token, vertical=False):
    h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    if vertical:
        h["X-Vertical-ID"] = VERTICAL_ID
    return h


# ---------- 1. my-register ----------
class TestMyRegister:
    def test_lecturer_register(self, tokens):
        r = requests.get(f"{BASE_URL}/api/attendance/my-register?days=30", headers=_h(tokens["lecturer"]))
        assert r.status_code == 200
        data = r.json()
        assert "days" in data and "today" in data
        assert isinstance(data["days"], list)
        # verify structure
        found_practical_merged = False
        for day in data["days"]:
            assert "date" in day and "day_name" in day and "entries" in day
            for e in day["entries"]:
                for k in ["subject_name", "subject_type", "branch", "year", "division", "batch", "slots", "time", "present", "total"]:
                    assert k in e, f"missing {k}"
                if e["subject_type"] == "practical" and len(e["slots"]) >= 2:
                    found_practical_merged = True
        # main agent confirmed practical merged block exists
        assert found_practical_merged, "expected at least one merged practical entry with slots >=2"

    def test_no_auth(self):
        r = requests.get(f"{BASE_URL}/api/attendance/my-register")
        assert r.status_code in (401, 403)


# ---------- 2. class-attendance-detail ----------
class TestClassAttendanceDetail:
    endpoint = "/api/executive/class-attendance-detail"
    params = {"department": "Computer Science & Engineering", "year": 2, "division": "A"}

    def test_super_admin_access(self, tokens):
        r = requests.get(f"{BASE_URL}{self.endpoint}", params=self.params, headers=_h(tokens["super_admin"], vertical=True))
        assert r.status_code == 200, r.text
        d = r.json()
        for k in ["present_students", "absent_students", "unmarked_students", "slots", "total_students"]:
            assert k in d
        assert isinstance(d["present_students"], list)
        assert isinstance(d["slots"], list)
        # each slot has status one of filled/missed/upcoming
        for s in d["slots"]:
            assert s["status"] in ("filled", "missed", "upcoming")
            assert "subject_name" in s and "lecturer_name" in s

    def test_hod_same_dept(self, tokens):
        r = requests.get(f"{BASE_URL}{self.endpoint}", params=self.params, headers=_h(tokens["hod"]))
        assert r.status_code == 200, r.text

    def test_hod_other_dept_403(self, tokens):
        p = dict(self.params, department="Mechanical Engineering")
        r = requests.get(f"{BASE_URL}{self.endpoint}", params=p, headers=_h(tokens["hod"]))
        assert r.status_code == 403, r.text

    def test_lecturer_403(self, tokens):
        r = requests.get(f"{BASE_URL}{self.endpoint}", params=self.params, headers=_h(tokens["lecturer"]))
        assert r.status_code == 403, r.text


# ---------- 3. staff-accountability tolerant matching ----------
class TestStaffAccountabilityTolerant:
    """Insert temp timetable+subject and attendance, verify tolerant match."""

    @pytest.fixture(scope="class")
    def setup_temp(self, tokens):
        """Create temp subject + timetable slot for today (past time) and attendance marked by test.lecturer
        under a DIFFERENT subject_id but same slot -> tolerant match should hide from missed.
        Also create a second scheduled slot with no attendance -> should appear as missed.
        """
        from pymongo import MongoClient
        mongo_url = os.environ.get("MONGO_URL")
        db_name = os.environ.get("DB_NAME")
        client = MongoClient(mongo_url)
        db = client[db_name]

        # find test.lecturer id
        lect = db.users.find_one({"email": "test.lecturer@sginstitute.in"}, {"_id": 0, "id": 1})
        assert lect
        lid = lect["id"]

        ist_now = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
        dow = ist_now.weekday()

        # Create two temp subjects
        sub_covered = {"id": "TEST-sub-cov-" + uuid.uuid4().hex[:6], "name": "TEST_Covered_Sub",
                       "subject_type": "theory", "branch": "Computer Science & Engineering",
                       "year": 2, "vertical_id": VERTICAL_ID}
        sub_alt = {"id": "TEST-sub-alt-" + uuid.uuid4().hex[:6], "name": "TEST_Alt_Sub",
                   "subject_type": "theory", "branch": "Computer Science & Engineering",
                   "year": 2, "vertical_id": VERTICAL_ID}
        sub_uncov = {"id": "TEST-sub-un-" + uuid.uuid4().hex[:6], "name": "TEST_Uncovered_Sub",
                     "subject_type": "theory", "branch": "Computer Science & Engineering",
                     "year": 2, "vertical_id": VERTICAL_ID}
        db.subjects.insert_many([sub_covered, sub_alt, sub_uncov])

        # timetable: slot 1 (ended by now assumed) scheduled with sub_covered
        # slot 2 with sub_uncov (also ended)
        tt1 = {"id": "TEST-tt-" + uuid.uuid4().hex[:6],
               "day_of_week": dow, "slot_number": 1,
               "subject_id": sub_covered["id"], "lecturer_id": lid,
               "branch": "Computer Science & Engineering", "year": 2, "division": "A",
               "batch": None, "vertical_id": VERTICAL_ID}
        tt2 = {"id": "TEST-tt-" + uuid.uuid4().hex[:6],
               "day_of_week": dow, "slot_number": 3,
               "subject_id": sub_uncov["id"], "lecturer_id": lid,
               "branch": "Computer Science & Engineering", "year": 2, "division": "A",
               "batch": None, "vertical_id": VERTICAL_ID}
        db.timetable.insert_many([tt1, tt2])

        # attendance record by test.lecturer at slot 1 but for sub_alt (different subject_id)
        # Should be tolerantly matched (same marked_by+slot) -> NOT missed
        today = ist_now.strftime("%Y-%m-%d")
        att_id = "TEST-att-" + uuid.uuid4().hex[:6]
        att = {"id": att_id, "student_id": "TEST-fake-stu", "subject_id": sub_alt["id"],
               "slot_number": 1, "date": today, "status": "present",
               "marked_by": lid, "marked_at": datetime.now(timezone.utc).isoformat()}
        db.attendance.insert_one(att)

        yield {"lid": lid, "sub_covered": sub_covered["id"], "sub_alt": sub_alt["id"],
               "sub_uncov": sub_uncov["id"], "tt_ids": [tt1["id"], tt2["id"]],
               "att_ids": [att_id]}

        # Cleanup
        db.subjects.delete_many({"id": {"$in": [sub_covered["id"], sub_alt["id"], sub_uncov["id"]]}})
        db.timetable.delete_many({"id": {"$in": [tt1["id"], tt2["id"]]}})
        db.attendance.delete_many({"id": {"$in": [att_id]}})
        client.close()

    def test_tolerant_matching(self, tokens, setup_temp):
        # Skip if slots not yet ended (before slot end times)
        ist_now = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
        now_hm = ist_now.strftime("%H:%M")
        # slot 1 end typically ~09:15, slot 2 end ~10:15 - if now < 10:15 the uncovered slot may not appear
        r = requests.get(f"{BASE_URL}/api/staff-accountability", headers=_h(tokens["super_admin"], vertical=True))
        assert r.status_code == 200, r.text
        data = r.json()

        lid = setup_temp["lid"]
        # find missed_classes for lecturer
        missed = []
        all_names = []
        for dept in data["departments"]:
            for nf in dept.get("not_filled", []):
                all_names.append(nf.get("name"))
                missed.extend(nf.get("missed_classes", []))
        print(f"DEBUG summary={data['summary']} names_not_filled={all_names} missed_subjects={[m.get('subject_name') for m in missed]}")
        print(f"DEBUG depts={[(d['name'], d.get('not_filled_count'), d.get('missed_class_count'), d.get('total_staff')) for d in data['departments']]}")

        # Check: slot 1 (tolerantly matched) should NOT be in missed
        for m in missed:
            assert not (1 in (m.get("slots") or []) and m.get("subject_name") == "TEST_Covered_Sub"), \
                "TEST_Covered_Sub slot 1 should be tolerantly matched (hidden from missed)"

        # If slot 3 has ended, uncovered slot should appear as missed
        if now_hm > "14:00":
            uncov_missed = any(
                m.get("subject_name") == "TEST_Uncovered_Sub" and 3 in (m.get("slots") or [])
                for m in missed
            )
            assert uncov_missed, "Expected TEST_Uncovered_Sub slot 3 to appear in missed_classes"
        else:
            print(f"NOTE: now_hm={now_hm} - slot 3 not ended, skipping uncovered assertion")


# ---------- 4. edit-request duplicate ----------
class TestEditRequestDuplicate:
    def test_create_and_duplicate(self, tokens):
        # Use a past-date slot to create request
        past_date = (datetime.now(timezone.utc) - timedelta(days=3)).strftime("%Y-%m-%d")
        payload = {
            "subject_id": "TEST-editreq-sub-" + uuid.uuid4().hex[:6],
            "date": past_date,
            "slot_number": 5,
            "branch": "Computer Science & Engineering",
            "year": 2,
            "division": "A",
            "reason": "TEST duplicate check"
        }
        r1 = requests.post(f"{BASE_URL}/api/attendance/edit-requests", json=payload, headers=_h(tokens["lecturer"]))
        assert r1.status_code == 200, r1.text
        r2 = requests.post(f"{BASE_URL}/api/attendance/edit-requests", json=payload, headers=_h(tokens["lecturer"]))
        assert r2.status_code == 400
        assert "already pending" in r2.text.lower()

        # cleanup
        from pymongo import MongoClient
        client = MongoClient(os.environ.get("MONGO_URL"))
        db = client[os.environ.get("DB_NAME")]
        db.attendance_edit_requests.delete_one({"id": r1.json()["id"]})
        db.notifications.delete_many({"reference_id": r1.json()["id"]})
        client.close()
