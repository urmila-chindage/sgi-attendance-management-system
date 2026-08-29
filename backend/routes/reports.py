from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from typing import List, Optional
from datetime import datetime, timezone, timedelta
import uuid, io

from database import db
from auth import get_current_user, check_role
from helpers import _roll_sort_key, _get_lecturer_ids, get_lecture_timing, _batch_matches
from models.schemas import UserRole, UserResponse, DashboardStats
from models.schemas import ClassBatchCreate, ClassBatchResponse

router = APIRouter()

# ==================== LECTURER INFO ====================

@router.get("/lecturer/dashboard-info")
async def get_lecturer_dashboard_info(
    current_user: dict = Depends(check_role([UserRole.LECTURER]))
):
    """Get dashboard info for a lecturer including mentor batches and coordinator classes"""
    lecturer_id = current_user["id"]
    
    # Get mentor batches assigned to this lecturer
    mentor_batches = await db.mentor_batches.find(
        {"mentor_id": lecturer_id},
        {"_id": 0}
    ).to_list(50)
    
    mentor_batch_info = []
    
    if mentor_batches:
        # Batch fetch: Collect all student IDs from all batches
        all_student_ids = []
        batch_ids = []
        for batch in mentor_batches:
            all_student_ids.extend(batch.get("student_ids", []))
            batch_ids.append(batch["id"])
        
        # Batch query for all students
        students_list = await db.users.find(
            {"id": {"$in": all_student_ids}},
            {"_id": 0, "id": 1, "name": 1, "enrollment_no": 1}
        ).to_list(500)
        students_map = {s["id"]: s for s in students_list}
        
        # Batch query for meeting counts using aggregation
        meetings_counts_result = await db.mentor_meetings.aggregate([
            {"$match": {"batch_id": {"$in": batch_ids}}},
            {"$group": {"_id": "$batch_id", "count": {"$sum": 1}}}
        ]).to_list(100)
        meetings_counts_map = {r["_id"]: r["count"] for r in meetings_counts_result}
        
        for batch in mentor_batches:
            batch_students = [students_map[sid] for sid in batch.get("student_ids", []) if sid in students_map]
            meetings_count = meetings_counts_map.get(batch["id"], 0)
            
            mentor_batch_info.append({
                "id": batch["id"],
                "name": batch["name"],
                "branch": batch["branch"],
                "year": batch["year"],
                "division": batch["division"],
                "student_count": len(batch_students),
                "students": [{"id": s["id"], "name": s["name"], "enrollment_no": s.get("enrollment_no", "")} for s in batch_students],
                "meetings_count": meetings_count
            })
    
    # Get classes where this lecturer is the coordinator
    coordinator_classes = await db.classes.find(
        {"coordinator_id": lecturer_id},
        {"_id": 0}
    ).to_list(50)
    
    coordinator_class_info = []
    
    if coordinator_classes:
        # Batch fetch: Get student counts using aggregation
        student_counts_pipeline = [
            {"$match": {"role": UserRole.STUDENT}},
            {"$group": {
                "_id": {"department": "$department", "year": "$year", "division": "$division"},
                "count": {"$sum": 1}
            }}
        ]
        student_counts_result = await db.users.aggregate(student_counts_pipeline).to_list(500)
        student_counts_map = {
            (r["_id"]["department"], r["_id"]["year"], r["_id"]["division"]): r["count"]
            for r in student_counts_result
        }
        
        # Batch fetch: Get all subjects for branch/year combinations
        branch_year_combos = list(set((cls["branch"], cls["year"]) for cls in coordinator_classes))
        subjects_query = {"$or": [{"branch": b, "year": y} for b, y in branch_year_combos]} if branch_year_combos else {}
        all_subjects = await db.subjects.find(subjects_query, {"_id": 0, "branch": 1, "year": 1, "name": 1, "code": 1, "subject_type": 1}).to_list(200) if subjects_query else []
        subjects_map = {}
        for s in all_subjects:
            key = (s["branch"], s["year"])
            if key not in subjects_map:
                subjects_map[key] = []
            subjects_map[key].append({"name": s["name"], "code": s["code"], "subject_type": s["subject_type"]})
        
        for cls in coordinator_classes:
            student_count = student_counts_map.get((cls["branch"], cls["year"], cls["division"]), 0)
            subjects = subjects_map.get((cls["branch"], cls["year"]), [])
            
            coordinator_class_info.append({
                "id": cls["id"],
                "branch": cls["branch"],
                "year": cls["year"],
                "division": cls["division"],
                "student_count": student_count,
                "subject_count": len(subjects),
                "subjects": subjects
            })
    
    return {
        "mentor_batches": mentor_batch_info,
        "coordinator_classes": coordinator_class_info,
        "is_mentor": len(mentor_batch_info) > 0,
        "is_coordinator": len(coordinator_class_info) > 0
    }

@router.get("/lecturer/today-schedule")
async def get_lecturer_today_schedule(
    current_user: dict = Depends(check_role([UserRole.LECTURER, UserRole.HOD]))
):
    """Get lecturer's schedule for today with current slot highlighted"""
    search_ids = await _get_lecturer_ids(current_user)
    lecturer_id = current_user["id"]
    
    # Get current day (Monday=0, Sunday=6)
    now = datetime.now(timezone.utc)
    # Adjust for IST (UTC+5:30)
    ist_offset = timedelta(hours=5, minutes=30)
    ist_now = now + ist_offset
    day_of_week = ist_now.weekday()  # Monday=0, Sunday=6
    
    # Map to our system (Monday=0, Saturday=5)
    if day_of_week == 6:  # Sunday
        return {"today_schedule": [], "current_slot": None, "is_timetable_locked": False, "day_name": "Sunday"}
    
    day_index = day_of_week  # 0-5 for Mon-Sat
    day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    current_date = ist_now.strftime("%Y-%m-%d")
    
    # Get lecturer's timetable slots for today
    slots = await db.timetable.find({
        "lecturer_id": {"$in": search_ids},
        "day_of_week": day_index
    }, {"_id": 0}).to_list(20)
    
    # Apply timetable overrides for today's date
    overrides_away = await db.timetable_overrides.find({
        "original_lecturer_id": {"$in": search_ids},
        "date": current_date
    }, {"_id": 0}).to_list(20)
    
    overrides_to_me = await db.timetable_overrides.find({
        "substitute_lecturer_id": {"$in": search_ids},
        "date": current_date
    }, {"_id": 0}).to_list(20)
    
    # Remove slots that were overridden away from this lecturer
    override_away_slots = {(o["slot_number"], o["branch"], o["year"], o["division"]) for o in overrides_away}
    slots = [s for s in slots if (s["slot_number"], s["branch"], s["year"], s["division"]) not in override_away_slots]
    
    # Add slots that were overridden TO this lecturer
    for ov in overrides_to_me:
        original_slot = await db.timetable.find_one({
            "slot_number": ov["slot_number"],
            "branch": ov["branch"],
            "year": ov["year"],
            "division": ov["division"],
            "day_of_week": day_index
        }, {"_id": 0})
        if original_slot:
            override_slot = {**original_slot, "lecturer_id": lecturer_id, "is_override": True}
            slots.append(override_slot)
    
    # Check if timetable is locked for any of the classes
    is_locked = False
    if slots:
        first_slot = slots[0]
        lock_doc = await db.timetable_locks.find_one({
            "branch": first_slot["branch"],
            "year": first_slot["year"],
            "division": first_slot["division"]
        }, {"_id": 0})
        is_locked = lock_doc.get("is_locked", False) if lock_doc else False
    
    # Enrich with subject info
    slot_timings = {
        1: ("10:15", "11:15"), 2: ("11:15", "12:15"),
        3: ("13:00", "14:00"), 4: ("14:00", "15:00"),
        5: ("15:15", "16:15"), 6: ("16:15", "17:15")
    }
    
    enriched = []
    for slot in slots:
        subject = await db.subjects.find_one({"id": slot["subject_id"]}, {"_id": 0})
        start_time, end_time = slot_timings.get(slot["slot_number"], ("", ""))
        
        enriched.append({
            "id": slot.get("id"),
            "slot_number": slot["slot_number"],
            "subject_id": slot["subject_id"],
            "subject_name": subject["name"] if subject else "Unknown",
            "subject_type": subject["subject_type"] if subject else "theory",
            "branch": slot["branch"],
            "year": slot["year"],
            "division": slot["division"],
            "room": slot.get("room"),
            "batch": slot.get("batch"),
            "start_time": start_time,
            "end_time": end_time,
            "is_override": slot.get("is_override", False)
        })
    
    # Sort by slot number
    enriched.sort(key=lambda x: (x["slot_number"], x.get("batch") or ""))
    
    # Merge consecutive practical slots (1+2, 3+4, 5+6)
    merged = []
    skip_next = set()
    for i, slot in enumerate(enriched):
        if slot["slot_number"] in skip_next:
            continue
        
        if slot["subject_type"] == "practical" and slot["slot_number"] % 2 == 1:
            # Look for the next consecutive slot with same subject and batch
            pair_slot_num = slot["slot_number"] + 1
            pair = next(
                (s for s in enriched if s["slot_number"] == pair_slot_num
                 and s["subject_id"] == slot["subject_id"]
                 and s.get("batch") == slot.get("batch")
                 and s["branch"] == slot["branch"]
                 and s["year"] == slot["year"]
                 and s["division"] == slot["division"]),
                None
            )
            if pair:
                # Merge: use first slot's start time, second slot's end time
                merged_slot = {
                    **slot,
                    "end_time": pair["end_time"],
                    "merged_slots": [slot["slot_number"], pair["slot_number"]],
                    "is_merged": True
                }
                merged.append(merged_slot)
                skip_next.add(pair["slot_number"])
                continue
        
        slot["merged_slots"] = [slot["slot_number"]]
        slot["is_merged"] = False
        merged.append(slot)
    
    # Determine current slot based on time
    current_slot_number = None
    current_time = ist_now.strftime("%H:%M")
    
    slot_ranges = [
        (1, "10:15", "11:15"), (2, "11:15", "12:15"),
        (3, "13:00", "14:00"), (4, "14:00", "15:00"),
        (5, "15:15", "16:15"), (6, "16:15", "17:15")
    ]
    
    for slot_num, start, end in slot_ranges:
        if start <= current_time <= end:
            current_slot_number = slot_num
            break
    
    # Find next upcoming slot if no current slot
    next_slot_number = None
    if not current_slot_number:
        for slot_num, start, end in slot_ranges:
            if current_time < start:
                next_slot_number = slot_num
                break
    
    # Flag slots that already have attendance submitted today
    for slot in merged:
        att_q = {"subject_id": slot["subject_id"], "date": current_date, "slot_number": {"$in": slot["merged_slots"]}}
        recs = await db.attendance.find(att_q, {"_id": 0, "batch": 1}).to_list(300)
        if slot.get("batch"):
            recs = [r for r in recs if not r.get("batch") or _batch_matches(r.get("batch"), slot["batch"])]
        slot["attendance_marked"] = len(recs) > 0
    
    return {
        "today_schedule": merged,
        "current_slot_number": current_slot_number,
        "next_slot_number": next_slot_number,
        "is_timetable_locked": is_locked,
        "day_name": day_names[day_index],
        "current_time": current_time
    }

