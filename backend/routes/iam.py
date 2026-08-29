from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
from datetime import datetime, timezone, timedelta
import uuid

from database import db
from auth import get_current_user, check_role
from models.schemas import UserRole

router = APIRouter()

ADMIN_ROLES = [UserRole.SUPER_ADMIN, UserRole.INSTITUTE_ADMIN, UserRole.PRINCIPAL]

DEFAULT_CHECKLIST = [
    "Faculty Profile – D16",
    "Vision and Mission of MSBTE",
    "Vision and Mission of the INSTITUTE",
    "Vision and Mission of the PROGRAM",
    "Program Outcomes (POs), Program Specific Outcomes (PSOs)",
    "Program Educational Objectives (PEOs), DK List",
    "Academic Calendar (MSBTE)",
    "Academic Calendar (INSTITUTE)",
    "Academic Calendar (PROGRAM)",
    "Individual Time Table",
    "Students Roll Call List with Contact Numbers",
    "Teaching and Examination Scheme & Syllabus",
    "Course Plan with K1, K2A and K2B (if applicable)",
    "Rubrics for Assessment of Practicals",
    "Contents Beyond the Prescribed Syllabus",
    "Progressive Assessment of Practicals (K-3)",
    "Allocated Self Learning Activity List with mapping of CO's (if applicable)",
    "Rubrics for Assessment of Self Learning Activity (if applicable)",
    "Progressive Assessment of Self Learning Activity (K-6) (if applicable)",
    "Tutorial Problems/Worksheets (if applicable)",
    "Question Bank Created",
    "Question Bank Maintained & Updated",
    "Question Bank allocated with CO Mapping",
    "Class Test Papers (CT-I & CT-II) with Marking scheme",
    "Moderation Report of Class Tests I and II",
    "Class Test Attendance (CT-I & CT-II)",
    "Result Analysis of Class Test (CT-I & CT-II)",
    "Attainment of CO's (CT-I and CT-II)",
    "Feed Back, Feedback Analysis & Appreciation Letter",
    "Action Taken on Feedback",
    "Office Order (Institute, Department)",
    "Study Materials (Notes, PPTs, MSBTE Question Papers and Marking Scheme)",
    "Progressive Assessment of Theory (K-5 to be attached)",
    "Teaching Diary / Daily Teaching Record",
    "SGF File Record",
]

VALID_STATUSES = ["completed", "not_completed", "pending"]


async def _get_coordinator(user_id: str, vertical_id: Optional[str]):
    q = {"user_id": user_id}
    if vertical_id:
        q["vertical_id"] = vertical_id
    return await db.iam_coordinators.find_one(q, {"_id": 0})


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


def _academic_year():
    ist = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
    start = ist.year if ist.month >= 6 else ist.year - 1
    return f"{start}-{str(start + 1)[-2:]}"


