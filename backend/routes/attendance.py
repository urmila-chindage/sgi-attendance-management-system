from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
from datetime import datetime, timezone, timedelta
import uuid

from database import db
from auth import get_current_user, check_role
from helpers import _roll_sort_key, _batch_matches, get_lecture_timing
from models.schemas import UserRole, UserResponse, AttendanceBulkCreate, AttendanceResponse

router = APIRouter()

# ==================== ATTENDANCE MANAGEMENT ====================

@router.get("/attendance/students")
async def get_students_for_attendance(
    branch: str,
    year: int,
    division: str,
    subject_id: str,
    batch: Optional[str] = None,
    date: Optional[str] = None,
    slot_number: Optional[int] = None,
    current_user: dict = Depends(check_role([UserRole.LECTURER, UserRole.HOD, UserRole.SUPER_ADMIN]))
):
    """Get students for attendance marking. For practical subjects, filter by batch.
    If date+slot_number given, prefills each student's existing status (for edit mode)."""
    # Get subject to check if it's practical
    subject = await db.subjects.find_one({"id": subject_id}, {"_id": 0})
    is_practical = subject and subject.get("subject_type") == "practical"
    
    query = {
        "role": UserRole.STUDENT,
        "department": branch,
        "year": year,
        "division": division
    }
    
    students = await db.users.find(
        query,
        {"_id": 0, "password": 0}
    ).to_list(300)
    students.sort(key=_roll_sort_key)
    
    # For practical subjects, filter by batch (tolerant matching: A == a == B1 == BA == Batch 1)
    batch_warning = None
    if is_practical and batch:
        matched = [s for s in students if _batch_matches(s.get("batch"), batch)]
        if matched:
            students = matched
        else:
            batch_warning = f"No students assigned to batch {batch} in this class — showing ALL students. Assign batches via Manage Students → Manage Batches."
    
    # Prefill existing attendance statuses for edit mode
    existing_map = {}
    already_marked = False
    if date and slot_number:
        existing_records = await db.attendance.find({
            "subject_id": subject_id,
            "date": date,
            "slot_number": slot_number
        }, {"_id": 0, "student_id": 1, "status": 1}).to_list(300)
        existing_map = {r["student_id"]: r["status"] for r in existing_records}
        already_marked = len(existing_map) > 0
    
    student_list = []
    for s in students:
        resp = UserResponse(**s).model_dump()
        resp["status"] = existing_map.get(s["id"])
        student_list.append(resp)
    
    return {
        "subject_type": subject.get("subject_type") if subject else "theory",
        "batch_filter": batch if is_practical else None,
        "batch_warning": batch_warning,
        "already_marked": already_marked,
        "students": student_list,
        "count": len(student_list)
    }