@router.get("/lecturer/current-class")
async def get_lecturer_current_class(
    current_user: dict = Depends(check_role([UserRole.LECTURER, UserRole.HOD]))
):
    """Get the lecturer's current or next scheduled class for quick attendance marking"""
    search_ids = await _get_lecturer_ids(current_user)
    lecturer_id = current_user["id"]
    
    # Get current day and time in IST
    now = datetime.now(timezone.utc)
    ist_offset = timedelta(hours=5, minutes=30)
    ist_now = now + ist_offset
    day_of_week = ist_now.weekday()
    
    if day_of_week == 6:  # Sunday
        return {"current_class": None, "mode": "no_class", "message": "No classes on Sunday"}
    
    current_time = ist_now.strftime("%H:%M")
    current_date = ist_now.strftime("%Y-%m-%d")
    
    # Determine current or next slot
    slot_ranges = [
        (1, "10:15", "11:15"), (2, "11:15", "12:15"),
        (3, "13:00", "14:00"), (4, "14:00", "15:00"),
        (5, "15:15", "16:15"), (6, "16:15", "17:15")
    ]
    
    target_slot = None
    mode = "current"
    
    for slot_num, start, end in slot_ranges:
        if start <= current_time <= end:
            target_slot = slot_num
            mode = "current"
            break
    
    if not target_slot:
        for slot_num, start, end in slot_ranges:
            if current_time < start:
                target_slot = slot_num
                mode = "upcoming"
                break
    
    if not target_slot:
        return {"current_class": None, "mode": "day_ended", "message": "All classes for today have ended"}
    
    # Check overrides for today
    overrides_away = await db.timetable_overrides.find({
        "original_lecturer_id": {"$in": search_ids},
        "date": current_date
    }, {"_id": 0}).to_list(20)
    override_away_slots = {(o["slot_number"], o["branch"], o["year"], o["division"]) for o in overrides_away}
    
    overrides_to_me = await db.timetable_overrides.find({
        "substitute_lecturer_id": {"$in": search_ids},
        "date": current_date
    }, {"_id": 0}).to_list(20)
    
    # Try to find a class starting from target_slot
    for try_slot in range(target_slot, 7):
        slot = await db.timetable.find_one({
            "lecturer_id": {"$in": search_ids},
            "day_of_week": day_of_week,
            "slot_number": try_slot
        }, {"_id": 0})
        
        # Check if this slot was overridden away
        if slot and (slot["slot_number"], slot["branch"], slot["year"], slot["division"]) in override_away_slots:
            slot = None
        
        # Check if there's an override TO me for this slot
        if not slot:
            for ov in overrides_to_me:
                if ov["slot_number"] == try_slot:
                    original_slot = await db.timetable.find_one({
                        "slot_number": try_slot,
                        "branch": ov["branch"],
                        "year": ov["year"],
                        "division": ov["division"],
                        "day_of_week": day_of_week
                    }, {"_id": 0})
                    if original_slot:
                        slot = {**original_slot, "lecturer_id": lecturer_id}
                        break
        
        if slot:
            target_slot = try_slot
            if try_slot > target_slot:
                mode = "upcoming"
            break
    
    if not slot:
        return {"current_class": None, "mode": "no_class_today", "message": "No more classes scheduled for today"}
    
    # Check if timetable is locked
    lock_doc = await db.timetable_locks.find_one({
        "branch": slot["branch"],
        "year": slot["year"],
        "division": slot["division"]
    }, {"_id": 0})
    is_locked = lock_doc.get("is_locked", False) if lock_doc else False
    
    # Get subject info
    subject = await db.subjects.find_one({"id": slot["subject_id"]}, {"_id": 0})
    
    # Get timing
    slot_timings = {
        1: ("10:15", "11:15"), 2: ("11:15", "12:15"),
        3: ("13:00", "14:00"), 4: ("14:00", "15:00"),
        5: ("15:15", "16:15"), 6: ("16:15", "17:15")
    }
    start_time, end_time = slot_timings.get(target_slot, ("", ""))
    
    # Check for merged practical slots
    merged_slots = [target_slot]
    is_merged = False
    if subject and subject.get("subject_type") == "practical":
        pair_slot_num = target_slot + 1
        if pair_slot_num <= 6 and (target_slot % 2 == 1):  # Check pairs: 1+2, 3+4, 5+6
            pair = await db.timetable.find_one({
                "lecturer_id": lecturer_id,
                "day_of_week": day_of_week,
                "slot_number": pair_slot_num,
                "subject_id": slot["subject_id"],
                "branch": slot["branch"],
                "year": slot["year"],
                "division": slot["division"]
            }, {"_id": 0})
            if pair:
                _, pair_end = slot_timings.get(pair_slot_num, ("", ""))
                end_time = pair_end
                merged_slots = [target_slot, pair_slot_num]
                is_merged = True
    
    att_q = {"subject_id": slot["subject_id"], "date": current_date, "slot_number": {"$in": merged_slots}}
    att_recs = await db.attendance.find(att_q, {"_id": 0, "batch": 1}).to_list(300)
    if slot.get("batch"):
        att_recs = [r for r in att_recs if not r.get("batch") or _batch_matches(r.get("batch"), slot["batch"])]
    attendance_marked = len(att_recs) > 0
    
    return {
        "current_class": {
            "slot_id": slot.get("id"),
            "attendance_marked": attendance_marked,
            "slot_number": target_slot,
            "subject_id": slot["subject_id"],
            "subject_name": subject["name"] if subject else "Unknown",
            "subject_type": subject["subject_type"] if subject else "theory",
            "branch": slot["branch"],
            "year": slot["year"],
            "division": slot["division"],
            "room": slot.get("room"),
            "batch": slot.get("batch"),
            "start_time": start_time,
            "end_time": end_time,
            "date": current_date,
            "merged_slots": merged_slots,
            "is_merged": is_merged
        },
        "mode": mode,
        "is_timetable_locked": is_locked,
        "message": f"{'Current' if mode == 'current' else 'Next'} class: {subject['name'] if subject else 'Unknown'}"
    }

# Batches are per class and apply to ALL subjects and mentor management