def _today_ist():
    return (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d")


# ==================== MY ROLE ====================

@router.get("/iam/my-role")
async def get_my_iam_role(current_user: dict = Depends(get_current_user)):
    coord = await _get_coordinator(current_user["id"], current_user.get("vertical_id"))
    return {
        "is_coordinator": bool(coord),
        "coordinator_type": coord.get("type") if coord else None,
        "coordinator_department": coord.get("department") if coord else None,
        "can_manage": current_user["role"] in ADMIN_ROLES,
    }


# ==================== COORDINATORS (COMMITTEE) ====================

@router.get("/iam/coordinators")
async def list_coordinators(current_user: dict = Depends(get_current_user)):
    q = {}
    if current_user.get("vertical_id"):
        q["vertical_id"] = current_user["vertical_id"]
    coords = await db.iam_coordinators.find(q, {"_id": 0}).to_list(100)
    coords.sort(key=lambda c: (c.get("type") != "institute", c.get("department") or ""))
    return coords


@router.post("/iam/coordinators")
async def assign_coordinator(
    data: dict,
    current_user: dict = Depends(check_role(ADMIN_ROLES))
):
    user_id = data.get("user_id")
    ctype = data.get("type")
    department = data.get("department")
    if not user_id or ctype not in ["institute", "department"]:
        raise HTTPException(status_code=400, detail="user_id and valid type required")
    if ctype == "department" and not department:
        raise HTTPException(status_code=400, detail="department required for department coordinator")

    staff = await db.users.find_one({"id": user_id, "role": {"$in": [UserRole.LECTURER, UserRole.HOD]}}, {"_id": 0, "password": 0})
    if not staff:
        raise HTTPException(status_code=404, detail="Staff member not found")

    vertical_id = current_user.get("vertical_id") or staff.get("vertical_id")

    # One institute coordinator per vertical; one coordinator per department
    dup_q = {"vertical_id": vertical_id, "type": ctype}
    if ctype == "department":
        dup_q["department"] = department
    existing = await db.iam_coordinators.find_one(dup_q, {"_id": 0})
    if existing:
        label = "Institute Academic Coordinator" if ctype == "institute" else f"coordinator for {department}"
        raise HTTPException(status_code=400, detail=f"{existing['name']} is already the {label}. Remove them first.")

    already = await db.iam_coordinators.find_one({"user_id": user_id, "vertical_id": vertical_id}, {"_id": 0})
    if already:
        raise HTTPException(status_code=400, detail=f"{staff['name']} is already a coordinator")

    doc = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "name": staff.get("name"),
        "email": staff.get("email"),
        "staff_role": staff.get("role"),
        "type": ctype,
        "department": department if ctype == "department" else None,
        "vertical_id": vertical_id,
        "assigned_by": current_user.get("name") or current_user.get("email"),
        "assigned_at": _now_iso(),
    }
    await db.iam_coordinators.insert_one(doc)
    doc.pop("_id", None)
    return doc