@router.post("/attendance/bulk")
async def mark_bulk_attendance(
    data: AttendanceBulkCreate,
    current_user: dict = Depends(check_role([UserRole.LECTURER, UserRole.HOD, UserRole.SUPER_ADMIN]))
):
    # Get subject to check if it's practical
    subject = await db.subjects.find_one({"id": data.subject_id}, {"_id": 0})
    is_practical = subject and subject.get("subject_type") == "practical"
    
    # Determine which slots to mark attendance for — practicals ALWAYS cover the full 2-hour block
    if is_practical:
        if data.merged_slots:
            slots_to_mark = data.merged_slots
        else:
            block_start = data.slot_number if data.slot_number % 2 == 1 else data.slot_number - 1
            slots_to_mark = [block_start, block_start + 1]
    else:
        slots_to_mark = [data.slot_number]
    
    # Past-date edit protection: lecturers need HOD approval to EDIT already-marked past attendance
    ist_today = (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d")
    if current_user["role"] == UserRole.LECTURER and data.date < ist_today:
        exists = await db.attendance.find_one({
            "subject_id": data.subject_id,
            "date": data.date,
            "slot_number": {"$in": slots_to_mark}
        }, {"_id": 1})
        if exists:
            approval = await db.attendance_edit_requests.find_one({
                "requester_id": current_user["id"],
                "subject_id": data.subject_id,
                "date": data.date,
                "slot_number": data.slot_number,
                "status": "approved",
                "used": False
            }, {"_id": 0})
            if not approval:
                raise HTTPException(
                    status_code=403,
                    detail="EDIT_APPROVAL_REQUIRED: Editing past attendance requires HOD approval. Submit an edit request."
                )
            await db.attendance_edit_requests.update_one(
                {"id": approval["id"]},
                {"$set": {"used": True, "used_at": datetime.now(timezone.utc).isoformat()}}
            )
    
    # Build query for students
    student_query = {
        "role": UserRole.STUDENT,
        "department": data.branch,
        "year": data.year,
        "division": data.division
    }
    
    students = await db.users.find(student_query, {"_id": 0}).to_list(300)
    
    # For practical subjects, filter by batch (tolerant matching); keep all if nothing matches
    if is_practical and data.batch:
        matched = [s for s in students if _batch_matches(s.get("batch"), data.batch)]
        if matched:
            students = matched
    
    student_map = {s["id"]: s for s in students}
    
    for slot_num in slots_to_mark:
        for att in data.attendance:
            student_id = att["student_id"]
            status = att["status"]
            
            # Check if attendance already exists for this slot
            existing = await db.attendance.find_one({
                "student_id": student_id,
                "subject_id": data.subject_id,
                "date": data.date,
                "slot_number": slot_num
            }, {"_id": 0})
            
            if existing:
                await db.attendance.update_one(
                    {"id": existing["id"]},
                    {"$set": {"status": status, "marked_at": datetime.now(timezone.utc).isoformat()}}
                )
            else:
                att_id = str(uuid.uuid4())
                att_doc = {
                    "id": att_id,
                    "student_id": student_id,
                    "student_name": student_map.get(student_id, {}).get("name", "Unknown"),
                    "roll_number": student_map.get(student_id, {}).get("roll_number"),
                    "batch": (data.batch if is_practical and data.batch else student_map.get(student_id, {}).get("batch")),
                    "subject_id": data.subject_id,
                    "subject_type": subject.get("subject_type") if subject else "theory",
                    "date": data.date,
                    "slot_number": slot_num,
                    "status": status,
                    "marked_by": current_user["id"],
                    "marked_at": datetime.now(timezone.utc).isoformat()
                }
                await db.attendance.insert_one(att_doc)
    
    return {
        "message": f"Attendance marked successfully for {len(slots_to_mark)} slot(s)",
        "batch": data.batch if is_practical else None,
        "slots_marked": slots_to_mark
    }

# ==================== ATTENDANCE EDIT REQUESTS ====================

@router.get("/attendance/my-register")
async def get_my_attendance_register(
    days: int = 30,
    current_user: dict = Depends(check_role([UserRole.LECTURER, UserRole.HOD]))
):
    """Day-wise register of attendance the staff member has filled (theory & practical)."""
    ist_now = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
    since = (ist_now - timedelta(days=days)).strftime("%Y-%m-%d")

    recs = await db.attendance.find(
        {"marked_by": current_user["id"], "date": {"$gte": since}},
        {"_id": 0, "student_id": 1, "subject_id": 1, "date": 1, "slot_number": 1, "status": 1, "batch": 1, "marked_at": 1}
    ).to_list(50000)

    subject_ids = list({r["subject_id"] for r in recs if r.get("subject_id")})
    subjects = await db.subjects.find({"id": {"$in": subject_ids}}, {"_id": 0, "id": 1, "name": 1, "subject_type": 1, "branch": 1, "year": 1}).to_list(200)
    sub_map = {s["id"]: s for s in subjects}

    student_ids = list({r["student_id"] for r in recs if r.get("student_id")})
    stu_docs = await db.users.find({"id": {"$in": student_ids}}, {"_id": 0, "id": 1, "division": 1}).to_list(2000)
    div_map = {s["id"]: s.get("division") for s in stu_docs}

    # Group per (date, subject, batch, slot)
    groups = {}
    for r in recs:
        key = (r["date"], r.get("subject_id"), r.get("batch") or "", r.get("slot_number"))
        g = groups.setdefault(key, {"present": 0, "total": 0, "division": None, "marked_at": None})
        g["total"] += 1
        if r.get("status") == "present":
            g["present"] += 1
        if not g["division"]:
            g["division"] = div_map.get(r.get("student_id"))
        if r.get("marked_at") and (not g["marked_at"] or r["marked_at"] > g["marked_at"]):
            g["marked_at"] = r["marked_at"]

    # Merge practical consecutive slot pairs (same date+subject+batch)
    entries = {}
    for (date, sub_id, batch, slot), g in sorted(groups.items(), key=lambda x: (x[0][0], x[0][3] or 0)):
        sub = sub_map.get(sub_id, {})
        is_practical = sub.get("subject_type") == "practical"
        merged = False
        if is_practical:
            for ekey, e in entries.items():
                if ekey[0] == date and ekey[1] == sub_id and ekey[2] == batch and slot is not None and e["slots"] and slot == e["slots"][-1] + 1:
                    e["slots"].append(slot)
                    merged = True
                    break
        if not merged:
            entries[(date, sub_id, batch, slot)] = {
                "date": date,
                "subject_id": sub_id,
                "subject_name": sub.get("name", "Unknown"),
                "subject_type": sub.get("subject_type", "theory"),
                "branch": sub.get("branch"),
                "year": sub.get("year"),
                "division": g["division"],
                "batch": batch or None,
                "slots": [slot] if slot is not None else [],
                "present": g["present"],
                "total": g["total"],
                "marked_at": g["marked_at"],
            }

    day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    days_map = {}
    for e in entries.values():
        start, _ = get_lecture_timing(e["slots"][0]) if e["slots"] else ("", "")
        _, end = get_lecture_timing(e["slots"][-1]) if e["slots"] else ("", "")
        e["time"] = f"{start} - {end}" if start else ""
        days_map.setdefault(e["date"], []).append(e)

    result = []
    for date in sorted(days_map.keys(), reverse=True):
        try:
            dn = day_names[datetime.strptime(date, "%Y-%m-%d").weekday()]
        except ValueError:
            dn = ""
        result.append({
            "date": date,
            "day_name": dn,
            "entries": sorted(days_map[date], key=lambda x: x["slots"][0] if x["slots"] else 0),
        })
    return {"days": result, "today": ist_now.strftime("%Y-%m-%d")}


@router.post("/attendance/edit-requests")
async def create_edit_request(
    data: dict,
    current_user: dict = Depends(check_role([UserRole.LECTURER, UserRole.HOD]))
):
    """Lecturer requests HOD approval to edit past attendance"""
    required = ["subject_id", "date", "slot_number", "branch", "year", "division"]
    for f in required:
        if data.get(f) is None:
            raise HTTPException(status_code=400, detail=f"{f} is required")
    
    existing = await db.attendance_edit_requests.find_one({
        "requester_id": current_user["id"],
        "subject_id": data["subject_id"],
        "date": data["date"],
        "slot_number": data["slot_number"],
        "status": "pending"
    }, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="An edit request for this slot is already pending HOD approval")
    
    subject = await db.subjects.find_one({"id": data["subject_id"]}, {"_id": 0, "name": 1})
    req_id = str(uuid.uuid4())
    doc = {
        "id": req_id,
        "requester_id": current_user["id"],
        "requester_name": current_user.get("name"),
        "subject_id": data["subject_id"],
        "subject_name": subject["name"] if subject else "Unknown",
        "date": data["date"],
        "slot_number": int(data["slot_number"]),
        "branch": data["branch"],
        "year": int(data["year"]),
        "division": data["division"],
        "batch": data.get("batch"),
        "reason": data.get("reason", ""),
        "status": "pending",
        "used": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.attendance_edit_requests.insert_one(doc)
    
    # Notify HODs of the department
    hods = await db.users.find({"role": UserRole.HOD, "department": data["branch"]}, {"_id": 0, "id": 1}).to_list(10)
    for hod in hods:
        await db.notifications.insert_one({
            "id": str(uuid.uuid4()),
            "user_id": hod["id"],
            "type": "attendance_edit_request",
            "title": "Attendance Edit Request",
            "message": f"{current_user.get('name')} requests to edit attendance for {doc['subject_name']} on {data['date']} Slot {data['slot_number']} ({data['branch']} Y{data['year']} {data['division']}). Reason: {doc['reason']}",
            "reference_id": req_id,
            "read": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        })
    
    return {"message": "Edit request sent to HOD for approval", "id": req_id}


@router.get("/attendance/edit-requests")
async def get_edit_requests(
    status: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.LECTURER, UserRole.HOD]))
):
    """Lecturers see their own requests; HODs see their department's requests"""
    if current_user["role"] == UserRole.HOD:
        query = {"branch": current_user.get("department")}
    else:
        query = {"requester_id": current_user["id"]}
    if status:
        query["status"] = status
    requests = await db.attendance_edit_requests.find(query, {"_id": 0}).sort("created_at", -1).to_list(100)
    return requests