@router.post("/class-batches", response_model=ClassBatchResponse)
async def create_class_batch(
    batch_data: ClassBatchCreate,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Create a batch for a class (applies to all subjects and mentoring)"""
    # Verify class exists
    cls = await db.classes.find_one({"id": batch_data.class_id}, {"_id": 0})
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")
    
    # Verify students exist and belong to the class
    students = await db.users.find({
        "id": {"$in": batch_data.student_ids},
        "role": UserRole.STUDENT,
        "department": cls["branch"],
        "year": cls["year"],
        "division": cls["division"]
    }, {"_id": 0}).to_list(100)
    
    if len(students) != len(batch_data.student_ids):
        raise HTTPException(status_code=400, detail="Some students not found or don't belong to this class")
    
    # Check if any students are already in a batch for this class
    existing_batches = await db.class_batches.find({"class_id": batch_data.class_id}, {"_id": 0}).to_list(100)
    already_assigned = set()
    for eb in existing_batches:
        already_assigned.update(eb.get("student_ids", []))
    
    conflicts = [s for s in batch_data.student_ids if s in already_assigned]
    if conflicts:
        raise HTTPException(status_code=400, detail=f"{len(conflicts)} students are already assigned to another batch in this class")
    
    batch_id = str(uuid.uuid4())
    batch_doc = {
        "id": batch_id,
        "name": batch_data.name,
        "class_id": batch_data.class_id,
        "student_ids": batch_data.student_ids,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.class_batches.insert_one(batch_doc)
    
    # Update students with batch_id
    await db.users.update_many(
        {"id": {"$in": batch_data.student_ids}},
        {"$set": {"class_batch_id": batch_id}}
    )
    
    class_name = f"{cls['branch']} Y{cls['year']} {cls['division']}"
    
    return ClassBatchResponse(
        id=batch_id,
        name=batch_data.name,
        class_id=batch_data.class_id,
        class_name=class_name,
        student_count=len(batch_data.student_ids),
        students=[{"id": s["id"], "name": s["name"], "enrollment_no": s.get("enrollment_no", "")} for s in students],
        created_at=batch_doc["created_at"]
    )

@router.get("/class-batches")
async def get_class_batches(
    class_id: Optional[str] = None,
    branch: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD, UserRole.LECTURER]))
):
    """Get class batches"""
    query = {}
    if class_id:
        query["class_id"] = class_id
    
    batches = await db.class_batches.find(query, {"_id": 0}).to_list(100)
    
    result = []
    for batch in batches:
        cls = await db.classes.find_one({"id": batch["class_id"]}, {"_id": 0})
        
        if not cls:
            continue
        
        # Filter by branch for HOD
        if current_user["role"] == UserRole.HOD and cls["branch"] != current_user["department"]:
            continue
        
        if branch and cls["branch"] != branch:
            continue
        
        students = await db.users.find(
            {"id": {"$in": batch.get("student_ids", [])}},
            {"_id": 0, "password": 0}
        ).to_list(100)
        
        class_name = f"{cls['branch']} Y{cls['year']} {cls['division']}"
        
        result.append({
            "id": batch["id"],
            "name": batch["name"],
            "class_id": batch["class_id"],
            "class_name": class_name,
            "student_count": len(batch.get("student_ids", [])),
            "students": [{"id": s["id"], "name": s["name"], "enrollment_no": s.get("enrollment_no", "")} for s in students],
            "created_at": batch.get("created_at", "")
        })
    
    return result

@router.delete("/class-batches/{batch_id}")
async def delete_class_batch(
    batch_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Delete a class batch"""
    batch = await db.class_batches.find_one({"id": batch_id}, {"_id": 0})
    if not batch:
        raise HTTPException(status_code=404, detail="Class batch not found")
    
    # Remove batch from students
    await db.users.update_many(
        {"id": {"$in": batch.get("student_ids", [])}},
        {"$unset": {"class_batch_id": ""}}
    )
    
    await db.class_batches.delete_one({"id": batch_id})
    return {"message": "Class batch deleted"}

@router.get("/class-batches/available-students")
async def get_available_students_for_batch(
    class_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Get students not yet assigned to any batch in this class"""
    cls = await db.classes.find_one({"id": class_id}, {"_id": 0})
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")
    
    # Get all students in this class
    all_students = await db.users.find({
        "role": UserRole.STUDENT,
        "department": cls["branch"],
        "year": cls["year"],
        "division": cls["division"]
    }, {"_id": 0, "password": 0}).to_list(200)
    
    # Get already assigned student IDs
    batches = await db.class_batches.find({"class_id": class_id}, {"_id": 0, "student_ids": 1}).to_list(100)
    
    assigned_ids = set()
    for b in batches:
        assigned_ids.update(b.get("student_ids", []))
    
    available = [s for s in all_students if s["id"] not in assigned_ids]
    assigned = [s for s in all_students if s["id"] in assigned_ids]
    
    return {
        "available": [{"id": s["id"], "name": s["name"], "enrollment_no": s.get("enrollment_no", "")} for s in available],
        "assigned": [{"id": s["id"], "name": s["name"], "enrollment_no": s.get("enrollment_no", "")} for s in assigned],
        "total_students": len(all_students)
    }

@router.post("/class-batches/auto-create")
async def auto_create_class_batches(
    class_id: str,
    batch_size: int = 20,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Automatically create batches by dividing students evenly"""
    cls = await db.classes.find_one({"id": class_id}, {"_id": 0})
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")
    
    # Check if batches already exist
    existing = await db.class_batches.count_documents({"class_id": class_id})
    if existing > 0:
        raise HTTPException(status_code=400, detail="Batches already exist for this class. Delete them first to recreate.")
    
    # Get all students
    students = await db.users.find({
        "role": UserRole.STUDENT,
        "department": cls["branch"],
        "year": cls["year"],
        "division": cls["division"]
    }, {"_id": 0}).to_list(200)
    
    if not students:
        raise HTTPException(status_code=400, detail="No students found in this class")
    
    # Calculate number of batches needed
    import math
    num_batches = math.ceil(len(students) / batch_size)
    
    created_batches = []
    student_ids = [s["id"] for s in students]
    class_name = f"{cls['branch']} Y{cls['year']} {cls['division']}"
    
    for i in range(num_batches):
        start_idx = i * batch_size
        end_idx = min((i + 1) * batch_size, len(student_ids))
        batch_student_ids = student_ids[start_idx:end_idx]
        
        batch_id = str(uuid.uuid4())
        batch_name = f"Batch {chr(65 + i)}"  # A, B, C...
        
        batch_doc = {
            "id": batch_id,
            "name": batch_name,
            "class_id": class_id,
            "student_ids": batch_student_ids,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.class_batches.insert_one(batch_doc)
        
        # Update students
        await db.users.update_many(
            {"id": {"$in": batch_student_ids}},
            {"$set": {"class_batch_id": batch_id}}
        )
        
        created_batches.append({
            "id": batch_id,
            "name": batch_name,
            "student_count": len(batch_student_ids)
        })
    
    return {
        "message": f"Created {num_batches} batches for {class_name}",
        "batches": created_batches,
        "total_students": len(students)
    }

# ==================== REPORTS & DASHBOARD ====================

@router.get("/dashboard/stats")
async def get_dashboard_stats(current_user: dict = Depends(get_current_user)):
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    dept_filter = None
    if current_user["role"] == UserRole.HOD:
        dept_filter = current_user["department"]
    
    # Vertical scoping — only for Super Admin; others use dept_filter
    vertical_id = current_user.get("vertical_id") if current_user["role"] == UserRole.SUPER_ADMIN else None
    
    # Count students
    student_query = {"role": UserRole.STUDENT}
    if dept_filter:
        student_query["department"] = dept_filter
    if vertical_id:
        student_query["vertical_id"] = vertical_id
    total_students = await db.users.count_documents(student_query)
    
    # Count lecturers  
    lecturer_query = {"role": UserRole.LECTURER}
    if dept_filter:
        lecturer_query["department"] = dept_filter
    if vertical_id:
        lecturer_query["vertical_id"] = vertical_id
    total_lecturers = await db.users.count_documents(lecturer_query)
    
    # Count classes
    class_query = {}
    if dept_filter:
        class_query["branch"] = dept_filter
    if vertical_id:
        class_query["vertical_id"] = vertical_id
    total_classes = await db.classes.count_documents(class_query)
    
    # Today's attendance — student-based: a student counts present if present in ≥1 slot
    scoped_student_ids = await db.users.distinct("id", student_query)
    present_ids = await db.attendance.distinct("student_id", {"student_id": {"$in": scoped_student_ids}, "date": today, "status": "present"}) if scoped_student_ids else []
    present_attendance = len(present_ids)
    attendance_percentage = (present_attendance / total_students * 100) if total_students > 0 else 0
    
    # Branch-wise stats with real attendance calculation
    dept_query = {}
    if vertical_id:
        dept_query["vertical_id"] = vertical_id
    dept_docs = await db.departments.find(dept_query, {"_id": 0}).to_list(100)
    branches = [d["name"] for d in dept_docs] if dept_docs else []
    branch_stats = []
    
    for branch in branches:
        if dept_filter and branch != dept_filter:
            continue
        
        branch_students = await db.users.count_documents({
            "role": UserRole.STUDENT,
            "department": branch
        })
        
        # Student-based attendance for this branch
        branch_student_ids = await db.users.distinct("id", {"role": UserRole.STUDENT, "department": branch})
        branch_att_pct = 0
        if branch_student_ids:
            branch_present = len(await db.attendance.distinct("student_id", {"student_id": {"$in": branch_student_ids}, "date": today, "status": "present"}))
            branch_att_pct = round((branch_present / len(branch_student_ids) * 100) if branch_present > 0 else 0, 1)
        
        branch_stats.append({
            "name": branch,
            "students": branch_students,
            "attendance_percentage": branch_att_pct
        })
    
    return {
        "total_students": total_students,
        "total_lecturers": total_lecturers,
        "total_classes": total_classes,
        "today_attendance_percentage": round(attendance_percentage, 1),
        "branches": branch_stats
    }

@router.get("/reports/attendance")
async def get_attendance_report(
    report_type: str,  # daily, weekly, monthly
    branch: Optional[str] = None,
    year: Optional[int] = None,
    division: Optional[str] = None,
    date: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    today = datetime.now(timezone.utc)
    
    if report_type == "daily":
        target_date = date or today.strftime("%Y-%m-%d")
        from_date = target_date
        to_date = target_date
    elif report_type == "weekly":
        start_of_week = today - timedelta(days=today.weekday())
        from_date = start_of_week.strftime("%Y-%m-%d")
        to_date = today.strftime("%Y-%m-%d")
    else:  # monthly
        from_date = today.replace(day=1).strftime("%Y-%m-%d")
        to_date = today.strftime("%Y-%m-%d")
    
    # Build student query
    student_query = {"role": UserRole.STUDENT}
    if branch:
        student_query["department"] = branch
    elif current_user["role"] == UserRole.HOD:
        student_query["department"] = current_user["department"]
    if year:
        student_query["year"] = year
    if division:
        student_query["division"] = division
    
    students = await db.users.find(student_query, {"_id": 0}).to_list(1000)
    student_ids = [s["id"] for s in students]
    student_map = {s["id"]: s for s in students}
    
    if not student_ids:
        return {"report": [], "summary": {"total": 0, "present": 0, "absent": 0, "percentage": 0}}
    
    # Get attendance records
    attendance = await db.attendance.find({
        "student_id": {"$in": student_ids},
        "date": {"$gte": from_date, "$lte": to_date}
    }, {"_id": 0}).to_list(10000)
    
    # Calculate per-student attendance
    student_attendance = {}
    for att in attendance:
        sid = att["student_id"]
        if sid not in student_attendance:
            student_attendance[sid] = {"present": 0, "absent": 0, "total": 0}
        student_attendance[sid]["total"] += 1
        if att["status"] == "present":
            student_attendance[sid]["present"] += 1
        else:
            student_attendance[sid]["absent"] += 1
    
    report = []
    total_present = 0
    total_absent = 0
    
    students.sort(key=_roll_sort_key)
    for student in students:
        sid = student["id"]
        att_data = student_attendance.get(sid, {"present": 0, "absent": 0, "total": 0})
        percentage = (att_data["present"] / att_data["total"] * 100) if att_data["total"] > 0 else 0
        
        report.append({
            "student_id": sid,
            "student_name": student["name"],
            "roll_number": student.get("roll_number", ""),
            "enrollment_no": student.get("enrollment_no", ""),
            "branch": student.get("department", ""),
            "year": student.get("year", 0),
            "division": student.get("division", ""),
            "present": att_data["present"],
            "absent": att_data["absent"],
            "total": att_data["total"],
            "percentage": round(percentage, 1)
        })
        
        total_present += att_data["present"]
        total_absent += att_data["absent"]
    
    total = total_present + total_absent
    overall_percentage = (total_present / total * 100) if total > 0 else 0
    
    return {
        "report": report,
        "summary": {
            "total": total,
            "present": total_present,
            "absent": total_absent,
            "percentage": round(overall_percentage, 1)
        },
        "from_date": from_date,
        "to_date": to_date,
        "report_type": report_type
    }

@router.get("/student/attendance-summary")
async def get_student_attendance_summary(current_user: dict = Depends(get_current_user)):
    student_id = current_user["id"]
    if current_user["role"] == UserRole.PARENT:
        student_id = current_user.get("ward_id")
        if not student_id:
            return {"subjects": [], "overall_percentage": 0}
    elif current_user["role"] not in [UserRole.STUDENT, UserRole.PARENT]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Get all attendance for student
    attendance = await db.attendance.find({"student_id": student_id}, {"_id": 0}).to_list(1000)
    
    # Group by subject
    subject_stats = {}
    for att in attendance:
        sub_id = att["subject_id"]
        if sub_id not in subject_stats:
            subject_stats[sub_id] = {"present": 0, "absent": 0, "total": 0}
        subject_stats[sub_id]["total"] += 1
        if att["status"] == "present":
            subject_stats[sub_id]["present"] += 1
        else:
            subject_stats[sub_id]["absent"] += 1
    
    # Get subject names
    subjects = []
    total_present = 0
    total_classes = 0
    
    for sub_id, stats in subject_stats.items():
        subject = await db.subjects.find_one({"id": sub_id}, {"_id": 0})
        percentage = (stats["present"] / stats["total"] * 100) if stats["total"] > 0 else 0
        subjects.append({
            "subject_id": sub_id,
            "subject_name": subject["name"] if subject else "Unknown",
            "present": stats["present"],
            "absent": stats["absent"],
            "total": stats["total"],
            "percentage": round(percentage, 1)
        })
        total_present += stats["present"]
        total_classes += stats["total"]
    
    overall_percentage = (total_present / total_classes * 100) if total_classes > 0 else 0
    
    return {
        "subjects": subjects,
        "overall_percentage": round(overall_percentage, 1),
        "total_present": total_present,
        "total_classes": total_classes
    }

# ==================== LOW ATTENDANCE ALERTS ====================

@router.get("/alerts/low-attendance")
async def get_low_attendance_alerts(
    threshold: float = 75.0,
    current_user: dict = Depends(get_current_user)
):
    """Get students with attendance below threshold"""
    
    # Build query based on role
    student_query = {"role": UserRole.STUDENT}
    if current_user["role"] == UserRole.HOD:
        student_query["department"] = current_user["department"]
    elif current_user["role"] == UserRole.PARENT:
        # Parent sees only their ward
        if not current_user.get("ward_id"):
            return {"at_risk_students": [], "threshold": threshold}
        student_query["id"] = current_user["ward_id"]
    elif current_user["role"] not in [UserRole.PRINCIPAL, UserRole.HOD]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    students = await db.users.find(student_query, {"_id": 0, "password": 0}).to_list(500)
    
    at_risk_students = []
    for student in students:
        # Calculate attendance for this student
        attendance = await db.attendance.find({"student_id": student["id"]}, {"_id": 0}).to_list(1000)
        
        if not attendance:
            continue
        
        total = len(attendance)
        present = sum(1 for a in attendance if a["status"] == "present")
        percentage = (present / total * 100) if total > 0 else 0
        
        if percentage < threshold:
            at_risk_students.append({
                "id": student["id"],
                "name": student["name"],
                "email": student["email"],
                "roll_number": student.get("roll_number", ""),
                "enrollment_no": student.get("enrollment_no", ""),
                "department": student.get("department", ""),
                "year": student.get("year"),
                "division": student.get("division"),
                "attendance_percentage": round(percentage, 1),
                "total_classes": total,
                "present": present,
                "absent": total - present
            })
    
    # Sort by attendance percentage (lowest first)
    at_risk_students.sort(key=lambda x: x["attendance_percentage"])
    
    return {
        "at_risk_students": at_risk_students,
        "threshold": threshold,
        "total_at_risk": len(at_risk_students)
    }

# ==================== REPORT EXPORTS ====================

from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.enums import TA_CENTER, TA_LEFT
import xlsxwriter

@router.get("/reports/attendance/export")
async def export_attendance_report(
    format: str = "pdf",  # pdf or excel
    branch: Optional[str] = None,
    year: Optional[int] = None,
    division: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Export attendance report as PDF or Excel"""
    
    # Build student query
    student_query = {"role": UserRole.STUDENT}
    if current_user["role"] == UserRole.HOD:
        student_query["department"] = current_user["department"]
    elif branch:
        student_query["department"] = branch
    if year:
        student_query["year"] = year
    if division:
        student_query["division"] = division
    
    students = await db.users.find(student_query, {"_id": 0, "password": 0}).to_list(500)
    
    # Build attendance query
    att_query = {}
    if date_from:
        att_query["date"] = {"$gte": date_from}
    if date_to:
        if "date" in att_query:
            att_query["date"]["$lte"] = date_to
        else:
            att_query["date"] = {"$lte": date_to}
    
    # Calculate attendance for each student
    report_data = []
    for student in students:
        student_att_query = {**att_query, "student_id": student["id"]}
        attendance = await db.attendance.find(student_att_query, {"_id": 0}).to_list(1000)
        
        total = len(attendance)
        present = sum(1 for a in attendance if a["status"] == "present")
        absent = total - present
        percentage = (present / total * 100) if total > 0 else 0
        
        report_data.append({
            "enrollment_no": student.get("enrollment_no", "N/A"),
            "name": student["name"],
            "department": student.get("department", "N/A"),
            "year": student.get("year", "N/A"),
            "division": student.get("division", "N/A"),
            "total_classes": total,
            "present": present,
            "absent": absent,
            "percentage": round(percentage, 1)
        })
    
    # Sort by department, year, division, enrollment
    report_data.sort(key=lambda x: (x["department"], x["year"] or 0, x["division"], x["enrollment_no"]))
    
    if format == "excel":
        return await generate_excel_report(report_data, date_from, date_to)
    else:
        return await generate_pdf_report(report_data, date_from, date_to)

async def generate_pdf_report(data: list, date_from: str = None, date_to: str = None):
    """Generate PDF attendance report"""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), topMargin=0.5*inch, bottomMargin=0.5*inch)
    
    elements = []
    styles = getSampleStyleSheet()
    
    # Title
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        alignment=TA_CENTER,
        spaceAfter=20
    )
    elements.append(Paragraph("SGI Polytechnic - Attendance Report", title_style))
    
    # Date range
    if date_from or date_to:
        date_str = f"Period: {date_from or 'Start'} to {date_to or 'Present'}"
        elements.append(Paragraph(date_str, styles['Normal']))
    
    elements.append(Spacer(1, 20))
    
    # Table data
    table_data = [["Enrollment", "Name", "Department", "Year", "Div", "Total", "Present", "Absent", "%"]]
    for row in data:
        table_data.append([
            row["enrollment_no"],
            row["name"][:25],  # Truncate long names
            row["department"],
            str(row["year"]),
            row["division"],
            str(row["total_classes"]),
            str(row["present"]),
            str(row["absent"]),
            f"{row['percentage']}%"
        ])
    
    # Create table
    table = Table(table_data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.Color(0.66, 0.09, 0.09)),  # #A81818
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        # Highlight low attendance rows
        *[('BACKGROUND', (8, i+1), (8, i+1), colors.Color(1, 0.8, 0.8)) 
          for i, row in enumerate(data) if row['percentage'] < 75]
    ]))
    
    elements.append(table)
    
    # Summary
    elements.append(Spacer(1, 20))
    total_students = len(data)
    at_risk = sum(1 for d in data if d['percentage'] < 75)
    summary = f"Total Students: {total_students} | At Risk (<75%): {at_risk}"
    elements.append(Paragraph(summary, styles['Normal']))
    
    doc.build(elements)
    buffer.seek(0)
    
    from fastapi.responses import StreamingResponse
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=attendance_report.pdf"}
    )

async def generate_excel_report(data: list, date_from: str = None, date_to: str = None):
    """Generate Excel attendance report"""
    buffer = BytesIO()
    workbook = xlsxwriter.Workbook(buffer, {'in_memory': True})
    worksheet = workbook.add_worksheet("Attendance Report")
    
    # Formats
    header_format = workbook.add_format({
        'bold': True,
        'bg_color': '#A81818',
        'font_color': 'white',
        'align': 'center',
        'border': 1
    })
    cell_format = workbook.add_format({
        'align': 'center',
        'border': 1
    })
    low_att_format = workbook.add_format({
        'align': 'center',
        'border': 1,
        'bg_color': '#FFCCCC'
    })
    
    # Headers
    headers = ["Enrollment No", "Name", "Department", "Year", "Division", 
               "Total Classes", "Present", "Absent", "Attendance %"]
    for col, header in enumerate(headers):
        worksheet.write(0, col, header, header_format)
    
    # Data rows
    for row_num, row in enumerate(data, 1):
        fmt = low_att_format if row['percentage'] < 75 else cell_format
        worksheet.write(row_num, 0, row["enrollment_no"], fmt)
        worksheet.write(row_num, 1, row["name"], fmt)
        worksheet.write(row_num, 2, row["department"], fmt)
        worksheet.write(row_num, 3, row["year"] or "", fmt)
        worksheet.write(row_num, 4, row["division"], fmt)
        worksheet.write(row_num, 5, row["total_classes"], fmt)
        worksheet.write(row_num, 6, row["present"], fmt)
        worksheet.write(row_num, 7, row["absent"], fmt)
        worksheet.write(row_num, 8, f"{row['percentage']}%", fmt)
    
    # Adjust column widths
    worksheet.set_column(0, 0, 15)
    worksheet.set_column(1, 1, 25)
    worksheet.set_column(2, 2, 12)
    worksheet.set_column(3, 8, 10)
    
    workbook.close()
    buffer.seek(0)
    
    from fastapi.responses import StreamingResponse
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=attendance_report.xlsx"}
    )

# ==================== LECTURER REPORTS ====================

@router.get("/reports/lecturer/comprehensive")
async def get_lecturer_comprehensive_report(
    from_date: str,
    to_date: str,
    class_id: Optional[str] = None,
    subject_id: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.LECTURER, UserRole.HOD]))
):
    """Get comprehensive attendance report for lecturer with date range"""
    search_ids = await _get_lecturer_ids(current_user)
    
    # Get lecturer's timetable slots to determine which classes/subjects they teach
    tt_query = {"lecturer_id": {"$in": search_ids}}
    if current_user["role"] == UserRole.HOD:
        # HOD can see all classes in their department
        tt_query = {"branch": current_user["department"]}
    
    timetable_slots = await db.timetable.find(tt_query, {"_id": 0}).to_list(100)
    
    if not timetable_slots:
        return {
            "summary": {"total_classes": 0, "total_students": 0, "avg_attendance": 0},
            "class_wise": [],
            "subject_wise": [],
            "student_wise": [],
            "day_wise": [],
            "low_attendance_students": []
        }
    
    # Get unique classes and subjects
    class_set = set()
    subject_ids = set()
    for slot in timetable_slots:
        class_key = f"{slot['branch']}_{slot['year']}_{slot['division']}"
        class_set.add(class_key)
        subject_ids.add(slot["subject_id"])
    
    # Get attendance records in date range
    att_query = {
        "date": {"$gte": from_date, "$lte": to_date},
        "subject_id": {"$in": list(subject_ids)}
    }
    attendance_records = await db.attendance.find(att_query, {"_id": 0}).to_list(10000)
    
    # Get all students in lecturer's classes
    student_query = {"role": UserRole.STUDENT}
    if current_user["role"] == UserRole.LECTURER:
        # Get students from the classes lecturer teaches
        branches = set(s["branch"] for s in timetable_slots)
        years = set(s["year"] for s in timetable_slots)
        divisions = set(s["division"] for s in timetable_slots)
        student_query["department"] = {"$in": list(branches)}
        student_query["year"] = {"$in": list(years)}
        student_query["division"] = {"$in": list(divisions)}
    else:
        student_query["department"] = current_user["department"]
    
    students = await db.users.find(student_query, {"_id": 0, "password": 0}).to_list(500)
    student_map = {s["id"]: s for s in students}
    
    # Get subjects
    subjects = await db.subjects.find({"id": {"$in": list(subject_ids)}}, {"_id": 0}).to_list(50)
    subject_map = {s["id"]: s for s in subjects}
    
    # Calculate class-wise analysis
    class_wise = {}
    for class_key in class_set:
        parts = class_key.split("_")
        branch, year, division = parts[0], int(parts[1]), parts[2]
        
        class_students = [s for s in students if s["department"] == branch and s["year"] == year and s["division"] == division]
        class_student_ids = [s["id"] for s in class_students]
        
        class_att = [a for a in attendance_records if a["student_id"] in class_student_ids]
        present = sum(1 for a in class_att if a["status"] == "present")
        total = len(class_att)
        
        class_wise[class_key] = {
            "branch": branch,
            "year": year,
            "division": division,
            "total_students": len(class_students),
            "total_records": total,
            "present": present,
            "absent": total - present,
            "percentage": round((present / total * 100) if total > 0 else 0, 2)
        }
    
    # Calculate subject-wise analysis
    subject_wise = {}
    for subj_id in subject_ids:
        subj = subject_map.get(subj_id, {})
        subj_att = [a for a in attendance_records if a["subject_id"] == subj_id]
        present = sum(1 for a in subj_att if a["status"] == "present")
        total = len(subj_att)
        
        subject_wise[subj_id] = {
            "subject_id": subj_id,
            "subject_name": subj.get("name", "Unknown"),
            "subject_type": subj.get("subject_type", "theory"),
            "total_records": total,
            "present": present,
            "absent": total - present,
            "percentage": round((present / total * 100) if total > 0 else 0, 2)
        }
    
    # Calculate student-wise analysis
    student_wise = []
    low_attendance = []
    for student in students:
        student_att = [a for a in attendance_records if a["student_id"] == student["id"]]
        present = sum(1 for a in student_att if a["status"] == "present")
        total = len(student_att)
        percentage = round((present / total * 100) if total > 0 else 0, 2)
        
        student_data = {
            "student_id": student["id"],
            "name": student["name"],
            "enrollment_no": student.get("enrollment_no", ""),
            "roll_number": student.get("roll_number", ""),
            "branch": student["department"],
            "year": student["year"],
            "division": student["division"],
            "present": present,
            "absent": total - present,
            "total": total,
            "percentage": percentage
        }
        student_wise.append(student_data)
        
        if percentage < 75 and total > 0:
            low_attendance.append(student_data)
    
    # Sort student_wise by percentage
    student_wise.sort(key=lambda x: x["percentage"])
    low_attendance.sort(key=lambda x: x["percentage"])
    
    # Calculate day-wise analysis
    day_wise = {}
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    for att in attendance_records:
        try:
            att_date = datetime.strptime(att["date"], "%Y-%m-%d")
            day_name = days[att_date.weekday()] if att_date.weekday() < 6 else "Saturday"
            if day_name not in day_wise:
                day_wise[day_name] = {"present": 0, "absent": 0, "total": 0}
            day_wise[day_name]["total"] += 1
            if att["status"] == "present":
                day_wise[day_name]["present"] += 1
            else:
                day_wise[day_name]["absent"] += 1
        except:
            pass
    
    for day in day_wise:
        day_wise[day]["percentage"] = round(
            (day_wise[day]["present"] / day_wise[day]["total"] * 100) if day_wise[day]["total"] > 0 else 0, 2
        )
    
    # Summary
    total_present = sum(1 for a in attendance_records if a["status"] == "present")
    total_records = len(attendance_records)
    
    return {
        "summary": {
            "from_date": from_date,
            "to_date": to_date,
            "total_classes": len(class_set),
            "total_subjects": len(subject_ids),
            "total_students": len(students),
            "total_records": total_records,
            "total_present": total_present,
            "total_absent": total_records - total_present,
            "avg_attendance": round((total_present / total_records * 100) if total_records > 0 else 0, 2)
        },
        "class_wise": list(class_wise.values()),
        "subject_wise": list(subject_wise.values()),
        "student_wise": student_wise,
        "day_wise": [{"day": k, **v} for k, v in day_wise.items()],
        "low_attendance_students": low_attendance
    }

@router.get("/reports/lecturer/export")
async def export_lecturer_report(
    from_date: str,
    to_date: str,
    format: str = "pdf",
    view: str = "student",  # student, class, subject
    current_user: dict = Depends(check_role([UserRole.LECTURER, UserRole.HOD]))
):
    """Export lecturer's attendance report as PDF or Excel"""
    # Get comprehensive report data
    report = await get_lecturer_comprehensive_report(from_date, to_date, current_user=current_user)
    
    if format == "pdf":
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        elements = []
        styles = getSampleStyleSheet()
        
        # Title
        title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'], fontSize=16, alignment=TA_CENTER)
        elements.append(Paragraph(f"Attendance Report ({from_date} to {to_date})", title_style))
        elements.append(Spacer(1, 20))
        
        # Summary
        summary = report["summary"]
        summary_data = [
            ["Total Students", str(summary["total_students"])],
            ["Total Records", str(summary["total_records"])],
            ["Present", str(summary["total_present"])],
            ["Absent", str(summary["total_absent"])],
            ["Average Attendance", f"{summary['avg_attendance']}%"]
        ]
        summary_table = Table(summary_data, colWidths=[200, 100])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.lightgrey),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ]))
        elements.append(summary_table)
        elements.append(Spacer(1, 20))
        
        # Student-wise data
        if view == "student":
            elements.append(Paragraph("Student-wise Attendance", styles['Heading2']))
            elements.append(Spacer(1, 10))
            
            data = [["#", "Enrollment", "Name", "Present", "Absent", "Total", "%"]]
            for i, s in enumerate(report["student_wise"][:50], 1):
                data.append([str(i), s["enrollment_no"], s["name"][:20], str(s["present"]), 
                           str(s["absent"]), str(s["total"]), f"{s['percentage']}%"])
            
            table = Table(data, colWidths=[30, 80, 120, 50, 50, 50, 50])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#A81818')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ]))
            elements.append(table)
        
        doc.build(elements)
        buffer.seek(0)
        
        from fastapi.responses import StreamingResponse
        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=lecturer_report_{from_date}_to_{to_date}.pdf"}
        )
    
    else:  # Excel
        buffer = io.BytesIO()
        workbook = xlsxwriter.Workbook(buffer)
        
        # Summary sheet
        summary_ws = workbook.add_worksheet("Summary")
        bold = workbook.add_format({'bold': True, 'bg_color': '#A81818', 'font_color': 'white'})
        summary = report["summary"]
        
        summary_ws.write(0, 0, "Attendance Report Summary", bold)
        summary_ws.write(1, 0, "From Date")
        summary_ws.write(1, 1, from_date)
        summary_ws.write(2, 0, "To Date")
        summary_ws.write(2, 1, to_date)
        summary_ws.write(3, 0, "Total Students")
        summary_ws.write(3, 1, summary["total_students"])
        summary_ws.write(4, 0, "Average Attendance")
        summary_ws.write(4, 1, f"{summary['avg_attendance']}%")
        
        # Student-wise sheet
        student_ws = workbook.add_worksheet("Student-wise")
        headers = ["#", "Enrollment", "Name", "Branch", "Year", "Division", "Present", "Absent", "Total", "%"]
        for col, header in enumerate(headers):
            student_ws.write(0, col, header, bold)
        
        for row, s in enumerate(report["student_wise"], 1):
            student_ws.write(row, 0, row)
            student_ws.write(row, 1, s["enrollment_no"])
            student_ws.write(row, 2, s["name"])
            student_ws.write(row, 3, s["branch"])
            student_ws.write(row, 4, s["year"])
            student_ws.write(row, 5, s["division"])
            student_ws.write(row, 6, s["present"])
            student_ws.write(row, 7, s["absent"])
            student_ws.write(row, 8, s["total"])
            student_ws.write(row, 9, f"{s['percentage']}%")
        
        # Subject-wise sheet
        subject_ws = workbook.add_worksheet("Subject-wise")
        headers = ["Subject", "Type", "Total Records", "Present", "Absent", "%"]
        for col, header in enumerate(headers):
            subject_ws.write(0, col, header, bold)
        
        for row, s in enumerate(report["subject_wise"], 1):
            subject_ws.write(row, 0, s["subject_name"])
            subject_ws.write(row, 1, s["subject_type"])
            subject_ws.write(row, 2, s["total_records"])
            subject_ws.write(row, 3, s["present"])
            subject_ws.write(row, 4, s["absent"])
            subject_ws.write(row, 5, f"{s['percentage']}%")
        
        # Day-wise sheet
        day_ws = workbook.add_worksheet("Day-wise")
        headers = ["Day", "Present", "Absent", "Total", "%"]
        for col, header in enumerate(headers):
            day_ws.write(0, col, header, bold)
        
        for row, d in enumerate(report["day_wise"], 1):
            day_ws.write(row, 0, d["day"])
            day_ws.write(row, 1, d["present"])
            day_ws.write(row, 2, d["absent"])
            day_ws.write(row, 3, d["total"])
            day_ws.write(row, 4, f"{d['percentage']}%")
        
        workbook.close()
        buffer.seek(0)
        
        from fastapi.responses import StreamingResponse
        return StreamingResponse(
            buffer,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=lecturer_report_{from_date}_to_{to_date}.xlsx"}
        )

