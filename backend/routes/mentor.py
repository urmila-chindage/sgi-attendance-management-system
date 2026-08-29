from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
from datetime import datetime, timezone
import uuid

from database import db
from auth import get_current_user, check_role
from helpers import _roll_sort_key
from models.schemas import (
    UserRole, MentorBatchCreate, MentorBatchUpdate, MentorBatchResponse,
    MentorMeetingCreate, MentorMeetingResponse
)

router = APIRouter()

# ==================== MENTOR-MENTEE MANAGEMENT ====================

@router.post("/mentor-batches", response_model=MentorBatchResponse)
async def create_mentor_batch(
    batch_data: MentorBatchCreate,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    # Verify mentor exists and is a lecturer or HOD
    mentor = await db.users.find_one({"id": batch_data.mentor_id, "role": {"$in": [UserRole.LECTURER, UserRole.HOD]}}, {"_id": 0})
    if not mentor:
        raise HTTPException(status_code=404, detail="Mentor not found or is not a lecturer/HOD")
    
    # Verify students exist
    students = await db.users.find({
        "id": {"$in": batch_data.student_ids},
        "role": UserRole.STUDENT
    }, {"_id": 0}).to_list(100)
    
    if len(students) != len(batch_data.student_ids):
        raise HTTPException(status_code=400, detail="Some students not found")
    
    batch_id = str(uuid.uuid4())
    batch_doc = {
        "id": batch_id,
        "name": batch_data.name,
        "branch": batch_data.branch,
        "year": batch_data.year,
        "division": batch_data.division,
        "mentor_id": batch_data.mentor_id,
        "student_ids": batch_data.student_ids,
        "class_batch_id": batch_data.class_batch_id,
        "created_by": current_user["id"],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.mentor_batches.insert_one(batch_doc)
    
    # Update students with mentor info
    await db.users.update_many(
        {"id": {"$in": batch_data.student_ids}},
        {"$set": {"mentor_id": batch_data.mentor_id, "mentor_batch_id": batch_id}}
    )
    
    students_data = [{"id": s["id"], "name": s["name"], "enrollment_no": s.get("enrollment_no", "")} for s in students]
    
    return MentorBatchResponse(
        id=batch_id,
        name=batch_data.name,
        branch=batch_data.branch,
        year=batch_data.year,
        division=batch_data.division,
        mentor_id=batch_data.mentor_id,
        mentor_name=mentor["name"],
        mentor_email=mentor["email"],
        mentor_phone=mentor.get("phone"),
        student_count=len(students_data),
        students=students_data,
        class_batch_id=batch_data.class_batch_id,
        created_at=batch_doc["created_at"]
    )

@router.get("/mentor-batches", response_model=List[MentorBatchResponse])
async def get_mentor_batches(
    branch: Optional[str] = None,
    year: Optional[int] = None,
    division: Optional[str] = None,
    mentor_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    query = {}
    if branch:
        query["branch"] = branch
    if year:
        query["year"] = year
    if division:
        query["division"] = division
    if mentor_id:
        query["mentor_id"] = mentor_id
    
    # Vertical scoping — filter by mentor's vertical
    vertical_id = current_user.get("vertical_id")
    if vertical_id:
        v_mentor_ids = await db.users.distinct("id", {"role": {"$in": ["lecturer", "hod"]}, "vertical_id": vertical_id})
        query["mentor_id"] = {"$in": v_mentor_ids} if not mentor_id else mentor_id

    # Role-based filtering
    if current_user["role"] == UserRole.HOD:
        query["branch"] = current_user["department"]
    elif current_user["role"] == UserRole.LECTURER:
        query["mentor_id"] = current_user["id"]
    
    batches = await db.mentor_batches.find(query, {"_id": 0}).to_list(100)
    
    result = []
    for batch in batches:
        mentor = await db.users.find_one({"id": batch["mentor_id"]}, {"_id": 0})
        students = await db.users.find(
            {"id": {"$in": batch.get("student_ids", [])}},
            {"_id": 0, "id": 1, "name": 1, "enrollment_no": 1}
        ).to_list(100)
        
        result.append(MentorBatchResponse(
            id=batch["id"],
            name=batch["name"],
            branch=batch["branch"],
            year=batch["year"],
            division=batch["division"],
            mentor_id=batch["mentor_id"],
            mentor_name=mentor["name"] if mentor else "Unknown",
            mentor_email=mentor["email"] if mentor else "",
            mentor_phone=mentor.get("phone") if mentor else None,
            student_count=len(students),
            students=[{"id": s["id"], "name": s["name"], "enrollment_no": s.get("enrollment_no", "")} for s in students],
            class_batch_id=batch.get("class_batch_id"),
            created_at=batch["created_at"]
        ))
    
    return result

@router.get("/mentor-batches/{batch_id}", response_model=MentorBatchResponse)
async def get_mentor_batch(
    batch_id: str,
    current_user: dict = Depends(get_current_user)
):
    batch = await db.mentor_batches.find_one({"id": batch_id}, {"_id": 0})
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    mentor = await db.users.find_one({"id": batch["mentor_id"]}, {"_id": 0})
    students = await db.users.find(
        {"id": {"$in": batch.get("student_ids", [])}},
        {"_id": 0, "id": 1, "name": 1, "enrollment_no": 1}
    ).to_list(100)
    
    return MentorBatchResponse(
        id=batch["id"],
        name=batch["name"],
        branch=batch["branch"],
        year=batch["year"],
        division=batch["division"],
        mentor_id=batch["mentor_id"],
        mentor_name=mentor["name"] if mentor else "Unknown",
        mentor_email=mentor["email"] if mentor else "",
        mentor_phone=mentor.get("phone") if mentor else None,
        students=[{"id": s["id"], "name": s["name"], "enrollment_no": s.get("enrollment_no", "")} for s in students],
        created_at=batch["created_at"]
    )

@router.put("/mentor-batches/{batch_id}", response_model=MentorBatchResponse)
async def update_mentor_batch(
    batch_id: str,
    update_data: MentorBatchUpdate,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    batch = await db.mentor_batches.find_one({"id": batch_id}, {"_id": 0})
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    updates = {}
    if update_data.name:
        updates["name"] = update_data.name
    if update_data.mentor_id:
        # Verify new mentor exists
        mentor = await db.users.find_one({"id": update_data.mentor_id, "role": UserRole.LECTURER}, {"_id": 0})
        if not mentor:
            raise HTTPException(status_code=404, detail="New mentor not found")
        updates["mentor_id"] = update_data.mentor_id
        
        # Update students with new mentor
        await db.users.update_many(
            {"id": {"$in": batch.get("student_ids", [])}},
            {"$set": {"mentor_id": update_data.mentor_id}}
        )
    
    if update_data.student_ids is not None:
        # Remove mentor_id from old students
        await db.users.update_many(
            {"id": {"$in": batch.get("student_ids", [])}},
            {"$unset": {"mentor_id": "", "mentor_batch_id": ""}}
        )
        
        # Add mentor_id to new students
        mentor_id = update_data.mentor_id or batch["mentor_id"]
        await db.users.update_many(
            {"id": {"$in": update_data.student_ids}},
            {"$set": {"mentor_id": mentor_id, "mentor_batch_id": batch_id}}
        )
        updates["student_ids"] = update_data.student_ids
    
    if updates:
        await db.mentor_batches.update_one({"id": batch_id}, {"$set": updates})
    
    # Return updated batch
    return await get_mentor_batch(batch_id, current_user)

@router.delete("/mentor-batches/{batch_id}")
async def delete_mentor_batch(
    batch_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    batch = await db.mentor_batches.find_one({"id": batch_id}, {"_id": 0})
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    # Remove mentor info from students
    await db.users.update_many(
        {"id": {"$in": batch.get("student_ids", [])}},
        {"$unset": {"mentor_id": "", "mentor_batch_id": ""}}
    )
    
    await db.mentor_batches.delete_one({"id": batch_id})
    return {"message": "Mentor batch deleted"}

# NOTE: The /my-mentor endpoint is defined below (line ~412) with full meeting history support
# This older version was removed to avoid duplicate route conflict

# Get available students for mentoring (not already assigned)
@router.get("/available-students-for-mentor")
async def get_available_students(
    branch: str,
    year: int,
    division: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    # Get students in this class
    all_students = await db.users.find({
        "role": UserRole.STUDENT,
        "department": branch,
        "year": year,
        "division": division
    }, {"_id": 0, "password": 0}).to_list(100)
    
    # Get already assigned student IDs
    batches = await db.mentor_batches.find({
        "branch": branch,
        "year": year,
        "division": division
    }, {"_id": 0, "student_ids": 1}).to_list(100)
    
    assigned_ids = set()
    for b in batches:
        assigned_ids.update(b.get("student_ids", []))
    
    available = [s for s in all_students if s["id"] not in assigned_ids]
    assigned = [s for s in all_students if s["id"] in assigned_ids]
    
    return {
        "available": [{"id": s["id"], "name": s["name"], "enrollment_no": s.get("enrollment_no", "")} for s in available],
        "assigned": [{"id": s["id"], "name": s["name"], "enrollment_no": s.get("enrollment_no", "")} for s in assigned]
    }

# ==================== MENTOR MEETINGS ====================

@router.post("/mentor-meetings", response_model=MentorMeetingResponse)
async def create_mentor_meeting(
    meeting_data: MentorMeetingCreate,
    current_user: dict = Depends(check_role([UserRole.LECTURER]))
):
    """Create a mentor meeting record"""
    # Verify batch exists and lecturer is the mentor
    batch = await db.mentor_batches.find_one({"id": meeting_data.batch_id}, {"_id": 0})
    if not batch:
        raise HTTPException(status_code=404, detail="Mentor batch not found")
    
    if batch["mentor_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="You are not the mentor of this batch")
    
    # Verify attendees are in the batch
    valid_attendees = [aid for aid in meeting_data.attendee_ids if aid in batch.get("student_ids", [])]
    
    meeting_id = str(uuid.uuid4())
    meeting_doc = {
        "id": meeting_id,
        "batch_id": meeting_data.batch_id,
        "mentor_id": current_user["id"],
        "title": meeting_data.title,
        "description": meeting_data.description,
        "meeting_date": meeting_data.meeting_date,
        "duration_minutes": meeting_data.duration_minutes,
        "attendee_ids": valid_attendees,
        "notes": meeting_data.notes,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.mentor_meetings.insert_one(meeting_doc)
    
    # Get attendee details
    attendees = await db.users.find(
        {"id": {"$in": valid_attendees}},
        {"_id": 0, "id": 1, "name": 1, "enrollment_no": 1}
    ).to_list(100)
    
    return MentorMeetingResponse(
        id=meeting_id,
        batch_id=meeting_data.batch_id,
        batch_name=batch["name"],
        mentor_id=current_user["id"],
        mentor_name=current_user["name"],
        title=meeting_data.title,
        description=meeting_data.description,
        meeting_date=meeting_data.meeting_date,
        duration_minutes=meeting_data.duration_minutes,
        attendee_count=len(valid_attendees),
        total_students=len(batch.get("student_ids", [])),
        attendees=[{"id": a["id"], "name": a["name"], "enrollment_no": a.get("enrollment_no", "")} for a in attendees],
        notes=meeting_data.notes,
        created_at=meeting_doc["created_at"]
    )

@router.get("/mentor-meetings")
async def get_mentor_meetings(
    batch_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Get mentor meetings for a batch or all meetings for a lecturer"""
    query = {}
    
    if current_user["role"] == UserRole.LECTURER:
        query["mentor_id"] = current_user["id"]
    
    if batch_id:
        query["batch_id"] = batch_id
    
    meetings = await db.mentor_meetings.find(query, {"_id": 0}).sort("meeting_date", -1).to_list(100)
    
    result = []
    for meeting in meetings:
        batch = await db.mentor_batches.find_one({"id": meeting["batch_id"]}, {"_id": 0})
        mentor = await db.users.find_one({"id": meeting["mentor_id"]}, {"_id": 0})
        
        attendees = await db.users.find(
            {"id": {"$in": meeting.get("attendee_ids", [])}},
            {"_id": 0, "id": 1, "name": 1, "enrollment_no": 1}
        ).to_list(100)
        
        result.append({
            "id": meeting["id"],
            "batch_id": meeting["batch_id"],
            "batch_name": batch["name"] if batch else "Unknown",
            "mentor_id": meeting["mentor_id"],
            "mentor_name": mentor["name"] if mentor else "Unknown",
            "title": meeting["title"],
            "description": meeting.get("description"),
            "meeting_date": meeting["meeting_date"],
            "duration_minutes": meeting.get("duration_minutes", 30),
            "attendee_count": len(meeting.get("attendee_ids", [])),
            "total_students": len(batch.get("student_ids", [])) if batch else 0,
            "attendees": [{"id": a["id"], "name": a["name"], "enrollment_no": a.get("enrollment_no", "")} for a in attendees],
            "notes": meeting.get("notes"),
            "created_at": meeting["created_at"]
        })
    
    return result

@router.delete("/mentor-meetings/{meeting_id}")
async def delete_mentor_meeting(
    meeting_id: str,
    current_user: dict = Depends(check_role([UserRole.LECTURER, UserRole.HOD, UserRole.PRINCIPAL]))
):
    """Delete a mentor meeting"""
    meeting = await db.mentor_meetings.find_one({"id": meeting_id}, {"_id": 0})
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    
    # Only the mentor or admin can delete
    if current_user["role"] == UserRole.LECTURER and meeting["mentor_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="You can only delete your own meetings")
    
    await db.mentor_meetings.delete_one({"id": meeting_id})
    return {"message": "Meeting deleted"}


@router.get("/my-mentor")
async def get_my_mentor_info(
    current_user: dict = Depends(get_current_user)
):
    """Get mentor info and meeting history for a student or parent's ward"""
    if current_user["role"] == UserRole.STUDENT:
        student_id = current_user["id"]
    elif current_user["role"] == UserRole.PARENT:
        ward = await db.users.find_one(
            {"parent_email": current_user["email"], "role": UserRole.STUDENT},
            {"_id": 0, "id": 1, "name": 1}
        )
        if not ward:
            return {"mentor": None, "batch": None, "meetings": []}
        student_id = ward["id"]
    else:
        raise HTTPException(status_code=403, detail="Only students and parents can access this")

    # Find the mentor batch this student belongs to
    batch = await db.mentor_batches.find_one(
        {"student_ids": student_id}, {"_id": 0}
    )
    if not batch:
        return {"mentor": None, "batch": None, "meetings": []}

    # Get mentor info
    mentor = await db.users.find_one(
        {"id": batch["mentor_id"]},
        {"_id": 0, "id": 1, "name": 1, "email": 1, "phone": 1, "department": 1}
    )

    # Get meetings for this batch
    meetings = await db.mentor_meetings.find(
        {"batch_id": batch["id"]}, {"_id": 0}
    ).sort("meeting_date", -1).to_list(50)

    meeting_list = []
    for m in meetings:
        attended = student_id in m.get("attendee_ids", [])
        meeting_list.append({
            "id": m["id"],
            "title": m["title"],
            "description": m.get("description"),
            "meeting_date": m["meeting_date"],
            "duration_minutes": m.get("duration_minutes", 30),
            "notes": m.get("notes"),
            "attended": attended,
            "total_attendees": len(m.get("attendee_ids", [])),
            "total_students": len(batch.get("student_ids", [])),
            "created_at": m["created_at"],
        })

    return {
        "mentor": {
            "name": mentor["name"] if mentor else "Unknown",
            "email": mentor.get("email", ""),
            "phone": mentor.get("phone", ""),
            "department": mentor.get("department", ""),
        } if mentor else None,
        "batch": {
            "id": batch["id"],
            "name": batch["name"],
            "branch": batch.get("branch"),
            "year": batch.get("year"),
            "division": batch.get("division"),
            "student_count": len(batch.get("student_ids", [])),
        },
        "meetings": meeting_list,
    }