@router.delete("/iam/coordinators/{coord_id}")
async def remove_coordinator(
    coord_id: str,
    current_user: dict = Depends(check_role(ADMIN_ROLES))
):
    res = await db.iam_coordinators.delete_one({"id": coord_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Coordinator not found")
    return {"message": "Coordinator removed"}


# ==================== CHECKLIST (RUBRICS) ====================

async def _ensure_checklist(vertical_id: Optional[str]):
    q = {"vertical_id": vertical_id}
    count = await db.iam_checklist.count_documents(q)
    if count == 0:
        docs = [{
            "id": str(uuid.uuid4()),
            "sr_no": i + 1,
            "title": title,
            "vertical_id": vertical_id,
            "created_at": _now_iso(),
        } for i, title in enumerate(DEFAULT_CHECKLIST)]
        await db.iam_checklist.insert_many(docs)


@router.get("/iam/checklist")
async def get_checklist(current_user: dict = Depends(get_current_user)):
    vertical_id = current_user.get("vertical_id")
    await _ensure_checklist(vertical_id)
    items = await db.iam_checklist.find({"vertical_id": vertical_id}, {"_id": 0}).to_list(200)
    items.sort(key=lambda x: x.get("sr_no", 0))
    return items


@router.post("/iam/checklist")
async def add_checklist_item(
    data: dict,
    current_user: dict = Depends(check_role(ADMIN_ROLES))
):
    title = (data.get("title") or "").strip()
    if not title:
        raise HTTPException(status_code=400, detail="title required")
    vertical_id = current_user.get("vertical_id")
    max_item = await db.iam_checklist.find({"vertical_id": vertical_id}, {"_id": 0, "sr_no": 1}).sort("sr_no", -1).to_list(1)
    doc = {
        "id": str(uuid.uuid4()),
        "sr_no": (max_item[0]["sr_no"] + 1) if max_item else 1,
        "title": title,
        "vertical_id": vertical_id,
        "created_at": _now_iso(),
    }
    await db.iam_checklist.insert_one(doc)
    doc.pop("_id", None)
    return doc


@router.put("/iam/checklist/{item_id}")
async def update_checklist_item(
    item_id: str,
    data: dict,
    current_user: dict = Depends(check_role(ADMIN_ROLES))
):
    title = (data.get("title") or "").strip()
    if not title:
        raise HTTPException(status_code=400, detail="title required")
    res = await db.iam_checklist.update_one({"id": item_id}, {"$set": {"title": title}})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"message": "Updated"}


@router.delete("/iam/checklist/{item_id}")
async def delete_checklist_item(
    item_id: str,
    current_user: dict = Depends(check_role(ADMIN_ROLES))
):
    res = await db.iam_checklist.delete_one({"id": item_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"message": "Deleted"}


# ==================== STAFF & ALLOTTED SUBJECTS ====================

@router.get("/iam/staff-subjects")
async def get_staff_subjects(
    department: str,
    current_user: dict = Depends(get_current_user)
):
    """Staff of a department with their allotted subjects (from timetable)."""
    vertical_id = current_user.get("vertical_id")
    coord = await _get_coordinator(current_user["id"], vertical_id)
    is_admin = current_user["role"] in ADMIN_ROLES
    is_hod = current_user["role"] == UserRole.HOD and current_user.get("department") == department
    has_assignment = False
    if coord and not is_admin:
        has_assignment = bool(await db.iam_assignments.find_one(
            {"coordinator_user_id": current_user["id"], "department": department,
             **({"vertical_id": vertical_id} if vertical_id else {})}, {"_id": 1}))
    if not (is_admin or is_hod or (coord and (coord["type"] == "institute" or coord.get("department") == department or has_assignment))):
        raise HTTPException(status_code=403, detail="Not authorized for this department")

    tt_q = {"branch": department, "lecturer_id": {"$ne": None}}
    if vertical_id:
        tt_q["vertical_id"] = vertical_id
    slots = await db.timetable.find(tt_q, {"_id": 0, "lecturer_id": 1, "subject_id": 1}).to_list(3000)

    pairs = {(s["lecturer_id"], s["subject_id"]) for s in slots if s.get("lecturer_id") and s.get("subject_id")}
    lecturer_ids = list({p[0] for p in pairs})
    subject_ids = list({p[1] for p in pairs})

    lecturers = await db.users.find({"id": {"$in": lecturer_ids}}, {"_id": 0, "id": 1, "name": 1, "role": 1, "department": 1}).to_list(500)
    subjects = await db.subjects.find({"id": {"$in": subject_ids}}, {"_id": 0, "id": 1, "name": 1, "code": 1, "year": 1, "subject_type": 1}).to_list(500)
    lec_map = {l["id"]: l for l in lecturers}
    sub_map = {s["id"]: s for s in subjects}

    staff_map = {}
    for lid, sid in pairs:
        lec = lec_map.get(lid)
        sub = sub_map.get(sid)
        if not lec or not sub:
            continue
        entry = staff_map.setdefault(lid, {
            "staff_id": lid,
            "staff_name": lec["name"],
            "staff_role": lec.get("role"),
            "subjects": [],
        })
        entry["subjects"].append({
            "subject_id": sid,
            "subject_name": sub["name"],
            "subject_code": sub.get("code"),
            "year": sub.get("year"),
            "subject_type": sub.get("subject_type"),
        })

    staff_list = sorted(staff_map.values(), key=lambda x: x["staff_name"])
    for s in staff_list:
        s["subjects"].sort(key=lambda x: x["subject_name"])
    return {"department": department, "staff": staff_list}


# ==================== ROUND ASSIGNMENTS (CROSS-DEPT MONITORING) ====================

@router.get("/iam/assignments")
async def list_assignments(
    round: Optional[int] = None,
    current_user: dict = Depends(get_current_user)
):
    q = {}
    if current_user.get("vertical_id"):
        q["vertical_id"] = current_user["vertical_id"]
    if round:
        q["round"] = round
    if current_user["role"] not in ADMIN_ROLES:
        q["coordinator_user_id"] = current_user["id"]
    assignments = await db.iam_assignments.find(q, {"_id": 0}).to_list(200)
    assignments.sort(key=lambda a: (a.get("round") or 0, a.get("department") or ""))
    return assignments


@router.post("/iam/assignments")
async def save_assignment(
    data: dict,
    current_user: dict = Depends(check_role(ADMIN_ROLES))
):
    """Assign a department + monitoring date window to a coordinator for a round.
    Upserts by coordinator + round."""
    required = ["coordinator_user_id", "round", "department", "start_date", "end_date"]
    for f in required:
        if not data.get(f):
            raise HTTPException(status_code=400, detail=f"{f} is required")
    rnd = int(data["round"])
    if rnd not in [1, 2, 3]:
        raise HTTPException(status_code=400, detail="round must be 1, 2 or 3")
    if data["end_date"] < data["start_date"]:
        raise HTTPException(status_code=400, detail="end_date must be after start_date")

    vertical_id = current_user.get("vertical_id")
    coord = await db.iam_coordinators.find_one({"user_id": data["coordinator_user_id"], **({"vertical_id": vertical_id} if vertical_id else {})}, {"_id": 0})
    if not coord:
        raise HTTPException(status_code=404, detail="This staff member is not an IAM coordinator. Assign them to the committee first.")

    key = {"coordinator_user_id": data["coordinator_user_id"], "round": rnd, "vertical_id": vertical_id}
    doc = {
        **key,
        "coordinator_name": coord.get("name"),
        "coordinator_home_department": coord.get("department"),
        "department": data["department"],
        "start_date": data["start_date"],
        "end_date": data["end_date"],
        "assigned_by": current_user.get("name") or current_user.get("email"),
        "updated_at": _now_iso(),
    }
    existing = await db.iam_assignments.find_one(key, {"_id": 0, "id": 1})
    if existing:
        await db.iam_assignments.update_one({"id": existing["id"]}, {"$set": doc})
        doc["id"] = existing["id"]
    else:
        doc["id"] = str(uuid.uuid4())
        await db.iam_assignments.insert_one({**doc})
    doc.pop("_id", None)
    return doc


@router.delete("/iam/assignments/{assignment_id}")
async def delete_assignment(
    assignment_id: str,
    current_user: dict = Depends(check_role(ADMIN_ROLES))
):
    res = await db.iam_assignments.delete_one({"id": assignment_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return {"message": "Assignment removed"}


# ==================== REVIEWS ====================

async def _can_review(current_user, department, rnd=None):
    """Returns (allowed: bool, error_message: str|None)."""
    coord = await _get_coordinator(current_user["id"], current_user.get("vertical_id"))
    if not coord:
        return False, "Only the department coordinator or Institute Academic Coordinator can review"
    if coord["type"] == "institute":
        return True, None
    if rnd:
        assignment = await db.iam_assignments.find_one(
            {"coordinator_user_id": current_user["id"], "round": rnd,
             **({"vertical_id": current_user["vertical_id"]} if current_user.get("vertical_id") else {})},
            {"_id": 0}
        )
        if assignment:
            if assignment["department"] != department:
                return False, f"For this round you are assigned to monitor {assignment['department']}"
            today = _today_ist()
            if today < assignment["start_date"] or today > assignment["end_date"]:
                return False, f"Monitoring window for this round is {assignment['start_date']} to {assignment['end_date']}"
            return True, None
    if coord.get("department") == department:
        return True, None
    return False, "You are not the coordinator assigned to this department"


@router.post("/iam/reviews")
async def save_review(
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Create or update a review (upsert by staff+subject+round). Coordinators only."""
    required = ["staff_id", "subject_id", "department", "round"]
    for f in required:
        if not data.get(f):
            raise HTTPException(status_code=400, detail=f"{f} is required")
    department = data["department"]
    rnd = int(data["round"])
    if rnd not in [1, 2, 3]:
        raise HTTPException(status_code=400, detail="round must be 1, 2 or 3")
    allowed, err = await _can_review(current_user, department, rnd)
    if not allowed:
        raise HTTPException(status_code=403, detail=err)

    items = data.get("items") or []
    for it in items:
        if it.get("status") and it["status"] not in VALID_STATUSES:
            raise HTTPException(status_code=400, detail=f"Invalid status: {it['status']}")

    staff = await db.users.find_one({"id": data["staff_id"]}, {"_id": 0, "name": 1})
    subject = await db.subjects.find_one({"id": data["subject_id"]}, {"_id": 0, "name": 1, "code": 1, "year": 1})

    total = len(items)
    completed = len([i for i in items if i.get("status") == "completed"])
    completion_pct = round(completed / total * 100, 1) if total > 0 else 0

    vertical_id = current_user.get("vertical_id")
    key = {
        "staff_id": data["staff_id"],
        "subject_id": data["subject_id"],
        "round": rnd,
        "vertical_id": vertical_id,
        "academic_year": _academic_year(),
    }
    submit = bool(data.get("submit"))
    doc = {
        **key,
        "department": department,
        "staff_name": staff["name"] if staff else "Unknown",
        "subject_name": subject["name"] if subject else "Unknown",
        "subject_code": subject.get("code") if subject else None,
        "subject_year": subject.get("year") if subject else None,
        "items": items,
        "overall_remark": data.get("overall_remark") or "",
        "completion_pct": completion_pct,
        "completed_count": completed,
        "not_completed_count": len([i for i in items if i.get("status") == "not_completed"]),
        "pending_count": len([i for i in items if i.get("status") == "pending"]),
        "total_items": total,
        "status": "submitted" if submit else "draft",
        "reviewed_by": current_user["id"],
        "reviewed_by_name": current_user.get("name") or current_user.get("email"),
        "updated_at": _now_iso(),
    }
    if submit:
        doc["submitted_at"] = _now_iso()

    existing = await db.iam_reviews.find_one(key, {"_id": 0, "id": 1})
    if existing:
        await db.iam_reviews.update_one({"id": existing["id"]}, {"$set": doc})
        rid = existing["id"]
    else:
        doc["id"] = str(uuid.uuid4())
        doc["created_at"] = _now_iso()
        await db.iam_reviews.insert_one({**doc})
        rid = doc["id"]

    return {"message": "Report submitted" if submit else "Draft saved", "id": rid, "completion_pct": completion_pct}


@router.get("/iam/reviews")
async def list_reviews(
    department: Optional[str] = None,
    round: Optional[int] = None,
    staff_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Hierarchy-scoped review reports."""
    role = current_user["role"]
    vertical_id = current_user.get("vertical_id")
    coord = await _get_coordinator(current_user["id"], vertical_id)

    q = {}
    if vertical_id:
        q["vertical_id"] = vertical_id

    if role in ADMIN_ROLES or (coord and coord["type"] == "institute"):
        pass  # full access within vertical
    elif coord and coord["type"] == "department":
        q["department"] = coord["department"]
    elif role == UserRole.HOD:
        q["department"] = current_user.get("department")
    elif role == UserRole.LECTURER:
        q["staff_id"] = current_user["id"]
        q["status"] = "submitted"
    else:
        raise HTTPException(status_code=403, detail="Not authorized")

    if department and "department" not in q:
        q["department"] = department
    if round:
        q["round"] = round
    if staff_id and "staff_id" not in q:
        q["staff_id"] = staff_id

    reviews = await db.iam_reviews.find(q, {"_id": 0}).to_list(2000)
    reviews.sort(key=lambda r: (r.get("department") or "", r.get("staff_name") or "", r.get("round") or 0))
    return reviews


@router.get("/iam/reviews/{review_id}")
async def get_review(review_id: str, current_user: dict = Depends(get_current_user)):
    review = await db.iam_reviews.find_one({"id": review_id}, {"_id": 0})
    if not review:
        raise HTTPException(status_code=404, detail="Report not found")

    role = current_user["role"]
    coord = await _get_coordinator(current_user["id"], current_user.get("vertical_id"))
    allowed = (
        role in ADMIN_ROLES
        or (coord and (coord["type"] == "institute" or coord.get("department") == review.get("department")))
        or (role == UserRole.HOD and current_user.get("department") == review.get("department"))
        or (role == UserRole.LECTURER and current_user["id"] == review.get("staff_id") and review.get("status") == "submitted")
    )
    if not allowed:
        raise HTTPException(status_code=403, detail="Not authorized to view this report")
    return review