@router.get("/reports/monthly-attendance/export")
async def export_monthly_attendance_report(
    from_date: str,
    to_date: str,
    branch: str,
    year: int,
    division: str,
    export_format: str = "excel",
    current_user: dict = Depends(check_role([UserRole.HOD, UserRole.LECTURER, UserRole.SUPER_ADMIN, UserRole.PRINCIPAL]))
):
    """Generate monthly attendance report similar to college format - Excel/PDF"""
    import requests
    
    # Get all subjects for this class
    subjects = await db.subjects.find({
        "branch": branch,
        "year": year
    }, {"_id": 0}).to_list(50)
    
    # For lecturer, filter to only their subjects
    if current_user["role"] == UserRole.LECTURER:
        search_ids = await _get_lecturer_ids(current_user)
        tt_slots = await db.timetable.find({
            "lecturer_id": {"$in": search_ids},
            "branch": branch,
            "year": year,
            "division": division
        }, {"_id": 0}).to_list(100)
        allowed_subjects = set(s["subject_id"] for s in tt_slots)
        subjects = [s for s in subjects if s["id"] in allowed_subjects]
    
    subject_map = {s["id"]: s for s in subjects}
    theory_subjects = [s for s in subjects if s.get("subject_type") == "theory"]
    practical_subjects = [s for s in subjects if s.get("subject_type") == "practical"]
    
    # Get students
    students = await db.users.find({
        "role": UserRole.STUDENT,
        "department": branch,
        "year": year,
        "division": division
    }, {"_id": 0, "password": 0}).to_list(200)
    students.sort(key=_roll_sort_key)
    
    # Get attendance records
    subject_ids = [s["id"] for s in subjects]
    attendance_records = await db.attendance.find({
        "date": {"$gte": from_date, "$lte": to_date},
        "subject_id": {"$in": subject_ids}
    }, {"_id": 0}).to_list(50000)
    
    # Calculate total lectures per subject
    subject_lecture_counts = {}
    for subj in subjects:
        # Count unique date+slot combinations for this subject
        subj_records = [a for a in attendance_records if a.get("subject_id") == subj["id"]]
        unique_slots = set()
        for a in subj_records:
            unique_slots.add(f"{a['date']}_{a.get('slot_number', 0)}")
        # Total lectures = unique slots / number of students (approximately)
        if students:
            subject_lecture_counts[subj["id"]] = len(unique_slots) // max(1, len(set(a["student_id"] for a in subj_records if a.get("subject_id") == subj["id"]))) if subj_records else 0
            # Simpler: count distinct dates
            subject_lecture_counts[subj["id"]] = len(set(a["date"] for a in subj_records))
    
    # Build student attendance data
    student_data = []
    for student in students:
        student_att = [a for a in attendance_records if a["student_id"] == student["id"]]
        
        # Subject-wise breakdown
        subject_attendance = {}
        theory_present = theory_total = practical_present = practical_total = 0
        
        for subj in subjects:
            subj_att = [a for a in student_att if a.get("subject_id") == subj["id"]]
            present = sum(1 for a in subj_att if a.get("status") == "present")
            total = len(subj_att)
            percentage = round((present / total * 100) if total > 0 else 0, 1)
            
            subject_attendance[subj["id"]] = {
                "present": present,
                "total": total,
                "percentage": percentage
            }
            
            if subj.get("subject_type") == "theory":
                theory_present += present
                theory_total += total
            else:
                practical_present += present
                practical_total += total
        
        theory_pct = round((theory_present / theory_total * 100) if theory_total > 0 else 0, 1)
        practical_pct = round((practical_present / practical_total * 100) if practical_total > 0 else 0, 1)
        total_present = theory_present + practical_present
        total_all = theory_total + practical_total
        final_pct = round((total_present / total_all * 100) if total_all > 0 else 0, 1)
        
        student_data.append({
            "roll_number": student.get("roll_number", student.get("enrollment_no", "")),
            "name": student["name"],
            "subject_attendance": subject_attendance,
            "theory_present": theory_present,
            "theory_total": theory_total,
            "theory_percentage": theory_pct,
            "practical_present": practical_present,
            "practical_total": practical_total,
            "practical_percentage": practical_pct,
            "final_percentage": final_pct
        })
    
    # Identify defaulters (< 75%)
    defaulters = [s for s in student_data if s["final_percentage"] < 75]
    
    if export_format == "excel":
        buffer = io.BytesIO()
        workbook = xlsxwriter.Workbook(buffer)
        
        # Formats
        header_format = workbook.add_format({
            'bold': True, 'bg_color': '#A81818', 'font_color': 'white',
            'align': 'center', 'valign': 'vcenter', 'border': 1
        })
        title_format = workbook.add_format({
            'bold': True, 'font_size': 14, 'align': 'center'
        })
        cell_format = workbook.add_format({
            'align': 'center', 'valign': 'vcenter', 'border': 1
        })
        name_format = workbook.add_format({
            'align': 'left', 'valign': 'vcenter', 'border': 1
        })
        low_att_format = workbook.add_format({
            'align': 'center', 'valign': 'vcenter', 'border': 1,
            'bg_color': '#FFCCCC'
        })
        
        # Sheet 1: Monthly Attendance
        ws = workbook.add_worksheet("Monthly Attendance")
        
        # Header
        ws.merge_range(0, 0, 0, 10, "SANJAY GHODAWAT INSTITUTE, KOLHAPUR", title_format)
        ws.merge_range(1, 0, 1, 10, f"Department of {branch}", title_format)
        ws.merge_range(2, 0, 2, 10, f"Monthly Attendance Report - {branch} Year {year} Division {division}", title_format)
        ws.merge_range(3, 0, 3, 10, f"Period: {from_date} to {to_date}", title_format)
        
        # Column headers
        row = 5
        headers = ["Roll No", "Name"]
        
        # Add theory subjects
        for subj in theory_subjects:
            headers.append(subj["name"][:8])
        headers.append("Th. Avg %")
        
        # Add practical subjects
        for subj in practical_subjects:
            headers.append(subj["name"][:8])
        headers.append("Pr. Avg %")
        headers.append("Final %")
        
        for col, h in enumerate(headers):
            ws.write(row, col, h, header_format)
        
        # Lecture count row
        row += 1
        ws.write(row, 0, "Lectures", cell_format)
        ws.write(row, 1, "→", cell_format)
        col = 2
        for subj in theory_subjects:
            ws.write(row, col, subject_lecture_counts.get(subj["id"], "-"), cell_format)
            col += 1
        ws.write(row, col, "-", cell_format)
        col += 1
        for subj in practical_subjects:
            ws.write(row, col, subject_lecture_counts.get(subj["id"], "-"), cell_format)
            col += 1
        ws.write(row, col, "-", cell_format)
        ws.write(row, col + 1, "-", cell_format)
        
        # Student data
        for student in student_data:
            row += 1
            col = 0
            ws.write(row, col, student["roll_number"], cell_format)
            col += 1
            ws.write(row, col, student["name"], name_format)
            col += 1
            
            # Theory subjects
            for subj in theory_subjects:
                att = student["subject_attendance"].get(subj["id"], {})
                pct = att.get("percentage", 0)
                fmt = low_att_format if pct < 75 else cell_format
                ws.write(row, col, f"{pct}%", fmt)
                col += 1
            
            # Theory average
            fmt = low_att_format if student["theory_percentage"] < 75 else cell_format
            ws.write(row, col, f"{student['theory_percentage']}%", fmt)
            col += 1
            
            # Practical subjects
            for subj in practical_subjects:
                att = student["subject_attendance"].get(subj["id"], {})
                pct = att.get("percentage", 0)
                fmt = low_att_format if pct < 75 else cell_format
                ws.write(row, col, f"{pct}%", fmt)
                col += 1
            
            # Practical average
            fmt = low_att_format if student["practical_percentage"] < 75 else cell_format
            ws.write(row, col, f"{student['practical_percentage']}%", fmt)
            col += 1
            
            # Final percentage
            fmt = low_att_format if student["final_percentage"] < 75 else cell_format
            ws.write(row, col, f"{student['final_percentage']}%", fmt)
        
        # Adjust column widths
        ws.set_column(0, 0, 12)
        ws.set_column(1, 1, 25)
        ws.set_column(2, len(headers), 10)
        
        # Sheet 2: Defaulter List
        ws2 = workbook.add_worksheet("Defaulters")
        ws2.merge_range(0, 0, 0, 5, "List of Defaulter Students (< 75% Attendance)", title_format)
        ws2.merge_range(1, 0, 1, 5, f"{branch} Year {year} Division {division} | {from_date} to {to_date}", title_format)
        
        ws2.write(3, 0, "Roll No", header_format)
        ws2.write(3, 1, "Name", header_format)
        ws2.write(3, 2, "Theory %", header_format)
        ws2.write(3, 3, "Practical %", header_format)
        ws2.write(3, 4, "Final %", header_format)
        
        for i, d in enumerate(defaulters):
            ws2.write(4 + i, 0, d["roll_number"], cell_format)
            ws2.write(4 + i, 1, d["name"], name_format)
            ws2.write(4 + i, 2, f"{d['theory_percentage']}%", low_att_format)
            ws2.write(4 + i, 3, f"{d['practical_percentage']}%", low_att_format)
            ws2.write(4 + i, 4, f"{d['final_percentage']}%", low_att_format)
        
        ws2.set_column(0, 0, 12)
        ws2.set_column(1, 1, 25)
        ws2.set_column(2, 4, 12)
        
        # Signature row
        sig_row = row + 3
        ws.write(sig_row, 0, "Course Teacher", cell_format)
        ws.write(sig_row, len(headers) - 1, "HOD", cell_format)
        
        workbook.close()
        buffer.seek(0)
        
        return StreamingResponse(
            buffer,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=Monthly_Attendance_{branch}_Y{year}_{division}_{from_date}_to_{to_date}.xlsx"}
        )
    
    else:  # PDF
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
        from reportlab.lib.enums import TA_CENTER, TA_LEFT
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), topMargin=0.3*inch, bottomMargin=0.3*inch, leftMargin=0.3*inch, rightMargin=0.3*inch)
        
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=12, alignment=TA_CENTER)
        
        elements = []
        
        # Banner
        try:
            banner_url = "https://customer-assets.emergentagent.com/job_003c830a-30e2-4d0e-b873-09e491dfcf92/artifacts/r8eqkrpp_banner.jpg"
            banner_response = requests.get(banner_url, timeout=10)
            if banner_response.status_code == 200:
                banner_data = io.BytesIO(banner_response.content)
                banner = Image(banner_data, width=10*inch, height=1.2*inch)
                elements.append(banner)
        except:
            elements.append(Paragraph("SANJAY GHODAWAT INSTITUTE", title_style))
        
        elements.append(Paragraph(f"<b>Monthly Attendance Report</b>", title_style))
        elements.append(Paragraph(f"Department of {branch} | Year {year} | Division {division}", styles['Normal']))
        elements.append(Paragraph(f"Period: {from_date} to {to_date}", styles['Normal']))
        elements.append(Spacer(1, 10))
        
        # Build table
        headers = ["#", "Roll No", "Name"]
        for subj in theory_subjects[:6]:  # Limit subjects for PDF
            headers.append(subj["name"][:6])
        headers.extend(["Th.%", "Pr.%", "Final%"])
        
        table_data = [headers]
        
        for i, student in enumerate(student_data, 1):
            row = [str(i), student["roll_number"], student["name"][:15]]
            for subj in theory_subjects[:6]:
                att = student["subject_attendance"].get(subj["id"], {})
                row.append(f"{att.get('percentage', 0)}%")
            row.extend([
                f"{student['theory_percentage']}%",
                f"{student['practical_percentage']}%",
                f"{student['final_percentage']}%"
            ])
            table_data.append(row)
        
        col_widths = [25, 60, 100] + [45] * (len(headers) - 3)
        table = Table(table_data, colWidths=col_widths)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.Color(0.66, 0.1, 0.1)),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('ALIGN', (2, 1), (2, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 7),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 20))
        
        # Signature
        sig_table = Table([
            ["_______________________", "", "_______________________"],
            ["Course Teacher", "", "HOD"]
        ], colWidths=[3*inch, 4*inch, 3*inch])
        sig_table.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER')]))
        elements.append(sig_table)
        
        doc.build(elements)
        buffer.seek(0)
        
        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=Monthly_Attendance_{branch}_Y{year}_{division}.pdf"}
        )

