from fastapi import APIRouter, HTTPException, Depends
from typing import Optional, List
from datetime import datetime, timezone
import uuid
import io

from database import db
from auth import get_current_user, check_role
from models.schemas import UserRole

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
except ImportError:
    pass

router = APIRouter()


# ==================== FEEDBACK CONFIG (Super Admin) ====================

@router.get("/feedback/config")
async def get_feedback_config(current_user: dict = Depends(get_current_user)):
    """Get feedback configuration (questions, settings, active status)"""
    config = await db.feedback_config.find_one({"type": "global"}, {"_id": 0})
    if not config:
        # Create default config
        default_questions = [
            {"id": 1, "text": "Clarity in explaining concepts and topics"},
            {"id": 2, "text": "Preparedness and organization of lectures"},
            {"id": 3, "text": "Use of teaching aids and modern tools"},
            {"id": 4, "text": "Encourages student participation and interaction"},
            {"id": 5, "text": "Availability for doubt resolution outside class"},
            {"id": 6, "text": "Punctuality and regularity of the teacher"},
            {"id": 7, "text": "Coverage of syllabus as per the plan"},
            {"id": 8, "text": "Relevance of examples and real-world applications"},
            {"id": 9, "text": "Fairness in evaluation and assessment"},
            {"id": 10, "text": "Overall effectiveness of teaching-learning process"},
        ]
        config = {
            "type": "global",
            "questions": default_questions,
            "questions_locked": False,
            "feedback_active": False,
            "feedback_term": "",
            "min_attendance_pct": 75,
            "started_at": None,
            "stopped_at": None,
        }
        await db.feedback_config.insert_one(config)
        config.pop("_id", None)
    return config


