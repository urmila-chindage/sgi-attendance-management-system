from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import StreamingResponse
from typing import Optional
from datetime import datetime, timezone, timedelta
import json
import csv
import io
import os
import re
import uuid

from database import db
from auth import get_current_user, check_role
from models.schemas import UserRole
from helpers import get_lecture_timing, _roll_sort_key

router = APIRouter()


# ==================== ALL-VERTICALS SUMMARY ====================

@router.get("/executive/all-verticals-summary")
async def get_all_verticals_summary(
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Get summary stats for all verticals"""
    verticals = await db.verticals.find({}, {"_id": 0}).to_list(50)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    summaries = []
    for v in verticals:
        vid = v["id"]
        students = await db.users.count_documents({"role": UserRole.STUDENT, "vertical_id": vid})
        lecturers = await db.users.count_documents({"role": {"$in": [UserRole.LECTURER, UserRole.HOD]}, "vertical_id": vid})
        departments = await db.departments.count_documents({"vertical_id": vid})
        classes = await db.classes.count_documents({"vertical_id": vid})

        student_ids = await db.users.distinct("id", {"role": UserRole.STUDENT, "vertical_id": vid})
        att_total = await db.attendance.count_documents({"student_id": {"$in": student_ids}, "date": today}) if student_ids else 0
        att_present = await db.attendance.count_documents({"student_id": {"$in": student_ids}, "date": today, "status": "present"}) if student_ids else 0
        att_pct = round(att_present / att_total * 100, 1) if att_total > 0 else 0

        summaries.append({
            "id": vid,
            "name": v["name"],
            "short_name": v.get("short_name", ""),
            "is_active": v.get("is_active", True),
            "students": students,
            "lecturers": lecturers,
            "departments": departments,
            "classes": classes,
            "today_attendance_pct": att_pct,
        })

    total_students = sum(s["students"] for s in summaries)
    total_lecturers = sum(s["lecturers"] for s in summaries)
    total_departments = sum(s["departments"] for s in summaries)

    return {
        "verticals": summaries,
        "grand_totals": {
            "students": total_students,
            "lecturers": total_lecturers,
            "departments": total_departments,
            "verticals": len(verticals),
        }
    }


# ==================== VERTICAL DETAIL STATS ====================

@router.get("/executive/vertical-stats/{vertical_id}")
async def get_vertical_stats(
    vertical_id: str,
    date: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Get comprehensive stats for a specific vertical"""
    vertical = await db.verticals.find_one({"id": vertical_id}, {"_id": 0})
    if not vertical:
        raise HTTPException(status_code=404, detail="Vertical not found")

    today = date or (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d")

    total_students = await db.users.count_documents({"role": UserRole.STUDENT, "vertical_id": vertical_id})
    total_lecturers = await db.users.count_documents({"role": {"$in": [UserRole.LECTURER, UserRole.HOD]}, "vertical_id": vertical_id})
    total_hods = await db.users.count_documents({"role": UserRole.HOD, "vertical_id": vertical_id})
    total_departments = await db.departments.count_documents({"vertical_id": vertical_id})
    total_subjects = await db.subjects.count_documents({"vertical_id": vertical_id})
    total_classes = await db.classes.count_documents({"vertical_id": vertical_id})
    total_infra = await db.infrastructure.count_documents({"vertical_id": vertical_id})

    # Student-based counts: a student is "present today" if present in at least one slot
    student_ids = await db.users.distinct("id", {"role": UserRole.STUDENT, "vertical_id": vertical_id})
    present_student_ids = await db.attendance.distinct("student_id", {"student_id": {"$in": student_ids}, "date": today, "status": "present"}) if student_ids else []
    today_total = len(student_ids)
    today_present = len(present_student_ids)
    today_pct = round(today_present / today_total * 100, 1) if today_total > 0 else 0

    # Department breakdown
    departments = await db.departments.find({"vertical_id": vertical_id}, {"_id": 0}).to_list(50)
    dept_stats = []
    for dept in departments:
        d_students = await db.users.count_documents({"role": UserRole.STUDENT, "vertical_id": vertical_id, "department": dept["name"]})
        d_lecturers = await db.users.count_documents({"role": {"$in": [UserRole.LECTURER, UserRole.HOD]}, "vertical_id": vertical_id, "department": dept["name"]})
        d_subjects = await db.subjects.count_documents({"vertical_id": vertical_id, "branch": dept["name"]})
        hod = await db.users.find_one({"role": UserRole.HOD, "vertical_id": vertical_id, "department": dept["name"]}, {"_id": 0, "password": 0})

        d_student_ids = await db.users.distinct("id", {"role": UserRole.STUDENT, "vertical_id": vertical_id, "department": dept["name"]})
        d_present_ids = await db.attendance.distinct("student_id", {"student_id": {"$in": d_student_ids}, "date": today, "status": "present"}) if d_student_ids else []
        d_total = len(d_student_ids)
        d_present = len(d_present_ids)
        d_att_pct = round(d_present / d_total * 100, 1) if d_total > 0 else 0

        dept_stats.append({
            "name": dept["name"],
            "students": d_students,
            "lecturers": d_lecturers,
            "subjects": d_subjects,
            "hod_name": hod["name"] if hod else "Not Assigned",
            "attendance_pct": d_att_pct,
            "present_today": d_present,
            "total_today": d_total,
        })

    # Year-wise student distribution
    year_dist = []
    for yr in [1, 2, 3, 4]:
        count = await db.users.count_documents({"role": UserRole.STUDENT, "vertical_id": vertical_id, "year": yr})
        if count > 0:
            year_dist.append({"year": yr, "count": count})

    syllabus_plans = await db.syllabus_plans.count_documents({"vertical_id": vertical_id, "status": "active"})
    feedback_config = await db.feedback_config.find_one({"type": "global"}, {"_id": 0})
    feedback_responses = await db.feedback_ratings.count_documents({})
    locks = await db.timetable_locks.find({}, {"_id": 0}).to_list(100)
    locked_classes = len([lk for lk in locks if lk.get("is_locked")])

    return {
        "vertical": vertical,
        "counts": {
            "students": total_students,
            "lecturers": total_lecturers,
            "hods": total_hods,
            "departments": total_departments,
            "subjects": total_subjects,
            "classes": total_classes,
            "infrastructure": total_infra,
            "syllabus_plans": syllabus_plans,
            "locked_timetables": locked_classes,
            "feedback_responses": feedback_responses,
        },
        "today_attendance": {
            "total": today_total,
            "present": today_present,
            "percentage": today_pct,
        },
        "departments": dept_stats,
        "year_distribution": year_dist,
        "feedback_active": feedback_config.get("feedback_active", False) if feedback_config else False,
    }


# ==================== STAFF TRACKING ====================

@router.get("/executive/staff-tracking/{vertical_id}")
async def get_staff_tracking(
    vertical_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Track staff login status and attendance filling for today"""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0).isoformat()

    # All staff for this vertical
    staff = await db.users.find(
        {"role": {"$in": [UserRole.LECTURER, UserRole.HOD]}, "vertical_id": vertical_id},
        {"_id": 0, "password": 0}
    ).to_list(500)

    # Get timetable slots for today's day of week
    today_dow = datetime.now(timezone.utc).weekday()  # 0=Mon, 5=Sat
    tt_slots = await db.timetable.find(
        {"vertical_id": vertical_id, "day_of_week": today_dow},
        {"_id": 0}
    ).to_list(500)

    # Build map: lecturer_id -> list of scheduled slots today
    scheduled = {}
    for slot in tt_slots:
        lid = slot.get("lecturer_id")
        if lid and lid != "null":
            if lid not in scheduled:
                scheduled[lid] = []
            scheduled[lid].append(slot.get("slot_number"))

    # Get today's attendance records to see who marked
    att_records = await db.attendance.find(
        {"date": today, "marked_by": {"$in": [s["id"] for s in staff]}},
        {"_id": 0, "marked_by": 1, "slot_number": 1}
    ).to_list(10000)

    marked_by_staff = {}
    for rec in att_records:
        mid = rec.get("marked_by")
        if mid:
            if mid not in marked_by_staff:
                marked_by_staff[mid] = set()
            marked_by_staff[mid].add(rec.get("slot_number"))

    logged_in = []
    not_logged_in = []
    filled_attendance = []
    not_filled_attendance = []

    for s in staff:
        sid = s["id"]
        login_time = s.get("last_login_at", "")
        is_logged_today = login_time >= today_start if login_time else False
        has_schedule = sid in scheduled
        slots_scheduled = scheduled.get(sid, [])
        slots_marked = list(marked_by_staff.get(sid, set()))
        has_filled = len(slots_marked) > 0

        entry = {
            "id": sid,
            "name": s.get("name", ""),
            "department": s.get("department", ""),
            "role": s.get("role", ""),
            "last_login_at": login_time,
            "logged_today": is_logged_today,
            "has_schedule_today": has_schedule,
            "slots_scheduled": len(slots_scheduled),
            "slots_marked": len(slots_marked),
        }

        if is_logged_today:
            logged_in.append(entry)
        else:
            not_logged_in.append(entry)

        if has_schedule:
            if has_filled:
                filled_attendance.append(entry)
            else:
                not_filled_attendance.append(entry)

    return {
        "total_staff": len(staff),
        "logged_in": logged_in,
        "not_logged_in": not_logged_in,
        "logged_in_count": len(logged_in),
        "not_logged_in_count": len(not_logged_in),
        "filled_attendance": filled_attendance,
        "not_filled_attendance": not_filled_attendance,
        "filled_count": len(filled_attendance),
        "not_filled_count": len(not_filled_attendance),
        "scheduled_staff_count": len(scheduled),
    }


# ==================== STAFF ACCOUNTABILITY (DEPT & CLASS WISE) ====================

@router.get("/staff-accountability")
async def get_staff_accountability(
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.INSTITUTE_ADMIN, UserRole.PRINCIPAL, UserRole.HOD]))
):
    """Department-wise staff login & attendance-filling status for today,
    with class-wise detail of missed (not marked) scheduled lectures."""
    ist_now = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
    today = ist_now.strftime("%Y-%m-%d")
    now_hm = ist_now.strftime("%H:%M")
    dow = ist_now.weekday()
    day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    day_start_utc = (datetime(ist_now.year, ist_now.month, ist_now.day, tzinfo=timezone.utc) - timedelta(hours=5, minutes=30)).isoformat()

    vertical_id = current_user.get("vertical_id")
    is_hod = current_user["role"] == UserRole.HOD
    dept_filter = current_user.get("department") if is_hod else None

    staff_q = {"role": {"$in": [UserRole.LECTURER, UserRole.HOD]}}
    if vertical_id:
        staff_q["vertical_id"] = vertical_id
    if dept_filter:
        staff_q["$or"] = [{"department": dept_filter}, {"additional_departments": dept_filter}]
    staff = await db.users.find(staff_q, {"_id": 0, "password": 0}).to_list(1000)
    staff_ids = {s["id"] for s in staff}

    tt_q = {"day_of_week": dow, "lecturer_id": {"$in": list(staff_ids)}}
    if vertical_id:
        tt_q["vertical_id"] = vertical_id
    if dept_filter:
        tt_q["branch"] = dept_filter
    tt_slots = await db.timetable.find(tt_q, {"_id": 0}).to_list(2000)

    subject_ids = list({s["subject_id"] for s in tt_slots if s.get("subject_id")})
    subjects = await db.subjects.find({"id": {"$in": subject_ids}}, {"_id": 0, "id": 1, "name": 1, "subject_type": 1}).to_list(500)
    subject_map = {s["id"]: s for s in subjects}

    # Which (subject, slot) pairs have attendance marked today (by anyone, incl. substitutes)
    att_records = await db.attendance.find(
        {"date": today, "$or": [{"subject_id": {"$in": subject_ids}}, {"marked_by": {"$in": list(staff_ids)}}]},
        {"_id": 0, "subject_id": 1, "slot_number": 1, "marked_by": 1}
    ).to_list(50000)
    marked_keys = {(r["subject_id"], r.get("slot_number")) for r in att_records}
    marked_by_keys = {(r.get("marked_by"), r.get("slot_number")) for r in att_records if r.get("marked_by")}

    # Group missed (ended, unmarked) slots per lecturer per subject-class
    missed_by_lecturer = {}
    scheduled_lecturers = set()
    for slot in tt_slots:
        lid = slot.get("lecturer_id")
        sub_id = slot.get("subject_id")
        if not lid or not sub_id:
            continue
        scheduled_lecturers.add(lid)
        start, end = get_lecture_timing(slot.get("slot_number"))
        if not end or end > now_hm:
            continue  # slot not ended yet
        # Filled if attendance exists for this subject+slot OR this lecturer marked anything at this slot
        if (sub_id, slot.get("slot_number")) in marked_keys or (lid, slot.get("slot_number")) in marked_by_keys:
            continue
        key = (lid, sub_id, slot.get("branch"), slot.get("year"), slot.get("division"), slot.get("batch"))
        entry = missed_by_lecturer.setdefault(key, {"slots": [], "times": []})
        entry["slots"].append(slot.get("slot_number"))
        entry["times"].append((start, end))

    lecturer_missed = {}
    for (lid, sub_id, branch, year, division, batch), v in missed_by_lecturer.items():
        slots_sorted = sorted(v["slots"])
        times = sorted(v["times"])
        sub = subject_map.get(sub_id, {})
        lecturer_missed.setdefault(lid, []).append({
            "subject_name": sub.get("name", "Unknown"),
            "subject_type": sub.get("subject_type", "theory"),
            "branch": branch,
            "year": year,
            "division": division,
            "batch": batch,
            "slots": slots_sorted,
            "time": f"{times[0][0]} - {times[-1][1]}" if times else "",
        })

    # Build department-wise breakdown (staff grouped by primary department)
    dept_map = {}
    total_not_logged = 0
    total_not_filled = 0
    total_missed_classes = 0
    logged_in_count = 0
    for s in staff:
        dept = dept_filter or s.get("department") or "Unassigned"
        d = dept_map.setdefault(dept, {"name": dept, "total_staff": 0, "not_logged_in": [], "not_filled": []})
        d["total_staff"] += 1

        login_time = s.get("last_login_at", "")
        logged_today = bool(login_time) and login_time >= day_start_utc
        if logged_today:
            logged_in_count += 1
        else:
            d["not_logged_in"].append({"name": s.get("name", ""), "role": s.get("role", ""), "last_login_at": login_time or None})
            total_not_logged += 1

        missed = lecturer_missed.get(s["id"], [])
        if missed:
            d["not_filled"].append({
                "name": s.get("name", ""),
                "role": s.get("role", ""),
                "logged_today": logged_today,
                "missed_classes": missed,
            })
            total_not_filled += 1
            total_missed_classes += len(missed)

    departments = sorted(dept_map.values(), key=lambda x: x["name"])
    for d in departments:
        d["not_logged_in_count"] = len(d["not_logged_in"])
        d["not_filled_count"] = len(d["not_filled"])
        d["missed_class_count"] = sum(len(nf["missed_classes"]) for nf in d["not_filled"])

    return {
        "date": today,
        "day_name": day_names[dow],
        "summary": {
            "total_staff": len(staff),
            "logged_in_count": logged_in_count,
            "not_logged_in_count": total_not_logged,
            "scheduled_staff_count": len(scheduled_lecturers),
            "not_filled_count": total_not_filled,
            "missed_classes_count": total_missed_classes,
        },
        "departments": departments,
    }


# ==================== CLASS-WISE ATTENDANCE ====================

@router.get("/executive/class-attendance/{vertical_id}")
async def get_class_attendance(
    vertical_id: str,
    date: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Attendance for a given date (default today) broken down by class (dept/year/division)"""
    today = date or (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d")
    departments = await db.departments.find({"vertical_id": vertical_id}, {"_id": 0}).to_list(50)

    class_data = []
    for dept in departments:
        # Get distinct year/division combos
        students = await db.users.find(
            {"role": UserRole.STUDENT, "vertical_id": vertical_id, "department": dept["name"]},
            {"_id": 0, "id": 1, "year": 1, "division": 1}
        ).to_list(5000)

        # Group by year+division
        groups = {}
        for stu in students:
            key = f"{stu.get('year', '?')}_{stu.get('division', '?')}"
            if key not in groups:
                groups[key] = {"year": stu.get("year"), "division": stu.get("division"), "student_ids": []}
            groups[key]["student_ids"].append(stu["id"])

        for key, grp in groups.items():
            sids = grp["student_ids"]
            # Student-based: present = students with at least one present record today
            present_ids = await db.attendance.distinct("student_id", {"student_id": {"$in": sids}, "date": today, "status": "present"})
            marked_ids = await db.attendance.distinct("student_id", {"student_id": {"$in": sids}, "date": today})
            present = len(present_ids)
            total = len(sids)
            has_attendance = len(marked_ids) > 0
            pct = round(present / total * 100, 1) if total > 0 and has_attendance else 0

            class_data.append({
                "department": dept["name"],
                "year": grp["year"],
                "division": grp["division"],
                "total_students": total,
                "present": present,
                "absent": (total - present) if has_attendance else 0,
                "marked": has_attendance,
                "percentage": pct,
            })

    class_data.sort(key=lambda x: (x["department"], x.get("year", 0), x.get("division", "")))
    return {"classes": class_data, "date": today}


@router.get("/executive/class-attendance-detail")
async def get_class_attendance_detail(
    department: str,
    year: int,
    division: str,
    date: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.INSTITUTE_ADMIN, UserRole.PRINCIPAL, UserRole.HOD]))
):
    """Drill-down for one class: present/absent/unmarked student names + the selected
    date's timetable slots with staff fill status."""
    if current_user["role"] == UserRole.HOD and current_user.get("department") != department:
        raise HTTPException(status_code=403, detail="Not authorized for this department")

    ist_now = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
    real_today = ist_now.strftime("%Y-%m-%d")
    today = date or real_today
    is_today = today == real_today
    now_hm = ist_now.strftime("%H:%M")
    try:
        dow = datetime.strptime(today, "%Y-%m-%d").weekday()
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format, use YYYY-MM-DD")
    vertical_id = current_user.get("vertical_id")

    div_match = {"$regex": f"^\\s*{re.escape(division.strip())}\\s*$", "$options": "i"}
    stu_q = {"role": UserRole.STUDENT, "department": department, "year": year, "division": div_match}
    if vertical_id:
        stu_q["vertical_id"] = vertical_id
    students = await db.users.find(stu_q, {"_id": 0, "id": 1, "name": 1, "roll_number": 1, "batch": 1}).to_list(500)
    students.sort(key=_roll_sort_key)
    sids = [s["id"] for s in students]

    recs = await db.attendance.find({"student_id": {"$in": sids}, "date": today}, {"_id": 0, "student_id": 1, "status": 1}).to_list(20000)
    present_ids = {r["student_id"] for r in recs if r.get("status") == "present"}
    marked_ids = {r["student_id"] for r in recs}

    present_students, absent_students, unmarked_students = [], [], []
    for s in students:
        entry = {"name": s.get("name"), "roll_number": s.get("roll_number"), "batch": s.get("batch")}
        if s["id"] in present_ids:
            present_students.append(entry)
        elif s["id"] in marked_ids:
            absent_students.append(entry)
        else:
            unmarked_students.append(entry)

    # Selected date's timetable slots for this class with fill status
    tt_q = {"branch": department, "year": year, "division": div_match, "day_of_week": dow}
    if vertical_id:
        tt_q["vertical_id"] = vertical_id
    tt_slots = await db.timetable.find(tt_q, {"_id": 0}).to_list(100)
    subject_ids = list({s["subject_id"] for s in tt_slots if s.get("subject_id")})
    lecturer_ids = list({s["lecturer_id"] for s in tt_slots if s.get("lecturer_id")})
    subjects = await db.subjects.find({"id": {"$in": subject_ids}}, {"_id": 0, "id": 1, "name": 1, "subject_type": 1}).to_list(100)
    lecturers = await db.users.find({"id": {"$in": lecturer_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(100)
    sub_map = {s["id"]: s for s in subjects}
    lec_map = {l["id"]: l for l in lecturers}

    slot_att = await db.attendance.find(
        {"date": today, "$or": [{"subject_id": {"$in": subject_ids}}, {"marked_by": {"$in": lecturer_ids}}]},
        {"_id": 0, "subject_id": 1, "slot_number": 1, "marked_by": 1}
    ).to_list(20000)
    marked_keys = {(r.get("subject_id"), r.get("slot_number")) for r in slot_att}
    marked_by_keys = {(r.get("marked_by"), r.get("slot_number")) for r in slot_att if r.get("marked_by")}

    slots_out = []
    for slot in sorted(tt_slots, key=lambda x: (x.get("slot_number") or 0, x.get("batch") or "")):
        sn = slot.get("slot_number")
        start, end = get_lecture_timing(sn)
        sub = sub_map.get(slot.get("subject_id"), {})
        filled = (slot.get("subject_id"), sn) in marked_keys or (slot.get("lecturer_id"), sn) in marked_by_keys
        if filled:
            status = "filled"
        elif not is_today or (end and end <= now_hm):
            status = "missed"
        else:
            status = "upcoming"
        slots_out.append({
            "slot_number": sn,
            "time": f"{start} - {end}",
            "subject_name": sub.get("name", "Unknown"),
            "subject_type": sub.get("subject_type", "theory"),
            "batch": slot.get("batch"),
            "lecturer_name": lec_map.get(slot.get("lecturer_id"), {}).get("name", "Not assigned"),
            "status": status,
        })

    return {
        "date": today,
        "department": department,
        "year": year,
        "division": division,
        "total_students": len(students),
        "present_students": present_students,
        "absent_students": absent_students,
        "unmarked_students": unmarked_students,
        "slots": slots_out,
    }


# ==================== SYLLABUS OVERVIEW ====================

@router.get("/executive/syllabus-overview/{vertical_id}")
async def get_syllabus_overview(
    vertical_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Get syllabus completion overview per department and class"""
    plans = await db.syllabus_plans.find(
        {"vertical_id": vertical_id, "status": "active"},
        {"_id": 0}
    ).to_list(500)

    if not plans:
        return {"departments": [], "classes": [], "summary": {"total": 0, "on_track": 0, "behind": 0, "avg_completion": 0}}

    # Get tracking data for all plans
    plan_ids = [p["id"] for p in plans]
    tracking = await db.syllabus_tracking.find(
        {"plan_id": {"$in": plan_ids}},
        {"_id": 0}
    ).to_list(5000)
    tracking_map = {}
    for t in tracking:
        pid = t.get("plan_id")
        if pid not in tracking_map:
            tracking_map[pid] = []
        tracking_map[pid].append(t)

    def calc_plan_pct(plan):
        plan_tracking = tracking_map.get(plan["id"], [])
        theory_done = sum(1 for t in plan_tracking if t.get("type") == "theory")
        prac_done = sum(1 for t in plan_tracking if t.get("type") == "practical")
        theory_total = plan.get("total_theory_lectures", 0) or 0
        prac_total = plan.get("total_practical_sessions", 0) or 0
        t_pct = round(theory_done / theory_total * 100, 1) if theory_total > 0 else 0
        p_pct = round(prac_done / prac_total * 100, 1) if prac_total > 0 else 0
        total = theory_total + prac_total
        done = theory_done + prac_done
        overall = round(done / total * 100, 1) if total > 0 else 0
        return {"theory_pct": t_pct, "practical_pct": p_pct, "overall_pct": overall, "theory_done": theory_done, "theory_total": theory_total, "practical_done": prac_done, "practical_total": prac_total}

    # Department aggregation
    dept_map = {}
    class_map = {}
    on_track = 0
    behind = 0
    total_pcts = []

    for plan in plans:
        pct = calc_plan_pct(plan)
        dept = plan.get("branch", "Unknown")
        cls_key = f"{dept}_Y{plan.get('year', '?')}_{plan.get('division', '?')}"

        if dept not in dept_map:
            dept_map[dept] = {"plans": 0, "total_pct": 0}
        dept_map[dept]["plans"] += 1
        dept_map[dept]["total_pct"] += pct["overall_pct"]

        if cls_key not in class_map:
            class_map[cls_key] = {"department": dept, "year": plan.get("year"), "division": plan.get("division"), "plans": 0, "total_pct": 0}
        class_map[cls_key]["plans"] += 1
        class_map[cls_key]["total_pct"] += pct["overall_pct"]

        total_pcts.append(pct["overall_pct"])
        # Rough 50% threshold for being on track
        if pct["overall_pct"] >= 40:
            on_track += 1
        else:
            behind += 1

    dept_results = []
    for name, data in dept_map.items():
        avg = round(data["total_pct"] / data["plans"], 1) if data["plans"] > 0 else 0
        dept_results.append({"department": name, "plans": data["plans"], "avg_completion": avg})

    class_results = []
    for key, data in class_map.items():
        avg = round(data["total_pct"] / data["plans"], 1) if data["plans"] > 0 else 0
        class_results.append({
            "department": data["department"],
            "year": data["year"],
            "division": data["division"],
            "plans": data["plans"],
            "avg_completion": avg,
        })

    avg_all = round(sum(total_pcts) / len(total_pcts), 1) if total_pcts else 0

    return {
        "departments": sorted(dept_results, key=lambda x: x["department"]),
        "classes": sorted(class_results, key=lambda x: (x["department"], x.get("year", 0))),
        "summary": {"total": len(plans), "on_track": on_track, "behind": behind, "avg_completion": avg_all},
    }


# ==================== ATTENDANCE TRENDS ====================

@router.get("/executive/attendance-trends/{vertical_id}")
async def get_attendance_trends(
    vertical_id: str,
    days: int = Query(default=7, ge=1, le=30),
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Get attendance trends for a vertical over the last N days"""
    student_ids = await db.users.distinct("id", {"role": UserRole.STUDENT, "vertical_id": vertical_id})
    if not student_ids:
        return {"trends": [], "department_trends": []}

    today = datetime.now(timezone.utc).date()
    trends = []
    for i in range(days - 1, -1, -1):
        d = today - timedelta(days=i)
        ds = d.strftime("%Y-%m-%d")
        total = await db.attendance.count_documents({"student_id": {"$in": student_ids}, "date": ds})
        present = await db.attendance.count_documents({"student_id": {"$in": student_ids}, "date": ds, "status": "present"})
        pct = round(present / total * 100, 1) if total > 0 else 0
        trends.append({"date": ds, "day": d.strftime("%a"), "total": total, "present": present, "percentage": pct})

    departments = await db.departments.find({"vertical_id": vertical_id}, {"_id": 0}).to_list(50)
    dept_trends = []
    start_ds = (today - timedelta(days=days - 1)).strftime("%Y-%m-%d")
    end_ds = today.strftime("%Y-%m-%d")
    for dept in departments:
        d_sids = await db.users.distinct("id", {"role": UserRole.STUDENT, "vertical_id": vertical_id, "department": dept["name"]})
        if not d_sids:
            dept_trends.append({"name": dept["name"], "avg_attendance": 0, "total_records": 0})
            continue
        d_total = await db.attendance.count_documents({"student_id": {"$in": d_sids}, "date": {"$gte": start_ds, "$lte": end_ds}})
        d_present = await db.attendance.count_documents({"student_id": {"$in": d_sids}, "date": {"$gte": start_ds, "$lte": end_ds}, "status": "present"})
        avg = round(d_present / d_total * 100, 1) if d_total > 0 else 0
        dept_trends.append({"name": dept["name"], "avg_attendance": avg, "total_records": d_total})

    return {"trends": trends, "department_trends": dept_trends}


# ==================== DEFAULTER STAFF ====================

@router.get("/executive/defaulter-staff/{vertical_id}")
async def get_defaulter_staff(
    vertical_id: str,
    days: int = Query(default=7, ge=1, le=30),
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Get staff who haven't filled attendance regularly"""
    today_date = datetime.now(timezone.utc).date()
    start_date = today_date - timedelta(days=days - 1)

    staff = await db.users.find(
        {"role": {"$in": [UserRole.LECTURER, UserRole.HOD]}, "vertical_id": vertical_id},
        {"_id": 0, "password": 0}
    ).to_list(500)

    tt_slots = await db.timetable.find({"vertical_id": vertical_id}, {"_id": 0}).to_list(500)
    lecturer_schedule = {}
    for slot in tt_slots:
        lid = slot.get("lecturer_id")
        if lid and lid != "null":
            if lid not in lecturer_schedule:
                lecturer_schedule[lid] = set()
            dow = slot.get("day_of_week")
            if dow is not None:
                lecturer_schedule[lid].add((dow, slot["slot_number"]))

    start_ds = start_date.strftime("%Y-%m-%d")
    end_ds = today_date.strftime("%Y-%m-%d")
    att_records = await db.attendance.find(
        {"date": {"$gte": start_ds, "$lte": end_ds}, "marked_by": {"$in": [s["id"] for s in staff]}},
        {"_id": 0, "date": 1, "marked_by": 1, "slot_number": 1}
    ).to_list(50000)

    staff_marking = {}
    for rec in att_records:
        mid = rec.get("marked_by")
        dt = rec.get("date")
        if mid and dt:
            if mid not in staff_marking:
                staff_marking[mid] = {}
            if dt not in staff_marking[mid]:
                staff_marking[mid][dt] = set()
            staff_marking[mid][dt].add(rec.get("slot_number"))

    working_days = []
    current = start_date
    while current <= today_date:
        if current.weekday() < 6:
            working_days.append(current)
        current += timedelta(days=1)

    defaulters = []
    for s in staff:
        sid = s["id"]
        schedule = lecturer_schedule.get(sid, set())
        if not schedule:
            continue

        expected = 0
        marked = 0
        missed_dates = []
        for day in working_days:
            dow = day.weekday()
            day_str = day.strftime("%Y-%m-%d")
            day_slots = {sn for (d, sn) in schedule if d == dow}
            if not day_slots:
                continue
            expected += len(day_slots)
            marked_slots = staff_marking.get(sid, {}).get(day_str, set())
            marked_count = len(day_slots.intersection(marked_slots))
            marked += marked_count
            if marked_count < len(day_slots):
                missed_dates.append(day_str)

        compliance_pct = round(marked / expected * 100, 1) if expected > 0 else 100
        if compliance_pct < 100:
            defaulters.append({
                "name": s.get("name", ""),
                "department": s.get("department", ""),
                "role": s.get("role", ""),
                "compliance_pct": compliance_pct,
                "expected": expected,
                "marked": marked,
                "missed_days": len(missed_dates),
                "recent_missed": missed_dates[-5:],
            })

    defaulters.sort(key=lambda x: x["compliance_pct"])
    return {"defaulters": defaulters, "period_days": days}


# ==================== AI INSIGHTS ====================

@router.get("/executive/ai-insights/{vertical_id}")
async def get_ai_insights(
    vertical_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Generate AI-powered insights for a vertical"""
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage

        api_key = os.environ.get("EMERGENT_LLM_KEY")
        if not api_key:
            return {"insights": "AI insights unavailable — API key not configured.", "generated": False}

        vertical = await db.verticals.find_one({"id": vertical_id}, {"_id": 0})
        if not vertical:
            raise HTTPException(status_code=404, detail="Vertical not found")

        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        today_dow = datetime.now(timezone.utc).weekday()

        # Gather data for the prompt
        total_students = await db.users.count_documents({"role": UserRole.STUDENT, "vertical_id": vertical_id})
        total_staff = await db.users.count_documents({"role": {"$in": [UserRole.LECTURER, UserRole.HOD]}, "vertical_id": vertical_id})

        departments = await db.departments.find({"vertical_id": vertical_id}, {"_id": 0}).to_list(50)
        dept_summary = []
        for dept in departments:
            d_sids = await db.users.distinct("id", {"role": UserRole.STUDENT, "vertical_id": vertical_id, "department": dept["name"]})
            d_total = await db.attendance.count_documents({"student_id": {"$in": d_sids}, "date": today}) if d_sids else 0
            d_present = await db.attendance.count_documents({"student_id": {"$in": d_sids}, "date": today, "status": "present"}) if d_sids else 0
            pct = round(d_present / d_total * 100, 1) if d_total > 0 else 0
            dept_summary.append(f"  - {dept['name']}: {len(d_sids)} students, today's attendance {pct}% ({d_present}/{d_total} records)")

        # Staff tracking
        today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0).isoformat()
        staff_list = await db.users.find(
            {"role": {"$in": [UserRole.LECTURER, UserRole.HOD]}, "vertical_id": vertical_id},
            {"_id": 0, "password": 0}
        ).to_list(500)
        logged_count = sum(1 for s in staff_list if (s.get("last_login_at") or "") >= today_start)
        not_logged = len(staff_list) - logged_count

        # Staff who have timetable today but haven't marked
        tt_today = await db.timetable.find({"vertical_id": vertical_id, "day_of_week": today_dow}, {"_id": 0}).to_list(500)
        scheduled_staff = set(s.get("lecturer_id") for s in tt_today if s.get("lecturer_id") and s.get("lecturer_id") != "null")
        att_markers = set()
        if scheduled_staff:
            att_today = await db.attendance.find({"date": today, "marked_by": {"$in": list(scheduled_staff)}}, {"_id": 0, "marked_by": 1}).to_list(10000)
            att_markers = set(r["marked_by"] for r in att_today)
        not_marked = len(scheduled_staff - att_markers)

        # Syllabus
        syllabus_plans = await db.syllabus_plans.count_documents({"vertical_id": vertical_id, "status": "active"})

        # 7-day attendance trend
        trend_data = []
        today_d = datetime.now(timezone.utc).date()
        student_ids = await db.users.distinct("id", {"role": UserRole.STUDENT, "vertical_id": vertical_id})
        for i in range(6, -1, -1):
            d = today_d - timedelta(days=i)
            ds = d.strftime("%Y-%m-%d")
            t = await db.attendance.count_documents({"student_id": {"$in": student_ids}, "date": ds}) if student_ids else 0
            p = await db.attendance.count_documents({"student_id": {"$in": student_ids}, "date": ds, "status": "present"}) if student_ids else 0
            pct = round(p / t * 100, 1) if t > 0 else 0
            trend_data.append(f"  {d.strftime('%a %d/%m')}: {pct}%")

        prompt_data = f"""Analyze this educational institute data for "{vertical['name']}" and provide a concise executive summary with actionable insights. Be specific with numbers.

Date: {today}
Total Students: {total_students}
Total Staff: {total_staff}
Active Syllabus Plans: {syllabus_plans}

Department Breakdown:
{chr(10).join(dept_summary) if dept_summary else '  No departments found'}

Staff Activity Today:
  - Logged in today: {logged_count}/{len(staff_list)}
  - Not logged in: {not_logged}
  - Scheduled staff who haven't marked attendance: {not_marked}/{len(scheduled_staff)}

7-Day Attendance Trend:
{chr(10).join(trend_data) if trend_data else '  No data'}

Provide:
1. A 2-3 line DAILY SUMMARY of the current state
2. Up to 3 KEY ALERTS (issues needing attention) — flag with severity (Critical/Warning/Info)
3. Up to 2 RECOMMENDATIONS for improvement
Keep it concise, data-driven, and actionable. Use plain text, no markdown. Address the Super Admin directly."""

        chat = LlmChat(
            api_key=api_key,
            session_id=f"exec-insights-{vertical_id}-{today}",
            system_message="You are an AI analytics assistant for an educational institute attendance management system. Provide concise, actionable executive insights. Be data-driven and specific."
        ).with_model("gemini", "gemini-3-flash-preview")

        response = await chat.send_message(UserMessage(text=prompt_data))
        return {"insights": response.strip(), "generated": True, "generated_at": datetime.now(timezone.utc).isoformat()}

    except Exception as e:
        return {"insights": f"Unable to generate AI insights: {str(e)}", "generated": False}


# ==================== BACKUP & RESET ====================

@router.get("/executive/backup/{vertical_id}")
async def backup_vertical_data(
    vertical_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Download full backup of a vertical's data as JSON"""
    vertical = await db.verticals.find_one({"id": vertical_id}, {"_id": 0})
    if not vertical:
        raise HTTPException(status_code=404, detail="Vertical not found")

    backup = {"vertical": vertical, "exported_at": datetime.now(timezone.utc).isoformat(), "collections": {}}
    collections_with_vid = ["users", "departments", "subjects", "classes", "infrastructure", "timetable", "timetable_locks", "syllabus_plans", "syllabus_tracking"]
    for col_name in collections_with_vid:
        docs = await db[col_name].find({"vertical_id": vertical_id}, {"_id": 0}).to_list(50000)
        backup["collections"][col_name] = docs

    student_ids = await db.users.distinct("id", {"role": UserRole.STUDENT, "vertical_id": vertical_id})
    if student_ids:
        attendance = await db.attendance.find({"student_id": {"$in": student_ids}}, {"_id": 0}).to_list(100000)
        backup["collections"]["attendance"] = attendance

    backup["summary"] = {col: len(docs) for col, docs in backup["collections"].items()}

    output = io.BytesIO()
    output.write(json.dumps(backup, default=str, indent=2).encode('utf-8'))
    output.seek(0)

    filename = f"backup_{vertical['name'].replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M')}.json"
    return StreamingResponse(output, media_type="application/json", headers={"Content-Disposition": f"attachment; filename={filename}"})


@router.get("/executive/backup-csv/{vertical_id}")
async def backup_vertical_csv(
    vertical_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Download user data for a vertical as CSV"""
    vertical = await db.verticals.find_one({"id": vertical_id}, {"_id": 0})
    if not vertical:
        raise HTTPException(status_code=404, detail="Vertical not found")

    users = await db.users.find({"vertical_id": vertical_id}, {"_id": 0, "password": 0}).to_list(50000)
    output = io.StringIO()
    if users:
        fields = ["name", "email", "mobile", "role", "department", "year", "division", "roll_number", "prn"]
        writer = csv.DictWriter(output, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        for u in users:
            writer.writerow(u)

    csv_bytes = output.getvalue().encode('utf-8')
    buf = io.BytesIO(csv_bytes)
    buf.seek(0)
    filename = f"users_{vertical['name'].replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    return StreamingResponse(buf, media_type="text/csv", headers={"Content-Disposition": f"attachment; filename={filename}"})


@router.post("/executive/reset/{vertical_id}")
async def reset_vertical_data(
    vertical_id: str,
    data: dict = {},
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Reset all data for a vertical. Keeps vertical config and admin accounts."""
    vertical = await db.verticals.find_one({"id": vertical_id}, {"_id": 0})
    if not vertical:
        raise HTTPException(status_code=404, detail="Vertical not found")

    confirm = data.get("confirm", "")
    if confirm != vertical["name"]:
        raise HTTPException(status_code=400, detail=f"Type the institute name '{vertical['name']}' to confirm reset")

    deleted = {}
    res = await db.users.delete_many({"vertical_id": vertical_id, "role": {"$in": [UserRole.STUDENT, UserRole.PARENT, UserRole.LECTURER, UserRole.HOD]}})
    deleted["users"] = res.deleted_count

    for col in ["subjects", "classes", "infrastructure", "timetable", "timetable_locks", "syllabus_plans", "syllabus_tracking"]:
        res = await db[col].delete_many({"vertical_id": vertical_id})
        deleted[col] = res.deleted_count

    return {
        "message": f"All data for '{vertical['name']}' has been reset. Departments and admin accounts are preserved.",
        "deleted": deleted,
    }



# ==================== DATABASE CLEANUP ====================

@router.get("/executive/orphaned-data")
async def get_orphaned_data(
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Scan for orphaned data (records without vertical_id or with deleted vertical's id)"""
    active_vids = await db.verticals.distinct("id")

    collections_to_check = {
        "users": "vertical_id",
        "departments": "vertical_id",
        "subjects": "vertical_id",
        "classes": "vertical_id",
        "infrastructure": "vertical_id",
        "timetable": "vertical_id",
        "timetable_locks": "vertical_id",
        "syllabus_plans": "vertical_id",
        "syllabus_tracking": "plan_id",
        "mentor_batches": "vertical_id",
        "notices": "vertical_id",
        "special_events": "vertical_id",
        "marks": "vertical_id",
        "invites": "vertical_id",
        "lecture_adjustments": "vertical_id",
    }

    orphaned = {}
    total_orphaned = 0

    for col_name, vid_field in collections_to_check.items():
        if vid_field == "vertical_id":
            # Orphaned = missing vertical_id OR vertical_id of a deleted vertical ($nin also matches missing field)
            q = {"vertical_id": {"$nin": active_vids}}
            if col_name == "users":
                q["role"] = {"$nin": [UserRole.SUPER_ADMIN, UserRole.PRINCIPAL]}
            count = await db[col_name].count_documents(q)
        else:
            count = 0

        if count > 0:
            orphaned[col_name] = count
            total_orphaned += count

    # Check attendance — orphaned = student_id not in any active user
    active_student_ids = await db.users.distinct("id", {"role": "student"})
    att_orphaned = await db.attendance.count_documents({"student_id": {"$nin": active_student_ids}}) if active_student_ids else await db.attendance.count_documents({})
    if att_orphaned > 0:
        orphaned["attendance"] = att_orphaned
        total_orphaned += att_orphaned

    return {
        "active_verticals": len(active_vids),
        "orphaned_collections": orphaned,
        "total_orphaned_records": total_orphaned,
    }


@router.get("/executive/orphaned-data/details")
async def get_orphaned_data_details(
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Detailed breakdown of orphaned records grouped by department, with sample names"""
    active_vids = await db.verticals.distinct("id")
    orphan_q = {"$or": [{"vertical_id": {"$exists": False}}, {"vertical_id": {"$nin": active_vids}}]}
    
    col_config = {
        "users": {"dept_fields": ["department"], "label": lambda d: f"{d.get('name','?')} ({d.get('role','?')})"},
        "departments": {"dept_fields": ["name"], "label": lambda d: d.get("name", "?")},
        "subjects": {"dept_fields": ["branch"], "label": lambda d: d.get("name", "?")},
        "classes": {"dept_fields": ["branch"], "label": lambda d: f"Y{d.get('year','?')} {d.get('division','?')}"},
        "infrastructure": {"dept_fields": ["department", "branch"], "label": lambda d: d.get("name", "?")},
        "timetable": {"dept_fields": ["branch"], "label": lambda d: f"Day{d.get('day_of_week','?')} Slot{d.get('slot_number','?')}"},
        "timetable_locks": {"dept_fields": ["branch"], "label": lambda d: f"Y{d.get('year','?')} {d.get('division','?')}"},
        "syllabus_plans": {"dept_fields": ["branch"], "label": lambda d: d.get("subject_name", "?")},
        "mentor_batches": {"dept_fields": ["department", "branch"], "label": lambda d: d.get("batch_name") or d.get("mentor_name", "?")},
        "notices": {"dept_fields": ["department", "branch"], "label": lambda d: d.get("title", "?")},
        "special_events": {"dept_fields": ["department", "branch"], "label": lambda d: d.get("title") or d.get("name", "?")},
        "marks": {"dept_fields": ["department", "branch"], "label": lambda d: d.get("subject_name", "?")},
        "invites": {"dept_fields": ["department"], "label": lambda d: f"{d.get('email','?')} ({d.get('role','?')})"},
        "lecture_adjustments": {"dept_fields": ["branch", "department"], "label": lambda d: d.get("date", "?")},
    }
    
    result = []
    all_departments = set()
    for col_name, cfg in col_config.items():
        q = orphan_q if col_name != "users" else {"$and": [orphan_q, {"role": {"$nin": [UserRole.SUPER_ADMIN, UserRole.PRINCIPAL]}}]}
        docs = await db[col_name].find(q, {"_id": 0, "password": 0}).to_list(3000)
        if not docs:
            continue
        groups = {}
        for d in docs:
            dept = None
            for f in cfg["dept_fields"]:
                if d.get(f):
                    dept = d[f]
                    break
            dept = dept or "(no department)"
            g = groups.setdefault(dept, {"count": 0, "samples": []})
            g["count"] += 1
            if len(g["samples"]) < 5:
                try:
                    g["samples"].append(cfg["label"](d))
                except Exception:
                    pass
            if dept != "(no department)":
                all_departments.add(dept)
        result.append({
            "collection": col_name,
            "total": len(docs),
            "groups": [{"department": k, **v} for k, v in sorted(groups.items())]
        })
    
    return {"collections": result, "departments": sorted(all_departments)}


@router.post("/executive/orphaned-data/relink")
async def relink_orphaned_data(
    data: dict,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """SAFE repair: assign orphaned records of a department to an existing vertical instead of deleting"""
    department = data.get("department")
    vertical_id = data.get("vertical_id")
    if not department or not vertical_id:
        raise HTTPException(status_code=400, detail="department and vertical_id are required")
    vertical = await db.verticals.find_one({"id": vertical_id}, {"_id": 0, "name": 1})
    if not vertical:
        raise HTTPException(status_code=404, detail="Institute (vertical) not found")
    
    active_vids = await db.verticals.distinct("id")
    orphan_filter = {"$or": [{"vertical_id": {"$exists": False}}, {"vertical_id": {"$nin": active_vids}}]}
    
    col_dept_fields = {
        "users": ["department"],
        "departments": ["name"],
        "subjects": ["branch"],
        "classes": ["branch"],
        "infrastructure": ["department", "branch"],
        "timetable": ["branch"],
        "timetable_locks": ["branch"],
        "syllabus_plans": ["branch"],
        "mentor_batches": ["department", "branch"],
        "notices": ["department", "branch"],
        "special_events": ["department", "branch"],
        "marks": ["department", "branch"],
        "invites": ["department"],
        "lecture_adjustments": ["branch", "department"],
    }
    
    relinked = {}
    for col_name, fields in col_dept_fields.items():
        dept_match = {"$or": [{f: department} for f in fields]}
        res = await db[col_name].update_many(
            {"$and": [orphan_filter, dept_match]},
            {"$set": {"vertical_id": vertical_id}}
        )
        if res.modified_count > 0:
            relinked[col_name] = res.modified_count
    
    # Ensure the department exists in the target vertical
    dept_exists = await db.departments.find_one({"name": department, "vertical_id": vertical_id}, {"_id": 1})
    if not dept_exists:
        import uuid as _uuid
        await db.departments.insert_one({"id": str(_uuid.uuid4()), "name": department, "vertical_id": vertical_id})
        relinked["departments"] = relinked.get("departments", 0) + 1
    
    return {
        "message": f"Re-linked {sum(relinked.values())} records of '{department}' to '{vertical['name']}'. This data is now safe and will no longer appear as orphaned.",
        "relinked": relinked,
        "total_relinked": sum(relinked.values()),
    }


@router.post("/executive/cleanup-orphaned")
async def cleanup_orphaned_data(
    data: dict = {},
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Delete all orphaned data (records without vertical_id or with deleted vertical's id)"""
    confirm = data.get("confirm", "")
    if confirm != "DELETE_ORPHANED":
        raise HTTPException(status_code=400, detail="Type 'DELETE_ORPHANED' to confirm cleanup")

    active_vids = await db.verticals.distinct("id")
    deleted = {}

    collections = ["users", "departments", "subjects", "classes", "infrastructure",
                    "timetable", "timetable_locks", "syllabus_plans",
                    "mentor_batches", "notices", "special_events", "marks",
                    "invites", "lecture_adjustments"]

    for col_name in collections:
        # Orphaned = missing vertical_id OR vertical_id of a deleted vertical ($nin also matches missing field)
        q = {"vertical_id": {"$nin": active_vids}}
        if col_name == "users":
            q["role"] = {"$nin": [UserRole.SUPER_ADMIN, UserRole.PRINCIPAL]}
        r1 = await db[col_name].delete_many(q)
        total = r1.deleted_count
        if total > 0:
            deleted[col_name] = total

    # Cleanup attendance for students that no longer exist
    active_student_ids = await db.users.distinct("id", {"role": "student"})
    if active_student_ids:
        r = await db.attendance.delete_many({"student_id": {"$nin": active_student_ids}})
    else:
        r = await db.attendance.delete_many({})
    if r.deleted_count > 0:
        deleted["attendance"] = r.deleted_count

    # Cleanup syllabus tracking for plans that no longer exist
    active_plan_ids = await db.syllabus_plans.distinct("id")
    if active_plan_ids:
        r = await db.syllabus_tracking.delete_many({"plan_id": {"$nin": active_plan_ids}})
    else:
        r = await db.syllabus_tracking.delete_many({})
    if r.deleted_count > 0:
        deleted["syllabus_tracking"] = r.deleted_count

    return {
        "message": "Orphaned data cleanup completed.",
        "deleted": deleted,
        "total_deleted": sum(deleted.values()),
    }