# ==================== STUDENT/PARENT REPORTS ====================

@router.get("/reports/hod/detailed-analysis")
async def get_hod_detailed_attendance_analysis(
    from_date: str,
    to_date: str,
    current_user: dict = Depends(check_role([UserRole.HOD, UserRole.SUPER_ADMIN, UserRole.PRINCIPAL]))
):
    """Get detailed attendance analysis for HOD with class-wise, subject-wise breakdown"""
    department = current_user.get("department")
    
    if current_user["role"] in [UserRole.SUPER_ADMIN, UserRole.PRINCIPAL]:
        # Get all departments
        all_subjects = await db.subjects.find({}, {"_id": 0}).to_list(200)
    else:
        all_subjects = await db.subjects.find({"branch": department}, {"_id": 0}).to_list(100)
    
    subject_map = {s["id"]: s for s in all_subjects}
    subject_ids = list(subject_map.keys())
    
    # Get attendance records
    att_query = {
        "date": {"$gte": from_date, "$lte": to_date},
        "subject_id": {"$in": subject_ids}
    }
    attendance_records = await db.attendance.find(att_query, {"_id": 0}).to_list(50000)
    
    if not attendance_records:
        return {
            "summary": {"total_records": 0, "avg_attendance": 0},
            "class_wise": [],
            "subject_wise": [],
            "theory_vs_practical": {},
            "student_wise": []
        }
    
    # Get all students
    student_ids = list(set(a["student_id"] for a in attendance_records))
    students = await db.users.find({"id": {"$in": student_ids}}, {"_id": 0, "password": 0}).to_list(1000)
    student_map = {s["id"]: s for s in students}
    
    # === CLASS-WISE ANALYSIS ===
    class_analysis = {}
    for att in attendance_records:
        student = student_map.get(att["student_id"], {})
        class_key = f"{student.get('department', 'Unknown')}_Y{student.get('year', '?')}_Div{student.get('division', '?')}"
        
        if class_key not in class_analysis:
            class_analysis[class_key] = {
                "class_name": class_key.replace("_", " "),
                "branch": student.get("department"),
                "year": student.get("year"),
                "division": student.get("division"),
                "total": 0,
                "present": 0,
                "absent": 0,
                "theory_total": 0,
                "theory_present": 0,
                "practical_total": 0,
                "practical_present": 0
            }
        
        subj = subject_map.get(att.get("subject_id"), {})
        is_theory = subj.get("subject_type", "theory") == "theory"
        
        class_analysis[class_key]["total"] += 1
        if is_theory:
            class_analysis[class_key]["theory_total"] += 1
        else:
            class_analysis[class_key]["practical_total"] += 1
        
        if att.get("status") == "present":
            class_analysis[class_key]["present"] += 1
            if is_theory:
                class_analysis[class_key]["theory_present"] += 1
            else:
                class_analysis[class_key]["practical_present"] += 1
        else:
            class_analysis[class_key]["absent"] += 1
    
    # Calculate percentages for class-wise
    for key in class_analysis:
        ca = class_analysis[key]
        ca["percentage"] = round((ca["present"] / ca["total"] * 100) if ca["total"] > 0 else 0, 2)
        ca["theory_percentage"] = round((ca["theory_present"] / ca["theory_total"] * 100) if ca["theory_total"] > 0 else 0, 2)
        ca["practical_percentage"] = round((ca["practical_present"] / ca["practical_total"] * 100) if ca["practical_total"] > 0 else 0, 2)
    
    # === SUBJECT-WISE ANALYSIS ===
    subject_analysis = {}
    for att in attendance_records:
        subj_id = att.get("subject_id")
        subj = subject_map.get(subj_id, {})
        
        if subj_id not in subject_analysis:
            subject_analysis[subj_id] = {
                "subject_id": subj_id,
                "subject_name": subj.get("name", "Unknown"),
                "subject_type": subj.get("subject_type", "theory"),
                "total": 0,
                "present": 0,
                "absent": 0
            }
        
        subject_analysis[subj_id]["total"] += 1
        if att.get("status") == "present":
            subject_analysis[subj_id]["present"] += 1
        else:
            subject_analysis[subj_id]["absent"] += 1
    
    for key in subject_analysis:
        sa = subject_analysis[key]
        sa["percentage"] = round((sa["present"] / sa["total"] * 100) if sa["total"] > 0 else 0, 2)
    
    # === THEORY vs PRACTICAL OVERALL ===
    theory_total = sum(1 for a in attendance_records if subject_map.get(a.get("subject_id"), {}).get("subject_type") == "theory")
    theory_present = sum(1 for a in attendance_records if subject_map.get(a.get("subject_id"), {}).get("subject_type") == "theory" and a.get("status") == "present")
    practical_total = sum(1 for a in attendance_records if subject_map.get(a.get("subject_id"), {}).get("subject_type") == "practical")
    practical_present = sum(1 for a in attendance_records if subject_map.get(a.get("subject_id"), {}).get("subject_type") == "practical" and a.get("status") == "present")
    
    theory_vs_practical = {
        "theory": {
            "total": theory_total,
            "present": theory_present,
            "absent": theory_total - theory_present,
            "percentage": round((theory_present / theory_total * 100) if theory_total > 0 else 0, 2)
        },
        "practical": {
            "total": practical_total,
            "present": practical_present,
            "absent": practical_total - practical_present,
            "percentage": round((practical_present / practical_total * 100) if practical_total > 0 else 0, 2)
        }
    }
    
    # === STUDENT-WISE ANALYSIS ===
    student_analysis = {}
    for att in attendance_records:
        sid = att["student_id"]
        student = student_map.get(sid, {})
        subj = subject_map.get(att.get("subject_id"), {})
        is_theory = subj.get("subject_type", "theory") == "theory"
        
        if sid not in student_analysis:
            student_analysis[sid] = {
                "student_id": sid,
                "student_name": student.get("name", "Unknown"),
                "enrollment_no": student.get("enrollment_no", ""),
                "roll_number": student.get("roll_number", ""),
                "class": f"{student.get('department', '')} Y{student.get('year', '')} Div{student.get('division', '')}",
                "total": 0,
                "present": 0,
                "theory_total": 0,
                "theory_present": 0,
                "practical_total": 0,
                "practical_present": 0
            }
        
        student_analysis[sid]["total"] += 1
        if is_theory:
            student_analysis[sid]["theory_total"] += 1
        else:
            student_analysis[sid]["practical_total"] += 1
        
        if att.get("status") == "present":
            student_analysis[sid]["present"] += 1
            if is_theory:
                student_analysis[sid]["theory_present"] += 1
            else:
                student_analysis[sid]["practical_present"] += 1
    
    for key in student_analysis:
        sa = student_analysis[key]
        sa["percentage"] = round((sa["present"] / sa["total"] * 100) if sa["total"] > 0 else 0, 2)
        sa["theory_percentage"] = round((sa["theory_present"] / sa["theory_total"] * 100) if sa["theory_total"] > 0 else 0, 2)
        sa["practical_percentage"] = round((sa["practical_present"] / sa["practical_total"] * 100) if sa["practical_total"] > 0 else 0, 2)
    
    # Overall summary
    total_records = len(attendance_records)
    total_present = sum(1 for a in attendance_records if a.get("status") == "present")
    
    return {
        "summary": {
            "total_records": total_records,
            "total_present": total_present,
            "total_absent": total_records - total_present,
            "avg_attendance": round((total_present / total_records * 100) if total_records > 0 else 0, 2),
            "unique_students": len(student_analysis)
        },
        "class_wise": sorted(class_analysis.values(), key=lambda x: x["class_name"]),
        "subject_wise": sorted(subject_analysis.values(), key=lambda x: x["subject_name"]),
        "theory_vs_practical": theory_vs_practical,
        "student_wise": sorted(student_analysis.values(), key=lambda x: x["percentage"])
    }