@router.put("/feedback/config/questions")
async def update_feedback_questions(
    data: dict,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Add/Update/Delete feedback questions (only when not locked)"""
    config = await db.feedback_config.find_one({"type": "global"}, {"_id": 0})
    if config and config.get("questions_locked"):
        raise HTTPException(status_code=400, detail="Questions are locked. Unlock to edit.")
    
    questions = data.get("questions", [])
    if not questions:
        raise HTTPException(status_code=400, detail="At least one question is required")
    
    # Ensure each question has an id
    for i, q in enumerate(questions):
        if "id" not in q:
            q["id"] = i + 1
    
    await db.feedback_config.update_one(
        {"type": "global"},
        {"$set": {"questions": questions}},
        upsert=True
    )
    return {"message": f"Updated {len(questions)} questions"}


@router.post("/feedback/config/lock")
async def lock_questions(
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Lock questions before starting feedback"""
    await db.feedback_config.update_one(
        {"type": "global"},
        {"$set": {"questions_locked": True}},
        upsert=True
    )
    return {"message": "Questions locked. You can now start feedback."}


@router.post("/feedback/config/unlock")
async def unlock_questions(
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Unlock questions (only if feedback not active)"""
    config = await db.feedback_config.find_one({"type": "global"}, {"_id": 0})
    if config and config.get("feedback_active"):
        raise HTTPException(status_code=400, detail="Stop feedback first before unlocking questions.")
    await db.feedback_config.update_one(
        {"type": "global"},
        {"$set": {"questions_locked": False}},
        upsert=True
    )
    return {"message": "Questions unlocked for editing."}


@router.post("/feedback/config/start")
async def start_feedback(
    data: dict,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Start feedback collection"""
    config = await db.feedback_config.find_one({"type": "global"}, {"_id": 0})
    if not config or not config.get("questions_locked"):
        raise HTTPException(status_code=400, detail="Lock questions first before starting feedback.")
    
    term = data.get("feedback_term", "")
    min_att = data.get("min_attendance_pct", 75)
    
    await db.feedback_config.update_one(
        {"type": "global"},
        {"$set": {
            "feedback_active": True,
            "feedback_term": term,
            "min_attendance_pct": int(min_att),
            "started_at": datetime.now(timezone.utc).isoformat(),
            "stopped_at": None,
        }},
        upsert=True
    )
    return {"message": "Feedback started! Students can now submit feedback."}


@router.post("/feedback/config/stop")
async def stop_feedback(
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Stop feedback collection"""
    await db.feedback_config.update_one(
        {"type": "global"},
        {"$set": {
            "feedback_active": False,
            "stopped_at": datetime.now(timezone.utc).isoformat(),
        }}
    )
    return {"message": "Feedback stopped."}


@router.post("/feedback/config/release")
async def release_feedback(
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Release feedback results to HODs and Lecturers"""
    config = await db.feedback_config.find_one({"type": "global"}, {"_id": 0})
    if config and config.get("feedback_active"):
        raise HTTPException(status_code=400, detail="Stop feedback collection first before releasing results.")
    await db.feedback_config.update_one(
        {"type": "global"},
        {"$set": {"released_to_staff": True, "released_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True
    )
    return {"message": "Feedback results released to HODs and Lecturers."}


@router.post("/feedback/config/unrelease")
async def unrelease_feedback(
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Revoke feedback release (hide from HODs/Lecturers)"""
    await db.feedback_config.update_one(
        {"type": "global"},
        {"$set": {"released_to_staff": False}},
        upsert=True
    )
    return {"message": "Feedback results hidden from HODs and Lecturers."}


@router.put("/feedback/config/attendance-criteria")
async def update_attendance_criteria(
    data: dict,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Set minimum attendance % required to fill feedback"""
    pct = int(data.get("min_attendance_pct", 75))
    await db.feedback_config.update_one(
        {"type": "global"},
        {"$set": {"min_attendance_pct": pct}},
        upsert=True
    )
    return {"message": f"Attendance criteria set to {pct}%"}


@router.delete("/feedback/clear-all")
async def clear_all_feedback(
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Delete all feedback data (ratings, comments, responses) - keeps config"""
    del_ratings = await db.feedback_ratings.delete_many({})
    del_comments = await db.feedback_comments.delete_many({})
    del_responses = await db.feedback_responses.delete_many({})
    
    # Reset release status
    await db.feedback_config.update_one(
        {"type": "global"},
        {"$set": {"released_to_staff": False, "released_at": None}}
    )
    
    return {
        "message": "All feedback data cleared successfully",
        "deleted": {
            "ratings": del_ratings.deleted_count,
            "comments": del_comments.deleted_count,
            "responses": del_responses.deleted_count,
        }
    }




# ==================== STUDENT FEEDBACK SUBMISSION ====================

@router.get("/feedback/student-subjects")
async def get_student_feedback_subjects(current_user: dict = Depends(check_role([UserRole.STUDENT]))):
    """Get subjects and lecturers for which student needs to give feedback (from locked timetable)"""
    config = await db.feedback_config.find_one({"type": "global"}, {"_id": 0})
    if not config or not config.get("feedback_active"):
        raise HTTPException(status_code=403, detail="Feedback is not currently active")
    
    student = current_user
    branch = student.get("department")
    year = student.get("year")
    division = student.get("division")
    batch = student.get("batch")
    
    # Get student's attendance %
    total_att = await db.attendance.count_documents({"student_id": student["id"]})
    present_att = await db.attendance.count_documents({"student_id": student["id"], "status": "present"})
    att_pct = round((present_att / total_att * 100)) if total_att > 0 else 0
    
    min_att = config.get("min_attendance_pct", 75)
    if att_pct < min_att:
        raise HTTPException(
            status_code=403,
            detail=f"Your attendance is {att_pct}% which is below the required {min_att}%. You are not eligible to fill feedback."
        )
    
    # Check if the timetable is locked for this student's class
    lock_doc = await db.timetable_locks.find_one({
        "branch": branch,
        "year": year,
        "division": division
    }, {"_id": 0})
    
    if not lock_doc or not lock_doc.get("is_locked"):
        raise HTTPException(status_code=403, detail="Timetable is not locked yet for your class. Feedback cannot be collected.")
    
    # Get timetable slots for this student (lock status is in timetable_locks, not in timetable slots)
    timetable_query = {
        "branch": branch,
        "year": year,
    }
    if division:
        timetable_query["division"] = division
    
    slots = await db.timetable.find(timetable_query, {"_id": 0}).to_list(500)
    
    # Filter for student's batch (practical) or all (theory)
    # Timetable slots store "batch" for practical subjects (None for theory)
    relevant_slots = []
    for slot in slots:
        if slot.get("batch"):  # practical slot (has batch assigned)
            if batch and slot.get("batch") == batch:
                relevant_slots.append(slot)
        else:  # theory slot (no batch)
            relevant_slots.append(slot)
    
    # Unique subject+lecturer combinations
    seen = set()
    subjects_lecturers = []
    for slot in relevant_slots:
        key = f"{slot['subject_id']}_{slot['lecturer_id']}"
        if key not in seen:
            seen.add(key)
            subject = await db.subjects.find_one({"id": slot["subject_id"]}, {"_id": 0})
            lecturer = await db.users.find_one({"id": slot["lecturer_id"]}, {"_id": 0})
            subjects_lecturers.append({
                "subject_id": slot["subject_id"],
                "subject_name": subject["name"] if subject else slot.get("subject_name", "Unknown"),
                "subject_type": subject.get("subject_type", "theory") if subject else ("practical" if slot.get("batch") else "theory"),
                "lecturer_id": slot["lecturer_id"],
                "lecturer_name": lecturer["name"] if lecturer else slot.get("lecturer_name", "Unknown"),
            })
    
    # Check which ones student already gave feedback for
    existing = await db.feedback_responses.find(
        {"student_id": student["id"]}, {"_id": 0, "subject_id": 1, "lecturer_id": 1}
    ).to_list(100)
    existing_keys = {f"{e['subject_id']}_{e['lecturer_id']}" for e in existing}
    
    for sl in subjects_lecturers:
        sl["feedback_submitted"] = f"{sl['subject_id']}_{sl['lecturer_id']}" in existing_keys
    
    return {
        "subjects": subjects_lecturers,
        "attendance_pct": att_pct,
        "questions": config.get("questions", []),
        "feedback_term": config.get("feedback_term", ""),
    }


@router.post("/feedback/submit")
async def submit_feedback(
    data: dict,
    current_user: dict = Depends(check_role([UserRole.STUDENT]))
):
    """Submit anonymous feedback for a subject/lecturer"""
    subject_id = data.get("subject_id")
    lecturer_id = data.get("lecturer_id")
    ratings = data.get("ratings", {})  # {question_id: rating (1-10)}
    comment = data.get("comment", "").strip()
    
    if not subject_id or not lecturer_id:
        raise HTTPException(status_code=400, detail="Subject and lecturer are required")
    
    config = await db.feedback_config.find_one({"type": "global"}, {"_id": 0})
    if not config or not config.get("feedback_active"):
        raise HTTPException(status_code=403, detail="Feedback is not currently active")
    
    # Check if already submitted
    existing = await db.feedback_responses.find_one({
        "student_id": current_user["id"],
        "subject_id": subject_id,
        "lecturer_id": lecturer_id,
    }, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Feedback already submitted for this subject. Cannot edit.")
    
    # Validate ratings
    questions = config.get("questions", [])
    for q in questions:
        qid = str(q["id"])
        if qid not in ratings:
            raise HTTPException(status_code=400, detail=f"Rating required for question {q['id']}")
        r = int(ratings[qid])
        if r < 1 or r > 10:
            raise HTTPException(status_code=400, detail=f"Rating must be between 1 and 10")
    
    # Store feedback ANONYMOUSLY - no student identifier in the ratings record
    feedback_id = str(uuid.uuid4())
    
    # Anonymous rating record (used for reports)
    await db.feedback_ratings.insert_one({
        "id": feedback_id,
        "subject_id": subject_id,
        "lecturer_id": lecturer_id,
        "ratings": {str(k): int(v) for k, v in ratings.items()},
        "branch": current_user.get("department"),
        "year": current_user.get("year"),
        "division": current_user.get("division"),
        "feedback_term": config.get("feedback_term", ""),
        "submitted_at": datetime.now(timezone.utc).isoformat(),
    })
    
    # Anonymous comment (only if provided)
    if comment:
        await db.feedback_comments.insert_one({
            "id": str(uuid.uuid4()),
            "feedback_id": feedback_id,
            "subject_id": subject_id,
            "lecturer_id": lecturer_id,
            "comment": comment,
            "branch": current_user.get("department"),
            "year": current_user.get("year"),
            "division": current_user.get("division"),
            "feedback_term": config.get("feedback_term", ""),
            "submitted_at": datetime.now(timezone.utc).isoformat(),
        })
    
    # Track that THIS student submitted (for preventing duplicates) - separate collection
    await db.feedback_responses.insert_one({
        "student_id": current_user["id"],
        "subject_id": subject_id,
        "lecturer_id": lecturer_id,
        "submitted_at": datetime.now(timezone.utc).isoformat(),
    })
    
    return {"message": "Feedback submitted anonymously. Thank you!"}


# ==================== LECTURER - VIEW FEEDBACK REPORT ====================

@router.get("/feedback/lecturer-report")
async def get_lecturer_feedback_report(
    current_user: dict = Depends(check_role([UserRole.LECTURER, UserRole.HOD]))
):
    """Get feedback report for lecturer's subjects (only after release)"""
    # Check if feedback is released
    config = await db.feedback_config.find_one({"type": "global"}, {"_id": 0})
    if not config or not config.get("released_to_staff"):
        return {
            "subjects": [],
            "questions": [],
            "lecturer_name": current_user.get("name", ""),
            "department": current_user.get("department", ""),
            "not_released": True,
        }
    
    lecturer_id = current_user["id"]
    
    # Get all anonymous ratings for this lecturer
    ratings = await db.feedback_ratings.find(
        {"lecturer_id": lecturer_id}, {"_id": 0}
    ).to_list(5000)
    
    if not ratings:
        return {
            "subjects": [],
            "questions": config.get("questions", []),
            "lecturer_name": current_user.get("name", ""),
            "department": current_user.get("department", ""),
        }
    
    questions = config.get("questions", [])
    
    # Group by subject
    subject_map = {}
    for r in ratings:
        sid = r["subject_id"]
        if sid not in subject_map:
            subject = await db.subjects.find_one({"id": sid}, {"_id": 0})
            subject_map[sid] = {
                "subject_id": sid,
                "subject_name": subject["name"] if subject else "Unknown",
                "subject_type": subject.get("subject_type", "theory") if subject else "theory",
                "total_responses": 0,
                "question_averages": {},
                "branch": r.get("branch", ""),
                "year": r.get("year"),
                "division": r.get("division", ""),
                "feedback_term": r.get("feedback_term", ""),
            }
        subject_map[sid]["total_responses"] += 1
        for qid, rating in r["ratings"].items():
            if qid not in subject_map[sid]["question_averages"]:
                subject_map[sid]["question_averages"][qid] = {"sum": 0, "count": 0}
            subject_map[sid]["question_averages"][qid]["sum"] += int(rating)
            subject_map[sid]["question_averages"][qid]["count"] += 1
    
    # Calculate averages
    results = []
    for sid, data in subject_map.items():
        q_avgs = {}
        overall_sum = 0
        overall_count = 0
        for qid, vals in data["question_averages"].items():
            avg = round(vals["sum"] / vals["count"], 2)
            q_avgs[qid] = avg
            overall_sum += avg
            overall_count += 1
        data["question_averages"] = q_avgs
        data["overall_average"] = round(overall_sum / overall_count, 2) if overall_count > 0 else 0
        results.append(data)
    
    return {
        "subjects": results,
        "questions": questions,
        "lecturer_name": current_user.get("name", ""),
        "department": current_user.get("department", ""),
    }


@router.get("/feedback/hod-department-report")
async def get_hod_department_report(
    current_user: dict = Depends(check_role([UserRole.HOD, UserRole.SUPER_ADMIN]))
):
    """Get feedback report for all lecturers in HOD's department (only after release)"""
    config = await db.feedback_config.find_one({"type": "global"}, {"_id": 0})
    if not config or not config.get("released_to_staff"):
        return {"lecturers": [], "questions": [], "not_released": True}
    
    department = current_user.get("department") if current_user["role"] == UserRole.HOD else None
    questions = config.get("questions", [])
    
    # Get ratings for the department
    rating_query = {}
    if department:
        rating_query["branch"] = department
    ratings = await db.feedback_ratings.find(rating_query, {"_id": 0}).to_list(50000)
    
    if not ratings:
        return {"lecturers": [], "questions": questions, "feedback_term": config.get("feedback_term", ""), "department": department}
    
    # Group by lecturer -> subject
    lecturer_map = {}
    for r in ratings:
        lid = r["lecturer_id"]
        sid = r["subject_id"]
        key = f"{lid}_{sid}"
        if key not in lecturer_map:
            lecturer = await db.users.find_one({"id": lid}, {"_id": 0})
            subject = await db.subjects.find_one({"id": sid}, {"_id": 0})
            lecturer_map[key] = {
                "lecturer_id": lid,
                "lecturer_name": lecturer["name"] if lecturer else "Unknown",
                "subject_id": sid,
                "subject_name": subject["name"] if subject else "Unknown",
                "subject_type": subject.get("subject_type", "theory") if subject else "theory",
                "branch": r.get("branch", ""),
                "year": r.get("year"),
                "division": r.get("division", ""),
                "total_responses": 0,
                "question_sums": {},
                "question_counts": {},
            }
        lecturer_map[key]["total_responses"] += 1
        for qid, rating in r["ratings"].items():
            lecturer_map[key]["question_sums"][qid] = lecturer_map[key]["question_sums"].get(qid, 0) + int(rating)
            lecturer_map[key]["question_counts"][qid] = lecturer_map[key]["question_counts"].get(qid, 0) + 1
    
    # Compute averages
    lecturers_list = []
    for key, data in lecturer_map.items():
        q_avgs = {}
        overall_sum = 0
        overall_count = 0
        for qid in data["question_sums"]:
            avg = round(data["question_sums"][qid] / data["question_counts"][qid], 2)
            q_avgs[qid] = avg
            overall_sum += avg
            overall_count += 1
        lecturers_list.append({
            "lecturer_id": data["lecturer_id"],
            "lecturer_name": data["lecturer_name"],
            "subject_id": data["subject_id"],
            "subject_name": data["subject_name"],
            "subject_type": data.get("subject_type", "theory"),
            "branch": data["branch"],
            "year": data["year"],
            "division": data["division"],
            "total_responses": data["total_responses"],
            "question_averages": q_avgs,
            "overall_average": round(overall_sum / overall_count, 2) if overall_count > 0 else 0,
        })
    
    lecturers_list.sort(key=lambda x: (x["lecturer_name"], x["subject_name"]))
    
    return {
        "lecturers": lecturers_list,
        "questions": questions,
        "feedback_term": config.get("feedback_term", ""),
        "department": department or "All",
    }


# ==================== SUPER ADMIN - COMMENTS & ANALYTICS ====================

@router.get("/feedback/comments")
async def get_feedback_comments(
    branch: Optional[str] = None,
    year: Optional[int] = None,
    division: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Get anonymous comments grouped class-wise - ONLY for super admin"""
    query = {}
    if branch:
        query["branch"] = branch
    if year:
        query["year"] = int(year)
    if division:
        query["division"] = division
    
    comments = await db.feedback_comments.find(query, {"_id": 0}).to_list(5000)
    
    # Group by class (branch + year + division)
    class_groups = {}
    for c in comments:
        subject = await db.subjects.find_one({"id": c["subject_id"]}, {"_id": 0})
        lecturer = await db.users.find_one({"id": c["lecturer_id"]}, {"_id": 0})
        c["subject_name"] = subject["name"] if subject else "Unknown"
        c["lecturer_name"] = lecturer["name"] if lecturer else "Unknown"
        
        class_key = f"{c.get('branch', 'Unknown')}_Y{c.get('year', '?')}_Div{c.get('division', '?')}"
        if class_key not in class_groups:
            class_groups[class_key] = {
                "class_name": f"{c.get('branch', 'Unknown')} Year {c.get('year', '?')} Div {c.get('division', '?')}",
                "branch": c.get("branch", ""),
                "year": c.get("year"),
                "division": c.get("division", ""),
                "comments": []
            }
        class_groups[class_key]["comments"].append(c)
    
    return {"class_groups": list(class_groups.values()), "total_comments": len(comments)}


@router.get("/feedback/principal-analytics")
async def get_principal_analytics(
    branch: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.PRINCIPAL]))
):
    """Cross-department feedback analytics for Principal/Super Admin dashboard"""
    query = {}
    if branch and branch != "all":
        query["branch"] = branch

    ratings = await db.feedback_ratings.find(query, {"_id": 0}).to_list(50000)
    config = await db.feedback_config.find_one({"type": "global"}, {"_id": 0})
    questions = config.get("questions", []) if config else []

    if not ratings:
        return {
            "departments": [], "lecturers": [], "questions": questions,
            "top_performers": [], "needs_improvement": [],
            "feedback_term": config.get("feedback_term", "") if config else "",
            "total_responses": 0,
        }

    # Cache lookups
    lecturer_cache = {}
    subject_cache = {}

    async def get_lecturer(lid):
        if lid not in lecturer_cache:
            lecturer_cache[lid] = await db.users.find_one({"id": lid}, {"_id": 0})
        return lecturer_cache[lid]

    async def get_subject(sid):
        if sid not in subject_cache:
            subject_cache[sid] = await db.subjects.find_one({"id": sid}, {"_id": 0})
        return subject_cache[sid]

    # Build lecturer-subject aggregation
    lect_subj_map = {}
    dept_map = {}

    for r in ratings:
        lid = r["lecturer_id"]
        sid = r["subject_id"]
        dept = r.get("branch", "Unknown")
        key = f"{lid}_{sid}"

        if key not in lect_subj_map:
            lecturer = await get_lecturer(lid)
            subject = await get_subject(sid)
            lect_subj_map[key] = {
                "lecturer_id": lid,
                "lecturer_name": lecturer["name"] if lecturer else "Unknown",
                "department": lecturer.get("department", dept) if lecturer else dept,
                "subject_id": sid,
                "subject_name": subject["name"] if subject else "Unknown",
                "total_responses": 0,
                "question_sums": {},
                "question_counts": {},
            }
        lect_subj_map[key]["total_responses"] += 1
        for qid, rating in r["ratings"].items():
            lect_subj_map[key]["question_sums"][qid] = lect_subj_map[key]["question_sums"].get(qid, 0) + int(rating)
            lect_subj_map[key]["question_counts"][qid] = lect_subj_map[key]["question_counts"].get(qid, 0) + 1

    # Compute averages and build department summaries
    lecturers_list = []
    lecturer_overall = {}  # lid -> list of averages (to compute overall per lecturer)

    for key, data in lect_subj_map.items():
        q_avgs = {}
        overall_sum = 0
        overall_count = 0
        for qid in data["question_sums"]:
            avg = round(data["question_sums"][qid] / data["question_counts"][qid], 2)
            q_avgs[qid] = avg
            overall_sum += avg
            overall_count += 1
        overall_avg = round(overall_sum / overall_count, 2) if overall_count > 0 else 0
        dept = data["department"]

        entry = {
            "lecturer_id": data["lecturer_id"],
            "lecturer_name": data["lecturer_name"],
            "department": dept,
            "subject_id": data["subject_id"],
            "subject_name": data["subject_name"],
            "total_responses": data["total_responses"],
            "question_averages": q_avgs,
            "overall_average": overall_avg,
        }
        lecturers_list.append(entry)

        # Department aggregation
        if dept not in dept_map:
            dept_map[dept] = {"sum": 0, "count": 0, "responses": 0, "lecturers": set()}
        dept_map[dept]["sum"] += overall_avg
        dept_map[dept]["count"] += 1
        dept_map[dept]["responses"] += data["total_responses"]
        dept_map[dept]["lecturers"].add(data["lecturer_id"])

        # Per-lecturer overall
        lid = data["lecturer_id"]
        if lid not in lecturer_overall:
            lecturer_overall[lid] = {"name": data["lecturer_name"], "dept": dept, "avgs": [], "responses": 0}
        lecturer_overall[lid]["avgs"].append(overall_avg)
        lecturer_overall[lid]["responses"] += data["total_responses"]

    # Department summaries
    departments = []
    for dept, d in dept_map.items():
        departments.append({
            "department": dept,
            "average_rating": round(d["sum"] / d["count"], 2) if d["count"] > 0 else 0,
            "total_responses": d["responses"],
            "lecturer_count": len(d["lecturers"]),
        })
    departments.sort(key=lambda x: x["average_rating"], reverse=True)

    # Top performers & needs improvement (by lecturer overall)
    lecturer_rankings = []
    for lid, lo in lecturer_overall.items():
        avg = round(sum(lo["avgs"]) / len(lo["avgs"]), 2)
        lecturer_rankings.append({
            "lecturer_id": lid,
            "lecturer_name": lo["name"],
            "department": lo["dept"],
            "overall_average": avg,
            "total_responses": lo["responses"],
        })
    lecturer_rankings.sort(key=lambda x: x["overall_average"], reverse=True)

    top_performers = lecturer_rankings[:5]
    needs_improvement = sorted(lecturer_rankings, key=lambda x: x["overall_average"])[:5] if len(lecturer_rankings) > 5 else []

    return {
        "departments": departments,
        "lecturers": lecturers_list,
        "questions": questions,
        "top_performers": top_performers,
        "needs_improvement": needs_improvement,
        "feedback_term": config.get("feedback_term", "") if config else "",
        "total_responses": len(ratings),
    }


@router.get("/feedback/analytics")
async def get_feedback_analytics(
    branch: Optional[str] = None,
    year: Optional[int] = None,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.PRINCIPAL, UserRole.HOD]))
):
    """Get feedback analytics - submission stats"""
    query = {}
    if branch:
        query["branch"] = branch
    if year:
        query["year"] = int(year)
    if current_user["role"] == UserRole.HOD:
        query["branch"] = current_user.get("department")
    
    ratings = await db.feedback_ratings.find(query, {"_id": 0}).to_list(10000)
    
    config = await db.feedback_config.find_one({"type": "global"}, {"_id": 0})
    questions = config.get("questions", []) if config else []
    
    # Group by lecturer
    lecturer_map = {}
    for r in ratings:
        lid = r["lecturer_id"]
        sid = r["subject_id"]
        key = f"{lid}_{sid}"
        if key not in lecturer_map:
            lecturer = await db.users.find_one({"id": lid}, {"_id": 0})
            subject = await db.subjects.find_one({"id": sid}, {"_id": 0})
            lecturer_map[key] = {
                "lecturer_id": lid,
                "lecturer_name": lecturer["name"] if lecturer else "Unknown",
                "subject_id": sid,
                "subject_name": subject["name"] if subject else "Unknown",
                "total_responses": 0,
                "question_averages": {},
            }
        lecturer_map[key]["total_responses"] += 1
        for qid, rating in r["ratings"].items():
            if qid not in lecturer_map[key]["question_averages"]:
                lecturer_map[key]["question_averages"][qid] = {"sum": 0, "count": 0}
            lecturer_map[key]["question_averages"][qid]["sum"] += int(rating)
            lecturer_map[key]["question_averages"][qid]["count"] += 1
    
    results = []
    for key, data in lecturer_map.items():
        q_avgs = {}
        overall_sum = 0
        overall_count = 0
        for qid, vals in data["question_averages"].items():
            avg = round(vals["sum"] / vals["count"], 2)
            q_avgs[qid] = avg
            overall_sum += avg
            overall_count += 1
        data["question_averages"] = q_avgs
        data["overall_average"] = round(overall_sum / overall_count, 2) if overall_count > 0 else 0
        results.append(data)
    
    return {"analytics": results, "questions": questions}