@router.post("/attendance/edit-requests/{request_id}/decision")
async def decide_edit_request(
    request_id: str,
    data: dict,
    current_user: dict = Depends(check_role([UserRole.HOD]))
):
    """HOD approves or rejects an attendance edit request"""
    req = await db.attendance_edit_requests.find_one({"id": request_id}, {"_id": 0})
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    if req.get("branch") != current_user.get("department"):
        raise HTTPException(status_code=403, detail="You can only decide requests for your department")
    if req["status"] != "pending":
        raise HTTPException(status_code=400, detail="Request already decided")
    
    approve = bool(data.get("approve"))
    new_status = "approved" if approve else "rejected"
    await db.attendance_edit_requests.update_one(
        {"id": request_id},
        {"$set": {"status": new_status, "decided_by": current_user["id"], "decided_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    await db.notifications.insert_one({
        "id": str(uuid.uuid4()),
        "user_id": req["requester_id"],
        "type": "attendance_edit_decision",
        "title": f"Attendance Edit {'Approved' if approve else 'Rejected'}",
        "message": f"Your request to edit attendance for {req['subject_name']} on {req['date']} Slot {req['slot_number']} was {new_status} by HOD." + (" You can now edit it (valid for one edit)." if approve else ""),
        "reference_id": request_id,
        "read": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    
    return {"message": f"Request {new_status}"}


@router.get("/attendance", response_model=List[AttendanceResponse])
async def get_attendance(
    student_id: Optional[str] = None,
    subject_id: Optional[str] = None,
    date: Optional[str] = None,
    branch: Optional[str] = None,
    year: Optional[int] = None,
    division: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    query = {}
    
    if student_id:
        query["student_id"] = student_id
    if subject_id:
        query["subject_id"] = subject_id
    if date:
        query["date"] = date
    
    # Filter by date range
    if from_date and to_date:
        query["date"] = {"$gte": from_date, "$lte": to_date}
    elif from_date:
        query["date"] = {"$gte": from_date}
    elif to_date:
        query["date"] = {"$lte": to_date}
    
    # Role-based filtering
    if current_user["role"] == UserRole.STUDENT:
        query["student_id"] = current_user["id"]
    elif current_user["role"] == UserRole.PARENT:
        if current_user.get("ward_id"):
            query["student_id"] = current_user["ward_id"]
        else:
            return []
    elif current_user["role"] == UserRole.HOD:
        # Get students from their department
        students = await db.users.find({
            "role": UserRole.STUDENT,
            "department": current_user["department"]
        }, {"_id": 0, "id": 1}).to_list(1000)
        student_ids = [s["id"] for s in students]
        if student_ids:
            query["student_id"] = {"$in": student_ids}
    
    attendance = await db.attendance.find(query, {"_id": 0}).to_list(1000)
    
    # Enrich with subject names
    result = []
    for att in attendance:
        subject = await db.subjects.find_one({"id": att["subject_id"]}, {"_id": 0})
        result.append(AttendanceResponse(
            id=att["id"],
            student_id=att["student_id"],
            student_name=att.get("student_name", "Unknown"),
            subject_id=att["subject_id"],
            subject_name=subject["name"] if subject else "Unknown",
            date=att["date"],
            slot_number=att["slot_number"],
            status=att["status"],
            marked_by=att["marked_by"],
            marked_at=att["marked_at"]
        ))
    
    return result