@router.get("/reports/datewise-subject-attendance")
async def get_datewise_subject_attendance(
    from_date: str,
    to_date: str,
    branch: Optional[str] = None,
    year: Optional[int] = None,
    division: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.HOD, UserRole.SUPER_ADMIN, UserRole.PRINCIPAL, UserRole.LECTURER]))
):
    """Get date-wise attendance for each subject (theory and practical) for a class"""
    # Determine department
    if current_user["role"] == UserRole.HOD:
        branch = current_user.get("department")
    elif current_user["role"] == UserRole.LECTURER:
        # Lecturer sees only their assigned subjects
        pass

    # Get subjects
    subj_query = {}
    if branch:
        subj_query["branch"] = branch
    if year:
        subj_query["year"] = year
    subjects = await db.subjects.find(subj_query, {"_id": 0}).to_list(100)
    subject_map = {s["id"]: s for s in subjects}
    subject_ids = list(subject_map.keys())

    if not subject_ids:
        return {"dates": [], "subjects": [], "summary": {}}

    # For lecturer, filter to only their timetable subjects
    if current_user["role"] == UserRole.LECTURER:
        search_ids = await _get_lecturer_ids(current_user)
        tt_query = {"lecturer_id": {"$in": search_ids}}
        if branch:
            tt_query["branch"] = branch
        if year:
            tt_query["year"] = year
        if division:
            tt_query["division"] = division
        tt_slots = await db.timetable.find(tt_query, {"_id": 0}).to_list(100)
        allowed_subjects = set(s["subject_id"] for s in tt_slots)
        subject_ids = [sid for sid in subject_ids if sid in allowed_subjects]
        subjects = [s for s in subjects if s["id"] in allowed_subjects]
        subject_map = {s["id"]: s for s in subjects}

    # Get attendance records
    att_query = {
        "date": {"$gte": from_date, "$lte": to_date},
        "subject_id": {"$in": subject_ids}
    }
    if division:
        # Filter by student division
        div_students = await db.users.find(
            {"role": UserRole.STUDENT, "division": division, "department": branch, "year": year},
            {"_id": 0, "id": 1}
        ).to_list(500)
        div_student_ids = [s["id"] for s in div_students]
        if div_student_ids:
            att_query["student_id"] = {"$in": div_student_ids}
        else:
            return {"dates": [], "subjects": [], "summary": {}}

    attendance_records = await db.attendance.find(att_query, {"_id": 0}).to_list(50000)

    if not attendance_records:
        return {"dates": [], "subjects": [{"id": s["id"], "name": s["name"], "type": s.get("subject_type", "theory")} for s in subjects], "summary": {}}

    # Group by date -> subject
    date_subject_map = {}
    for att in attendance_records:
        d = att["date"]
        sid = att.get("subject_id")
        if d not in date_subject_map:
            date_subject_map[d] = {}
        if sid not in date_subject_map[d]:
            date_subject_map[d][sid] = {"present": 0, "absent": 0, "total": 0}
        date_subject_map[d][sid]["total"] += 1
        if att.get("status") == "present":
            date_subject_map[d][sid]["present"] += 1
        else:
            date_subject_map[d][sid]["absent"] += 1

    # Build result sorted by date
    dates_list = []
    for d in sorted(date_subject_map.keys()):
        subj_data = {}
        day_total = 0
        day_present = 0
        for sid, counts in date_subject_map[d].items():
            subj = subject_map.get(sid, {})
            pct = round((counts["present"] / counts["total"] * 100) if counts["total"] > 0 else 0, 1)
            subj_data[sid] = {
                "subject_id": sid,
                "subject_name": subj.get("name", "Unknown"),
                "subject_type": subj.get("subject_type", "theory"),
                "present": counts["present"],
                "absent": counts["absent"],
                "total": counts["total"],
                "percentage": pct
            }
            day_total += counts["total"]
            day_present += counts["present"]

        dates_list.append({
            "date": d,
            "subjects": list(subj_data.values()),
            "day_total": day_total,
            "day_present": day_present,
            "day_percentage": round((day_present / day_total * 100) if day_total > 0 else 0, 1)
        })

    # Subject list for headers
    subj_list = [{"id": s["id"], "name": s["name"], "type": s.get("subject_type", "theory")} for s in subjects]
    subj_list.sort(key=lambda x: (0 if x["type"] == "theory" else 1, x["name"]))

    # Summary
    total_all = sum(d["day_total"] for d in dates_list)
    present_all = sum(d["day_present"] for d in dates_list)

    return {
        "dates": dates_list,
        "subjects": subj_list,
        "summary": {
            "total_dates": len(dates_list),
            "total_records": total_all,
            "total_present": present_all,
            "total_absent": total_all - present_all,
            "overall_percentage": round((present_all / total_all * 100) if total_all > 0 else 0, 1)
        }
    }



@router.get("/reports/student/comprehensive")
async def get_student_comprehensive_report(
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.STUDENT, UserRole.PARENT]))
):
    """Get comprehensive attendance report for student (self) or parent (ward)"""
    # Determine student_id
    if current_user["role"] == UserRole.PARENT:
        student_id = current_user.get("ward_id")
        if not student_id:
            raise HTTPException(status_code=400, detail="No ward linked to this parent account")
    else:
        student_id = current_user["id"]
    
    # Default date range (last 30 days)
    if not from_date:
        from_date = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%d")
    if not to_date:
        to_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    # Get student info
    student = await db.users.find_one({"id": student_id}, {"_id": 0, "password": 0})
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    # Get attendance records
    att_query = {
        "student_id": student_id,
        "date": {"$gte": from_date, "$lte": to_date}
    }
    attendance_records = await db.attendance.find(att_query, {"_id": 0}).to_list(1000)
    
    # Get subjects
    subject_ids = list(set(a.get("subject_id") for a in attendance_records if a.get("subject_id")))
    subjects = await db.subjects.find({"id": {"$in": subject_ids}}, {"_id": 0}).to_list(50)
    subject_map = {s["id"]: s for s in subjects}
    
    # Calculate subject-wise analysis
    subject_wise = {}
    for att in attendance_records:
        subj_id = att.get("subject_id")
        if subj_id not in subject_wise:
            subj = subject_map.get(subj_id, {})
            subject_wise[subj_id] = {
                "subject_id": subj_id,
                "subject_name": subj.get("name", "Unknown"),
                "subject_type": subj.get("subject_type", "theory"),
                "present": 0,
                "absent": 0,
                "total": 0
            }
        subject_wise[subj_id]["total"] += 1
        if att["status"] == "present":
            subject_wise[subj_id]["present"] += 1
        else:
            subject_wise[subj_id]["absent"] += 1
    
    for subj in subject_wise.values():
        subj["percentage"] = round((subj["present"] / subj["total"] * 100) if subj["total"] > 0 else 0, 2)
    
    # Calculate date-wise analysis
    date_wise = {}
    for att in attendance_records:
        date = att["date"]
        if date not in date_wise:
            date_wise[date] = {"date": date, "present": 0, "absent": 0, "total": 0}
        date_wise[date]["total"] += 1
        if att["status"] == "present":
            date_wise[date]["present"] += 1
        else:
            date_wise[date]["absent"] += 1
    
    # Calculate day-wise pattern
    day_pattern = {i: {"present": 0, "absent": 0, "total": 0} for i in range(6)}
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    for att in attendance_records:
        try:
            att_date = datetime.strptime(att["date"], "%Y-%m-%d")
            day_idx = att_date.weekday()
            if day_idx < 6:
                day_pattern[day_idx]["total"] += 1
                if att["status"] == "present":
                    day_pattern[day_idx]["present"] += 1
                else:
                    day_pattern[day_idx]["absent"] += 1
        except:
            pass
    
    day_wise = []
    for idx, data in day_pattern.items():
        if data["total"] > 0:
            day_wise.append({
                "day": days[idx],
                "present": data["present"],
                "absent": data["absent"],
                "total": data["total"],
                "percentage": round((data["present"] / data["total"] * 100), 2)
            })
    
    # Summary
    total_present = sum(1 for a in attendance_records if a["status"] == "present")
    total_records = len(attendance_records)
    
    return {
        "student": {
            "id": student["id"],
            "name": student["name"],
            "enrollment_no": student.get("enrollment_no", ""),
            "branch": student["department"],
            "year": student["year"],
            "division": student["division"]
        },
        "summary": {
            "from_date": from_date,
            "to_date": to_date,
            "total_classes": total_records,
            "present": total_present,
            "absent": total_records - total_present,
            "percentage": round((total_present / total_records * 100) if total_records > 0 else 0, 2)
        },
        "subject_wise": list(subject_wise.values()),
        "date_wise": sorted(date_wise.values(), key=lambda x: x["date"]),
        "day_pattern": day_wise
    }

@router.get("/reports/student/export")
async def export_student_report(
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    format: str = "pdf",
    current_user: dict = Depends(check_role([UserRole.STUDENT, UserRole.PARENT]))
):
    """Export student attendance report as PDF or Excel"""
    report = await get_student_comprehensive_report(from_date, to_date, current_user=current_user)
    
    student = report["student"]
    summary = report["summary"]
    
    if format == "pdf":
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        elements = []
        styles = getSampleStyleSheet()
        
        # Title
        title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'], fontSize=16, alignment=TA_CENTER)
        elements.append(Paragraph("Student Attendance Report", title_style))
        elements.append(Spacer(1, 10))
        
        # Student Info
        info_style = ParagraphStyle('Info', parent=styles['Normal'], fontSize=10)
        elements.append(Paragraph(f"Name: {student['name']}", info_style))
        elements.append(Paragraph(f"Enrollment: {student['enrollment_no']}", info_style))
        elements.append(Paragraph(f"Class: {student['branch']} Year {student['year']} Div {student['division']}", info_style))
        elements.append(Paragraph(f"Report Period: {summary['from_date']} to {summary['to_date']}", info_style))
        elements.append(Spacer(1, 20))
        
        # Summary
        elements.append(Paragraph("Overall Summary", styles['Heading2']))
        summary_data = [
            ["Total Classes", str(summary["total_classes"])],
            ["Present", str(summary["present"])],
            ["Absent", str(summary["absent"])],
            ["Attendance %", f"{summary['percentage']}%"]
        ]
        summary_table = Table(summary_data, colWidths=[150, 100])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        elements.append(summary_table)
        elements.append(Spacer(1, 20))
        
        # Subject-wise
        elements.append(Paragraph("Subject-wise Attendance", styles['Heading2']))
        subj_data = [["Subject", "Type", "Present", "Absent", "Total", "%"]]
        for s in report["subject_wise"]:
            subj_data.append([s["subject_name"][:25], s["subject_type"], str(s["present"]), 
                            str(s["absent"]), str(s["total"]), f"{s['percentage']}%"])
        
        subj_table = Table(subj_data, colWidths=[150, 60, 50, 50, 50, 50])
        subj_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#A81818')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (2, 0), (-1, -1), 'CENTER'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        elements.append(subj_table)
        
        doc.build(elements)
        buffer.seek(0)
        
        from fastapi.responses import StreamingResponse
        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=student_report_{student['enrollment_no']}.pdf"}
        )
    
    else:  # Excel
        buffer = io.BytesIO()
        workbook = xlsxwriter.Workbook(buffer)
        bold = workbook.add_format({'bold': True, 'bg_color': '#A81818', 'font_color': 'white'})
        
        # Summary sheet
        ws = workbook.add_worksheet("Report")
        ws.write(0, 0, "Student Attendance Report", bold)
        ws.write(1, 0, "Name")
        ws.write(1, 1, student["name"])
        ws.write(2, 0, "Enrollment")
        ws.write(2, 1, student["enrollment_no"])
        ws.write(3, 0, "Class")
        ws.write(3, 1, f"{student['branch']} Y{student['year']} Div {student['division']}")
        ws.write(4, 0, "Period")
        ws.write(4, 1, f"{summary['from_date']} to {summary['to_date']}")
        ws.write(5, 0, "Overall Attendance")
        ws.write(5, 1, f"{summary['percentage']}%")
        
        # Subject-wise
        ws.write(7, 0, "Subject-wise Attendance", bold)
        headers = ["Subject", "Type", "Present", "Absent", "Total", "%"]
        for col, h in enumerate(headers):
            ws.write(8, col, h, bold)
        
        for row, s in enumerate(report["subject_wise"], 9):
            ws.write(row, 0, s["subject_name"])
            ws.write(row, 1, s["subject_type"])
            ws.write(row, 2, s["present"])
            ws.write(row, 3, s["absent"])
            ws.write(row, 4, s["total"])
            ws.write(row, 5, f"{s['percentage']}%")
        
        workbook.close()
        buffer.seek(0)
        
        from fastapi.responses import StreamingResponse
        return StreamingResponse(
            buffer,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=student_report_{student['enrollment_no']}.xlsx"}
        )

# ==================== GRANULAR REPORTS ====================

@router.get("/reports/granular/date-wise")
async def get_granular_date_wise_report(
    from_date: str,
    to_date: str,
    student_id: Optional[str] = None,
    subject_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Get detailed date-wise attendance records with individual slot details"""
    # Build query based on user role
    att_query = {"date": {"$gte": from_date, "$lte": to_date}}
    
    if current_user["role"] == UserRole.STUDENT:
        att_query["student_id"] = current_user["id"]
    elif current_user["role"] == UserRole.PARENT:
        ward_id = current_user.get("ward_id")
        if not ward_id:
            raise HTTPException(status_code=400, detail="No ward linked")
        att_query["student_id"] = ward_id
    elif current_user["role"] == UserRole.LECTURER:
        # Get subjects this lecturer teaches (including linked accounts for HOD-as-lecturer)
        search_ids = await _get_lecturer_ids(current_user)
        tt_slots = await db.timetable.find({"lecturer_id": {"$in": search_ids}}, {"_id": 0}).to_list(100)
        subject_ids = list(set(s["subject_id"] for s in tt_slots))
        att_query["subject_id"] = {"$in": subject_ids}
        if student_id:
            att_query["student_id"] = student_id
    elif current_user["role"] == UserRole.HOD:
        # Get all subjects in department
        dept_subjects = await db.subjects.find({"branch": current_user["department"]}, {"_id": 0}).to_list(100)
        subject_ids = [s["id"] for s in dept_subjects]
        att_query["subject_id"] = {"$in": subject_ids}
        if student_id:
            att_query["student_id"] = student_id
    elif current_user["role"] in [UserRole.SUPER_ADMIN, UserRole.PRINCIPAL]:
        if student_id:
            att_query["student_id"] = student_id
    
    if subject_id:
        att_query["subject_id"] = subject_id
    
    # Fetch attendance records
    records = await db.attendance.find(att_query, {"_id": 0}).to_list(5000)
    
    # Get unique subject IDs and student IDs
    subject_ids = list(set(r.get("subject_id") for r in records if r.get("subject_id")))
    student_ids = list(set(r.get("student_id") for r in records if r.get("student_id")))
    
    # Fetch subjects and students
    subjects = await db.subjects.find({"id": {"$in": subject_ids}}, {"_id": 0}).to_list(100)
    subject_map = {s["id"]: s for s in subjects}
    
    students = await db.users.find({"id": {"$in": student_ids}}, {"_id": 0, "password": 0}).to_list(500)
    student_map = {s["id"]: s for s in students}
    
    # Organize by date
    date_records = {}
    for rec in records:
        date = rec["date"]
        if date not in date_records:
            date_records[date] = {
                "date": date,
                "total": 0,
                "present": 0,
                "absent": 0,
                "records": []
            }
        
        subj = subject_map.get(rec.get("subject_id"), {})
        stud = student_map.get(rec.get("student_id"), {})
        
        date_records[date]["records"].append({
            "student_id": rec.get("student_id"),
            "student_name": stud.get("name", "Unknown"),
            "enrollment_no": stud.get("enrollment_no", ""),
            "roll_number": stud.get("roll_number", ""),
            "subject_id": rec.get("subject_id"),
            "subject_name": subj.get("name", "Unknown"),
            "subject_type": subj.get("subject_type", "theory"),
            "slot_number": rec.get("slot_number"),
            "status": rec.get("status"),
            "batch": rec.get("batch"),
            "marked_at": rec.get("marked_at", ""),
            "marked_by": rec.get("marked_by", "")
        })
        
        date_records[date]["total"] += 1
        if rec.get("status") == "present":
            date_records[date]["present"] += 1
        else:
            date_records[date]["absent"] += 1
    
    # Sort records within each date by roll number numerically
    for date in date_records:
        date_records[date]["records"].sort(key=lambda x: (
            (0, int(x.get("roll_number") or 0)) if (x.get("roll_number") or "").isdigit() else (1, x.get("student_name", "")),
            x["slot_number"] or 0
        ))
        total = date_records[date]["total"]
        present = date_records[date]["present"]
        date_records[date]["percentage"] = round((present / total * 100) if total > 0 else 0, 2)
    
    return {
        "date_records": sorted(date_records.values(), key=lambda x: x["date"], reverse=True)
    }

@router.get("/reports/granular/student-details/{student_id}")
async def get_student_detailed_report(
    student_id: str,
    from_date: str,
    to_date: str,
    current_user: dict = Depends(get_current_user)
):
    """Get detailed attendance report for a specific student"""
    # Permission check
    if current_user["role"] == UserRole.STUDENT:
        if current_user["id"] != student_id:
            raise HTTPException(status_code=403, detail="Cannot view other student's details")
    elif current_user["role"] == UserRole.PARENT:
        if current_user.get("ward_id") != student_id:
            raise HTTPException(status_code=403, detail="Cannot view other student's details")
    
    # Get student info
    student = await db.users.find_one({"id": student_id}, {"_id": 0, "password": 0})
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    # Get attendance records
    att_query = {
        "student_id": student_id,
        "date": {"$gte": from_date, "$lte": to_date}
    }
    records = await db.attendance.find(att_query, {"_id": 0}).to_list(2000)
    
    # Get subjects
    subject_ids = list(set(r.get("subject_id") for r in records if r.get("subject_id")))
    subjects = await db.subjects.find({"id": {"$in": subject_ids}}, {"_id": 0}).to_list(50)
    subject_map = {s["id"]: s for s in subjects}
    
    # Organize by subject then by date
    subject_records = {}
    for rec in records:
        subj_id = rec.get("subject_id")
        if subj_id not in subject_records:
            subj = subject_map.get(subj_id, {})
            subject_records[subj_id] = {
                "subject_id": subj_id,
                "subject_name": subj.get("name", "Unknown"),
                "subject_type": subj.get("subject_type", "theory"),
                "present": 0,
                "absent": 0,
                "total": 0,
                "records": []
            }
        
        subject_records[subj_id]["total"] += 1
        if rec.get("status") == "present":
            subject_records[subj_id]["present"] += 1
        else:
            subject_records[subj_id]["absent"] += 1
        
        subject_records[subj_id]["records"].append({
            "date": rec["date"],
            "slot_number": rec.get("slot_number"),
            "status": rec.get("status"),
            "batch": rec.get("batch"),
            "marked_at": rec.get("marked_at", "")
        })
    
    # Calculate percentage and sort records
    for subj_id in subject_records:
        sr = subject_records[subj_id]
        sr["percentage"] = round((sr["present"] / sr["total"] * 100) if sr["total"] > 0 else 0, 2)
        sr["records"].sort(key=lambda x: x["date"], reverse=True)
    
    # Summary
    total_present = sum(1 for r in records if r.get("status") == "present")
    total_records = len(records)
    
    return {
        "student": {
            "id": student["id"],
            "name": student["name"],
            "enrollment_no": student.get("enrollment_no", ""),
            "roll_number": student.get("roll_number", ""),
            "branch": student.get("department"),
            "year": student.get("year"),
            "division": student.get("division"),
            "batch": student.get("batch")
        },
        "summary": {
            "from_date": from_date,
            "to_date": to_date,
            "total": total_records,
            "present": total_present,
            "absent": total_records - total_present,
            "percentage": round((total_present / total_records * 100) if total_records > 0 else 0, 2)
        },
        "subject_records": sorted(subject_records.values(), key=lambda x: x["subject_name"])
    }

@router.get("/timetable/lecturer-personal")
async def get_lecturer_personal_timetable(
    current_user: dict = Depends(check_role([UserRole.LECTURER]))
):
    """Get personalized timetable for lecturer showing only their assigned slots"""
    # Collect all possible IDs for this person (HOD may have a separate lecturer account)
    search_ids = await _get_lecturer_ids(current_user)
    
    # Get all timetable slots for this lecturer (including linked accounts)
    slots = await db.timetable.find({"lecturer_id": {"$in": search_ids}}, {"_id": 0}).to_list(100)
    
    if not slots:
        return {"slots": [], "classes_taught": [], "is_locked": False}
    
    # Get unique classes this lecturer teaches
    classes_set = set()
    for slot in slots:
        classes_set.add(f"{slot['branch']}_{slot['year']}_{slot['division']}")
    
    # Check lock status for each class
    lock_statuses = {}
    all_locked = True
    for class_key in classes_set:
        parts = class_key.split("_")
        branch, year, division = parts[0], int(parts[1]), parts[2]
        lock_doc = await db.timetable_locks.find_one({
            "branch": branch,
            "year": year,
            "division": division
        }, {"_id": 0})
        is_locked = lock_doc.get("is_locked", False) if lock_doc else False
        lock_statuses[class_key] = is_locked
        if not is_locked:
            all_locked = False
    
    # Enrich slots with subject and timing info
    result_slots = []
    for slot in slots:
        subject = await db.subjects.find_one({"id": slot["subject_id"]}, {"_id": 0})
        
        # Get timing
        slot_timings = {
            1: ("10:15", "11:15"), 2: ("11:15", "12:15"),
            3: ("13:00", "14:00"), 4: ("14:00", "15:00"),
            5: ("15:15", "16:15"), 6: ("16:15", "17:15")
        }
        start_time, end_time = slot_timings.get(slot["slot_number"], ("", ""))
        
        class_key = f"{slot['branch']}_{slot['year']}_{slot['division']}"
        
        result_slots.append({
            "id": slot.get("id"),
            "branch": slot["branch"],
            "year": slot["year"],
            "division": slot["division"],
            "day_of_week": slot["day_of_week"],
            "slot_number": slot["slot_number"],
            "subject_id": slot["subject_id"],
            "subject_name": subject["name"] if subject else "Unknown",
            "subject_type": subject["subject_type"] if subject else "theory",
            "room": slot.get("room"),
            "batch": slot.get("batch"),
            "start_time": start_time,
            "end_time": end_time,
            "is_class_locked": lock_statuses.get(class_key, False)
        })
    
    # Get unique classes with lock status
    classes_taught = []
    for class_key in classes_set:
        parts = class_key.split("_")
        classes_taught.append({
            "branch": parts[0],
            "year": int(parts[1]),
            "division": parts[2],
            "is_locked": lock_statuses.get(class_key, False)
        })
    
    return {
        "slots": result_slots,
        "classes_taught": classes_taught,
        "is_all_locked": all_locked
    }

# ==================== DAY-WISE ATTENDANCE REGISTER ====================

@router.get("/reports/daywise-register")
async def get_daywise_register(
    subject_id: str,
    from_date: str,
    to_date: str,
    branch: Optional[str] = None,
    year: Optional[int] = None,
    division: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.INSTITUTE_ADMIN, UserRole.PRINCIPAL, UserRole.HOD, UserRole.LECTURER]))
):
    """Day-wise attendance register: students as rows, dates as columns, P/A cells"""
    # Role-based access
    if current_user["role"] == UserRole.HOD:
        branch = branch or current_user.get("department")
    elif current_user["role"] == UserRole.LECTURER:
        # Verify lecturer teaches this subject
        search_ids = await _get_lecturer_ids(current_user)
        tt_slots = await db.timetable.find({"lecturer_id": {"$in": search_ids}, "subject_id": subject_id}, {"_id": 0}).to_list(10)
        if not tt_slots:
            raise HTTPException(status_code=403, detail="You do not teach this subject")
        if not branch:
            branch = tt_slots[0].get("branch")
        if not year:
            year = tt_slots[0].get("year")
        if not division:
            division = tt_slots[0].get("division")

    # Get subject info
    subject = await db.subjects.find_one({"id": subject_id}, {"_id": 0})
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")

    # Default to the subject's own class so only relevant students appear
    if not branch:
        branch = subject.get("branch")
    if not year:
        year = subject.get("year")

    # Get students for this class
    stu_query = {"role": UserRole.STUDENT}
    if branch:
        stu_query["department"] = branch
    if year:
        stu_query["year"] = year
    if division:
        stu_query["division"] = division
    students = await db.users.find(stu_query, {"_id": 0, "password": 0}).to_list(500)
    students.sort(key=_roll_sort_key)
    student_ids = [s["id"] for s in students]

    if not student_ids:
        return {"subject": {"id": subject["id"], "name": subject["name"], "type": subject.get("subject_type", "theory")}, "students": [], "dates": [], "grid": [], "summary": {}}

    # Get attendance records for this subject in date range
    att_records = await db.attendance.find({
        "subject_id": subject_id,
        "student_id": {"$in": student_ids},
        "date": {"$gte": from_date, "$lte": to_date}
    }, {"_id": 0}).to_list(50000)

    # Build lookup: (student_id, date) -> status
    att_lookup = {}
    all_dates = set()
    for rec in att_records:
        key = (rec["student_id"], rec["date"])
        att_lookup[key] = rec.get("status", "absent")
        all_dates.add(rec["date"])

    # Sort dates chronologically
    dates_sorted = sorted(all_dates)

    # Build grid rows
    grid = []
    for stu in students:
        sid = stu["id"]
        row = {
            "student_id": sid,
            "roll_number": stu.get("roll_number", ""),
            "name": stu.get("name", ""),
            "enrollment_no": stu.get("enrollment_no", ""),
            "attendance": {},
            "present": 0,
            "absent": 0,
            "total": 0,
            "percentage": 0,
        }
        present_count = 0
        total_count = 0
        for d in dates_sorted:
            status = att_lookup.get((sid, d))
            if status:
                row["attendance"][d] = "P" if status == "present" else "A"
                total_count += 1
                if status == "present":
                    present_count += 1
            else:
                row["attendance"][d] = ""
        row["present"] = present_count
        row["absent"] = total_count - present_count
        row["total"] = total_count
        row["percentage"] = round(present_count / total_count * 100, 1) if total_count > 0 else 0
        grid.append(row)

    total_present = sum(r["present"] for r in grid)
    total_records = sum(r["total"] for r in grid)
    avg_pct = round(total_present / total_records * 100, 1) if total_records > 0 else 0

    return {
        "subject": {"id": subject["id"], "name": subject["name"], "type": subject.get("subject_type", "theory")},
        "students": [{"id": s["id"], "name": s.get("name"), "roll_number": s.get("roll_number"), "enrollment_no": s.get("enrollment_no")} for s in students],
        "dates": dates_sorted,
        "grid": grid,
        "filters": {"branch": branch, "year": year, "division": division},
        "summary": {"total_students": len(students), "total_dates": len(dates_sorted), "avg_attendance": avg_pct, "total_present": total_present, "total_records": total_records},
    }


@router.get("/reports/daywise-register/export")
async def export_daywise_register(
    subject_id: str,
    from_date: str,
    to_date: str,
    branch: Optional[str] = None,
    year: Optional[int] = None,
    division: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.INSTITUTE_ADMIN, UserRole.PRINCIPAL, UserRole.HOD, UserRole.LECTURER]))
):
    """Export day-wise register as Excel"""
    # Reuse the data endpoint
    data = await get_daywise_register(subject_id, from_date, to_date, branch, year, division, current_user)

    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

    wb = Workbook()
    ws = wb.active
    ws.title = "Attendance Register"

    subj = data["subject"]
    dates = data["dates"]
    grid = data["grid"]
    filters = data.get("filters", {})
    summary = data.get("summary", {})

    # Title
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=4 + len(dates) + 1)
    title_cell = ws.cell(row=1, column=1, value=f"Day-wise Attendance Register — {subj['name']} ({subj.get('type', 'theory').title()})")
    title_cell.font = Font(bold=True, size=14)
    title_cell.alignment = Alignment(horizontal="center")

    # Info row
    info = f"Branch: {filters.get('branch', 'All')} | Year: {filters.get('year', 'All')} | Division: {filters.get('division', 'All')} | Period: {from_date} to {to_date}"
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=4 + len(dates) + 1)
    ws.cell(row=2, column=1, value=info).font = Font(size=10, color="666666")

    # Summary row
    summ_text = f"Students: {summary.get('total_students', 0)} | Dates: {summary.get('total_dates', 0)} | Avg Attendance: {summary.get('avg_attendance', 0)}%"
    ws.merge_cells(start_row=3, start_column=1, end_row=3, end_column=4 + len(dates) + 1)
    ws.cell(row=3, column=1, value=summ_text).font = Font(size=10, bold=True)

    # Header row
    header_row = 5
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin')
    )
    header_fill = PatternFill(start_color="A81818", end_color="A81818", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=9)

    headers = ["Roll No", "PRN", "Student Name"] + [d[5:] for d in dates] + ["Present", "Absent", "Total", "%"]
    for col_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=header_row, column=col_idx, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border

    # Data rows
    green_fill = PatternFill(start_color="D5F5E3", end_color="D5F5E3", fill_type="solid")
    red_fill = PatternFill(start_color="FADBD8", end_color="FADBD8", fill_type="solid")

    for row_idx, row_data in enumerate(grid, header_row + 1):
        ws.cell(row=row_idx, column=1, value=row_data.get("roll_number", "")).border = thin_border
        ws.cell(row=row_idx, column=2, value=row_data.get("enrollment_no", "")).border = thin_border
        ws.cell(row=row_idx, column=3, value=row_data.get("name", "")).border = thin_border

        for d_idx, d in enumerate(dates):
            status = row_data["attendance"].get(d, "")
            cell = ws.cell(row=row_idx, column=4 + d_idx, value=status)
            cell.alignment = Alignment(horizontal="center")
            cell.border = thin_border
            if status == "P":
                cell.fill = green_fill
            elif status == "A":
                cell.fill = red_fill

        # Totals
        ws.cell(row=row_idx, column=4 + len(dates), value=row_data["present"]).border = thin_border
        ws.cell(row=row_idx, column=5 + len(dates), value=row_data["absent"]).border = thin_border
        ws.cell(row=row_idx, column=6 + len(dates), value=row_data["total"]).border = thin_border
        pct_cell = ws.cell(row=row_idx, column=7 + len(dates), value=f"{row_data['percentage']}%")
        pct_cell.border = thin_border
        pct_cell.alignment = Alignment(horizontal="center")

    # Column widths
    ws.column_dimensions['A'].width = 8
    ws.column_dimensions['B'].width = 16
    ws.column_dimensions['C'].width = 22
    for i in range(len(dates)):
        ws.column_dimensions[chr(68 + i) if i < 22 else 'A'].width = 7

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    filename = f"register_{subj['name'].replace(' ', '_')}_{from_date}_to_{to_date}.xlsx"
    return StreamingResponse(output, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": f"attachment; filename={filename}"})


# ==================== STAFF ATTENDANCE COMPLIANCE ====================

@router.get("/staff-attendance-compliance")
async def get_staff_attendance_compliance(
    from_date: str,
    to_date: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.PRINCIPAL, UserRole.HOD]))
):
    """Get staff attendance marking compliance — who marked, who didn't, top performers"""
    # Determine department filter
    department = None
    if current_user["role"] == UserRole.HOD:
        department = current_user.get("department")

    # Get all lecturers (+ HODs who teach)
    staff_query = {"role": {"$in": [UserRole.LECTURER, UserRole.HOD]}}
    if department:
        staff_query["$or"] = [
            {"department": department},
            {"additional_departments": department}
        ]
    staff = await db.users.find(staff_query, {"_id": 0, "password": 0}).to_list(200)
    staff_map = {s["id"]: s for s in staff}

    # Get all timetable slots to know who is supposed to teach
    tt_query = {}
    if department:
        tt_query["branch"] = department
    all_tt_slots = await db.timetable.find(tt_query, {"_id": 0}).to_list(500)

    # Build map: lecturer_id -> set of (day_of_week, slot_number)
    lecturer_schedule = {}
    for slot in all_tt_slots:
        lid = slot.get("lecturer_id")
        if lid and lid != "null":
            if lid not in lecturer_schedule:
                lecturer_schedule[lid] = set()
            dow = slot.get("day_of_week")
            if dow is not None:
                lecturer_schedule[lid].add((dow, slot["slot_number"]))

    # Get all attendance records marked by staff in date range
    att_records = await db.attendance.find({
        "date": {"$gte": from_date, "$lte": to_date},
        "marked_by": {"$in": list(staff_map.keys())}
    }, {"_id": 0, "date": 1, "marked_by": 1, "slot_number": 1, "marked_at": 1}).to_list(50000)

    # Build map: staff_id -> {date -> set of slots marked}
    staff_marking = {}
    for rec in att_records:
        mid = rec.get("marked_by")
        date = rec.get("date")
        if mid and date:
            if mid not in staff_marking:
                staff_marking[mid] = {}
            if date not in staff_marking[mid]:
                staff_marking[mid][date] = set()
            staff_marking[mid][date].add(rec.get("slot_number"))

    # Calculate working days in range
    from datetime import date as date_type
    start = datetime.strptime(from_date, "%Y-%m-%d").date()
    end = datetime.strptime(to_date, "%Y-%m-%d").date()
    working_days = []
    current = start
    while current <= end:
        if current.weekday() < 6:  # Mon-Sat
            working_days.append(current)
        current += timedelta(days=1)

    # Calculate per-staff compliance
    staff_compliance = []
    for s in staff:
        sid = s["id"]
        total_expected = 0
        total_marked = 0
        days_active = 0
        days_missed = 0
        missed_dates = []

        schedule = lecturer_schedule.get(sid, set())
        # Also check linked lecturer IDs for HODs
        if s.get("role") == UserRole.HOD:
            name_parts = (s.get("name") or "").strip().split()
            if name_parts:
                last_name = name_parts[-1].lower()
                for other_s in staff:
                    if other_s.get("role") == UserRole.LECTURER and other_s.get("department") == s.get("department"):
                        if last_name in (other_s.get("name") or "").lower():
                            linked_schedule = lecturer_schedule.get(other_s["id"], set())
                            schedule = schedule.union(linked_schedule)

        if not schedule:
            continue  # No timetable assigned, skip

        for day in working_days:
            dow = day.weekday()
            day_str = day.strftime("%Y-%m-%d")
            day_slots = {sn for (d, sn) in schedule if d == dow}
            if not day_slots:
                continue
            total_expected += len(day_slots)
            marked_slots = staff_marking.get(sid, {}).get(day_str, set())
            marked_count = len(day_slots.intersection(marked_slots))
            total_marked += marked_count
            if marked_count >= len(day_slots):
                days_active += 1
            else:
                days_missed += 1
                missed_dates.append(day_str)

        compliance_pct = round((total_marked / total_expected * 100) if total_expected > 0 else 0, 1)
        staff_compliance.append({
            "staff_id": sid,
            "name": s.get("name", ""),
            "email": s.get("email", ""),
            "department": s.get("department", ""),
            "role": s.get("role", ""),
            "total_expected_slots": total_expected,
            "total_marked_slots": total_marked,
            "compliance_percentage": compliance_pct,
            "days_active": days_active,
            "days_missed": days_missed,
            "missed_dates": missed_dates[-5:]  # Last 5 missed dates
        })

    # Separate into defaulters and top performers
    defaulters = sorted(
        [s for s in staff_compliance if s["compliance_percentage"] < 100],
        key=lambda x: x["compliance_percentage"]
    )
    top_performers = sorted(
        [s for s in staff_compliance if s["compliance_percentage"] >= 80],
        key=lambda x: -x["compliance_percentage"]
    )

    return {
        "from_date": from_date,
        "to_date": to_date,
        "total_staff": len(staff_compliance),
        "total_working_days": len(working_days),
        "defaulters": defaulters,
        "top_performers": top_performers[:10],
        "all_staff": sorted(staff_compliance, key=lambda x: x["name"])
    }
