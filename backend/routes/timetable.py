from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
from datetime import datetime, timezone, timedelta
import uuid

from database import db
from auth import get_current_user, check_role
from helpers import _roll_sort_key, _get_lecturer_ids, get_lecture_timing
from models.schemas import (
    UserRole, TimetableSlotCreate, TimetableSlotResponse,
    LectureAdjustmentCreate, LectureAdjustmentResponse, UserResponse
)

from pydantic import BaseModel

router = APIRouter()

# ==================== TIMETABLE MANAGEMENT ====================

async def _create_overrides_for_adjustment(adjustment: dict):
    """Create timetable overrides for an approved adjustment.
    Practical slots always cover the full 2-hour block (odd slot + next slot)."""
    slot_numbers = [adjustment["slot_number"]]
    orig = await db.timetable.find_one({"id": adjustment.get("original_slot_id")}, {"_id": 0})
    if orig:
        subj = await db.subjects.find_one({"id": orig["subject_id"]}, {"_id": 0, "subject_type": 1})
        if (subj and subj.get("subject_type") == "practical") or orig.get("subject_type") == "practical":
            n = adjustment["slot_number"]
            start = n if n % 2 == 1 else n - 1
            slot_numbers = [start, start + 1]
    for sn in slot_numbers:
        exists = await db.timetable_overrides.find_one({"adjustment_id": adjustment["id"], "slot_number": sn}, {"_id": 1})
        if exists:
            continue
        await db.timetable_overrides.insert_one({
            "id": str(uuid.uuid4()),
            "adjustment_id": adjustment["id"],
            "original_slot_id": adjustment.get("original_slot_id"),
            "date": adjustment["date"],
            "original_lecturer_id": adjustment["original_lecturer_id"],
            "substitute_lecturer_id": adjustment["substitute_lecturer_id"],
            "branch": adjustment["branch"],
            "year": adjustment["year"],
            "division": adjustment["division"],
            "slot_number": sn,
            "created_at": datetime.now(timezone.utc).isoformat()
        })


@router.post("/timetable", response_model=TimetableSlotResponse)
async def create_timetable_slot(
    slot_data: TimetableSlotCreate,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    # Get subject info to check if it's practical
    subject = await db.subjects.find_one({"id": slot_data.subject_id}, {"_id": 0})
    is_practical = subject and subject.get("subject_type") == "practical"
    
    # For practical slots, include batch in the uniqueness check
    if is_practical and slot_data.batch:
        existing = await db.timetable.find_one({
            "branch": slot_data.branch,
            "year": slot_data.year,
            "division": slot_data.division,
            "day_of_week": slot_data.day_of_week,
            "slot_number": slot_data.slot_number,
            "batch": slot_data.batch
        }, {"_id": 0})
    else:
        # For theory slots, check without batch
        existing = await db.timetable.find_one({
            "branch": slot_data.branch,
            "year": slot_data.year,
            "division": slot_data.division,
            "day_of_week": slot_data.day_of_week,
            "slot_number": slot_data.slot_number,
            "batch": None
        }, {"_id": 0})
    
    is_new_slot = existing is None
    old_lecturer_id = existing["lecturer_id"] if existing else None
    
    if existing:
        # Update existing slot
        await db.timetable.update_one(
            {"id": existing["id"]},
            {"$set": slot_data.model_dump()}
        )
        slot_id = existing["id"]
    else:
        slot_id = str(uuid.uuid4())
        slot_doc = {
            "id": slot_id,
            **slot_data.model_dump(),
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.timetable.insert_one(slot_doc)
    
    # Get lecturer info
    lecturer = await db.users.find_one({"id": slot_data.lecturer_id}, {"_id": 0})
    
    # Day names for notification message
    day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    day_name = day_names[slot_data.day_of_week] if 0 <= slot_data.day_of_week < 7 else "Unknown"
    
    # Build notification message with batch info for practical
    batch_info = f" (Batch {slot_data.batch})" if slot_data.batch else ""
    
    # Send notification to assigned lecturer about new/updated slot
    if lecturer:
        notification_type = "timetable_new_slot" if is_new_slot else "timetable_slot_updated"
        notification_title = "New Lecture Assigned" if is_new_slot else "Lecture Schedule Updated"
        notification_message = (
            f"You have been assigned to teach {subject['name'] if subject else 'a subject'}{batch_info} "
            f"on {day_name}, Slot {slot_data.slot_number} "
            f"for {slot_data.branch} Year {slot_data.year} Div {slot_data.division}"
        )
        
        notification_doc = {
            "id": str(uuid.uuid4()),
            "user_id": slot_data.lecturer_id,
            "type": notification_type,
            "title": notification_title,
            "message": notification_message,
            "reference_id": slot_id,
            "read": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(notification_doc)
    
    # If lecturer changed, notify the old lecturer that they've been removed
    if old_lecturer_id and old_lecturer_id != slot_data.lecturer_id:
        old_lecturer = await db.users.find_one({"id": old_lecturer_id}, {"_id": 0})
        if old_lecturer:
            removal_notification = {
                "id": str(uuid.uuid4()),
                "user_id": old_lecturer_id,
                "type": "timetable_slot_removed",
                "title": "Lecture Assignment Removed",
                "message": (
                    f"Your lecture for {subject['name'] if subject else 'a subject'} "
                    f"on {day_name}, Slot {slot_data.slot_number} "
                    f"({slot_data.branch} Year {slot_data.year} Div {slot_data.division}) "
                    f"has been reassigned to another lecturer"
                ),
                "reference_id": slot_id,
                "read": False,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.notifications.insert_one(removal_notification)
    
    # Check if there are any existing lecture adjustments for this slot
    # and notify relevant faculty if the underlying timetable has changed
    existing_adjustments = await db.lecture_adjustments.find({
        "original_slot_id": slot_id,
        "status": {"$in": ["pending_substitute", "pending_hod", "approved"]}
    }, {"_id": 0}).to_list(100)
    
    for adjustment in existing_adjustments:
        # Notify the requester (original lecturer) about timetable change
        requester_notification = {
            "id": str(uuid.uuid4()),
            "user_id": adjustment["requester_id"],
            "type": "timetable_adjustment_affected",
            "title": "Timetable Changed - Adjustment May Be Affected",
            "message": (
                f"The timetable slot for your adjustment request on {adjustment.get('date', 'N/A')} "
                f"has been modified. Please review if your adjustment is still needed."
            ),
            "reference_id": adjustment["id"],
            "read": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(requester_notification)
        
        # Notify the substitute lecturer
        substitute_notification = {
            "id": str(uuid.uuid4()),
            "user_id": adjustment["substitute_lecturer_id"],
            "type": "timetable_adjustment_affected",
            "title": "Timetable Changed - Your Substitute Assignment May Be Affected",
            "message": (
                f"The timetable slot you agreed to substitute on {adjustment.get('date', 'N/A')} "
                f"has been modified. Please check with the requesting faculty."
            ),
            "reference_id": adjustment["id"],
            "read": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(substitute_notification)
    
    start_time, end_time = get_lecture_timing(slot_data.slot_number)
    
    return TimetableSlotResponse(
        id=slot_id,
        branch=slot_data.branch,
        year=slot_data.year,
        division=slot_data.division,
        day_of_week=slot_data.day_of_week,
        slot_number=slot_data.slot_number,
        subject_id=slot_data.subject_id,
        subject_name=subject["name"] if subject else "Unknown",
        subject_type=subject["subject_type"] if subject else "theory",
        lecturer_id=slot_data.lecturer_id,
        lecturer_name=lecturer["name"] if lecturer else "Unknown",
        room=slot_data.room_id,
        start_time=start_time,
        end_time=end_time,
        batch=slot_data.batch
    )

@router.get("/timetable", response_model=List[TimetableSlotResponse])
async def get_timetable(
    branch: Optional[str] = None,
    year: Optional[int] = None,
    division: Optional[str] = None,
    lecturer_id: Optional[str] = None,
    day_of_week: Optional[int] = None,
    date: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    query = {}
    if branch:
        query["branch"] = branch
    if year:
        query["year"] = year
    if division:
        query["division"] = division
    if lecturer_id:
        query["lecturer_id"] = lecturer_id
    if day_of_week is not None:
        query["day_of_week"] = day_of_week
    
    # Vertical scoping — only for Super Admin (other roles use dept/lecturer_id scoping)
    vertical_id = current_user.get("vertical_id")
    if vertical_id and current_user["role"] == UserRole.SUPER_ADMIN:
        query["vertical_id"] = vertical_id

    # Filter based on role
    if current_user["role"] == UserRole.LECTURER:
        # Get regular slots assigned to lecturer (including linked accounts for HOD-as-lecturer)
        search_ids = await _get_lecturer_ids(current_user)
        query["lecturer_id"] = {"$in": search_ids}
    elif current_user["role"] == UserRole.STUDENT:
        query["branch"] = current_user["department"]
        query["year"] = current_user["year"]
        query["division"] = current_user["division"]
    elif current_user["role"] == UserRole.HOD:
        query["branch"] = current_user["department"]
    
    slots = await db.timetable.find(query, {"_id": 0}).to_list(1000)
    
    # Check for approved adjustments for the selected date and class
    adjustments_map = {}
    if date:
        # Find all approved adjustments for this date and class
        adjustment_query = {
            "date": date,
            "status": "approved"
        }
        if branch:
            adjustment_query["branch"] = branch
        if year:
            adjustment_query["year"] = year
        if division:
            adjustment_query["division"] = division
            
        all_adjustments = await db.lecture_adjustments.find(
            adjustment_query,
            {"_id": 0}
        ).to_list(100)
        
        # Build adjustment map by slot_id
        for adj in all_adjustments:
            orig_lecturer = await db.users.find_one({"id": adj["original_lecturer_id"]}, {"_id": 0, "name": 1})
            sub_lecturer = await db.users.find_one({"id": adj["substitute_lecturer_id"]}, {"_id": 0, "name": 1})
            
            adjustments_map[adj["original_slot_id"]] = {
                "adjustment_id": adj["id"],
                "original_lecturer_id": adj["original_lecturer_id"],
                "original_lecturer_name": orig_lecturer["name"] if orig_lecturer else "Unknown",
                "substitute_lecturer_id": adj["substitute_lecturer_id"],
                "substitute_lecturer_name": sub_lecturer["name"] if sub_lecturer else "Unknown"
            }
        
        # For lecturers, handle their specific view
        if current_user["role"] == UserRole.LECTURER:
            # Find adjustments where current user is the substitute (to add)
            my_substitutions = [adj for adj in all_adjustments if adj["substitute_lecturer_id"] == current_user["id"]]
            
            # Find adjustments where current user is the original (to remove from their view)
            my_original_adjustments = [adj for adj in all_adjustments if adj["original_lecturer_id"] == current_user["id"]]
            excluded_slot_ids = set(adj["original_slot_id"] for adj in my_original_adjustments)
            
            # Add substituted slots to lecturer's view
            for adj in my_substitutions:
                orig_slot = await db.timetable.find_one({"id": adj["original_slot_id"]}, {"_id": 0})
                if orig_slot and orig_slot["id"] not in [s["id"] for s in slots]:
                    slots.append(orig_slot)
            
            # Filter out slots where lecturer gave their class to substitute
            slots = [s for s in slots if s["id"] not in excluded_slot_ids]
    
    # Enrich with subject and lecturer names
    result = []
    for slot in slots:
        subject = await db.subjects.find_one({"id": slot["subject_id"]}, {"_id": 0})
        lecturer = await db.users.find_one({"id": slot["lecturer_id"]}, {"_id": 0})
        start_time, end_time = get_lecture_timing(slot["slot_number"])
        
        # Check if this slot has an approved adjustment
        adj_info = adjustments_map.get(slot["id"])
        
        slot_response = TimetableSlotResponse(
            id=slot["id"],
            branch=slot["branch"],
            year=slot["year"],
            division=slot["division"],
            day_of_week=slot["day_of_week"],
            slot_number=slot["slot_number"],
            subject_id=slot["subject_id"],
            subject_name=subject["name"] if subject else "Unknown",
            subject_type=subject["subject_type"] if subject else "theory",
            lecturer_id=slot["lecturer_id"],
            lecturer_name=lecturer["name"] if lecturer else "Unknown",
            lecturer_department=lecturer.get("department") if lecturer else None,
            room=slot.get("room"),
            start_time=start_time,
            end_time=end_time,
            batch=slot.get("batch"),  # Include batch info for practical slots
            # Adjustment info
            is_adjusted=adj_info is not None,
            original_lecturer_id=adj_info["original_lecturer_id"] if adj_info else None,
            original_lecturer_name=adj_info["original_lecturer_name"] if adj_info else None,
            substitute_lecturer_id=adj_info["substitute_lecturer_id"] if adj_info else None,
            substitute_lecturer_name=adj_info["substitute_lecturer_name"] if adj_info else None,
            adjustment_id=adj_info["adjustment_id"] if adj_info else None
        )
        
        result.append(slot_response)
    
    return result

@router.delete("/timetable/{slot_id}")
async def delete_timetable_slot(
    slot_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    result = await db.timetable.delete_one({"id": slot_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Timetable slot not found")
    return {"message": "Timetable slot deleted"}

# ==================== TIMETABLE LOCK/UNLOCK ====================

class TimetableLockRequest(BaseModel):
    branch: str
    year: int
    division: str
    is_locked: bool

@router.get("/timetable/lock-status")
async def get_timetable_lock_status(
    branch: str,
    year: int,
    division: str,
    current_user: dict = Depends(get_current_user)
):
    """Get lock status for a specific class timetable"""
    lock_doc = await db.timetable_locks.find_one({
        "branch": branch,
        "year": year,
        "division": division
    }, {"_id": 0})
    
    return {"is_locked": lock_doc.get("is_locked", False) if lock_doc else False}

@router.post("/timetable/lock")
async def set_timetable_lock_status(
    data: TimetableLockRequest,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Lock or unlock a class timetable"""
    # HOD can only lock/unlock their department
    if current_user["role"] == UserRole.HOD:
        if current_user["department"] != data.branch:
            raise HTTPException(status_code=403, detail="You can only lock timetables for your department")
    
    lock_doc = {
        "branch": data.branch,
        "year": data.year,
        "division": data.division,
        "is_locked": data.is_locked,
        "locked_by": current_user["id"],
        "locked_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.timetable_locks.update_one(
        {"branch": data.branch, "year": data.year, "division": data.division},
        {"$set": lock_doc},
        upsert=True
    )
    
    return {"message": f"Timetable {'locked' if data.is_locked else 'unlocked'} successfully"}

# ==================== LECTURE ADJUSTMENT ====================

@router.post("/lecture-adjustments", response_model=LectureAdjustmentResponse)
async def create_lecture_adjustment(
    adjustment_data: LectureAdjustmentCreate,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD, UserRole.LECTURER]))
):
    # Get original slot info
    slot = await db.timetable.find_one({"id": adjustment_data.original_slot_id}, {"_id": 0})
    if not slot:
        raise HTTPException(status_code=404, detail="Timetable slot not found")
    
    # Get original lecturer
    original_lecturer = await db.users.find_one({"id": slot["lecturer_id"]}, {"_id": 0})
    if not original_lecturer:
        raise HTTPException(status_code=404, detail="Original lecturer not found")
    
    # Verify substitute lecturer
    substitute_lecturer = await db.users.find_one({
        "id": adjustment_data.substitute_lecturer_id,
        "role": UserRole.LECTURER
    }, {"_id": 0})
    if not substitute_lecturer:
        raise HTTPException(status_code=404, detail="Substitute lecturer not found")
    
    # Get subject name
    subject = await db.subjects.find_one({"id": slot["subject_id"]}, {"_id": 0})
    
    adjustment_id = str(uuid.uuid4())
    
    # Determine initial status based on who is creating
    # Lecturer creates -> pending_substitute (needs substitute approval first)
    # HOD/Super Admin creates -> approved directly
    if current_user["role"] == UserRole.LECTURER:
        initial_status = "pending_substitute"
    else:
        initial_status = "approved"
    
    adjustment_doc = {
        "id": adjustment_id,
        "original_slot_id": adjustment_data.original_slot_id,
        "date": adjustment_data.date,
        "original_lecturer_id": slot["lecturer_id"],
        "substitute_lecturer_id": adjustment_data.substitute_lecturer_id,
        "subject_id": slot["subject_id"],
        "branch": slot["branch"],
        "year": slot["year"],
        "division": slot["division"],
        "slot_number": slot["slot_number"],
        "reason": adjustment_data.reason,
        "status": initial_status,
        "requester_id": current_user["id"],
        "created_by": current_user["id"],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.lecture_adjustments.insert_one(adjustment_doc)
    
    # Direct-approved adjustments (HOD/Super Admin) create timetable overrides immediately
    if initial_status == "approved":
        await _create_overrides_for_adjustment(adjustment_doc)
    
    # Create notification for substitute lecturer if pending
    if initial_status == "pending_substitute":
        notification_doc = {
            "id": str(uuid.uuid4()),
            "user_id": adjustment_data.substitute_lecturer_id,
            "type": "adjustment_approval_request",
            "title": "Adjustment Request",
            "message": f"{current_user['name']} has requested you to substitute for their class on {adjustment_data.date}",
            "reference_id": adjustment_id,
            "read": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(notification_doc)
    
    return LectureAdjustmentResponse(
        id=adjustment_id,
        original_slot_id=adjustment_data.original_slot_id,
        date=adjustment_data.date,
        original_lecturer_id=slot["lecturer_id"],
        original_lecturer_name=original_lecturer["name"],
        substitute_lecturer_id=adjustment_data.substitute_lecturer_id,
        substitute_lecturer_name=substitute_lecturer["name"],
        subject_name=subject["name"] if subject else "Unknown",
        branch=slot["branch"],
        year=slot["year"],
        division=slot["division"],
        slot_number=slot["slot_number"],
        reason=adjustment_data.reason,
        status=initial_status,
        created_by=current_user["id"],
        created_at=adjustment_doc["created_at"]
    )

class AdjustmentApprovalRequest(BaseModel):
    action: str  # "approve" or "reject"
    comment: Optional[str] = None

@router.post("/lecture-adjustments/{adjustment_id}/substitute-approval")
async def substitute_approve_adjustment(
    adjustment_id: str,
    approval: AdjustmentApprovalRequest,
    current_user: dict = Depends(check_role([UserRole.LECTURER]))
):
    """Substitute lecturer approves or rejects the adjustment request"""
    adjustment = await db.lecture_adjustments.find_one({"id": adjustment_id}, {"_id": 0})
    if not adjustment:
        raise HTTPException(status_code=404, detail="Adjustment not found")
    
    # Verify current user is the substitute lecturer
    if adjustment["substitute_lecturer_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Only the substitute lecturer can approve this")
    
    if adjustment["status"] != "pending_substitute":
        raise HTTPException(status_code=400, detail="This adjustment is not pending substitute approval")
    
    if approval.action == "approve":
        new_status = "pending_hod"
        # Create notification for HOD
        hod = await db.users.find_one({
            "role": UserRole.HOD,
            "department": adjustment["branch"]
        }, {"_id": 0})
        if hod:
            notification_doc = {
                "id": str(uuid.uuid4()),
                "user_id": hod["id"],
                "type": "adjustment_hod_approval",
                "title": "Adjustment Needs HOD Approval",
                "message": f"Lecture adjustment for {adjustment['branch']} Y{adjustment['year']} on {adjustment['date']} needs your approval",
                "reference_id": adjustment_id,
                "read": False,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.notifications.insert_one(notification_doc)
    else:
        new_status = "rejected_by_substitute"
        # Notify requester of rejection
        notification_doc = {
            "id": str(uuid.uuid4()),
            "user_id": adjustment["requester_id"],
            "type": "adjustment_rejected",
            "title": "Adjustment Request Rejected",
            "message": f"Your adjustment request for {adjustment['date']} was rejected by the substitute lecturer. {approval.comment or ''}",
            "reference_id": adjustment_id,
            "read": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(notification_doc)
    
    await db.lecture_adjustments.update_one(
        {"id": adjustment_id},
        {"$set": {
            "status": new_status,
            "substitute_approval_at": datetime.now(timezone.utc).isoformat(),
            "substitute_comment": approval.comment
        }}
    )
    
    return {"message": f"Adjustment {approval.action}d successfully", "new_status": new_status}

@router.post("/lecture-adjustments/{adjustment_id}/hod-approval")
async def hod_approve_adjustment(
    adjustment_id: str,
    approval: AdjustmentApprovalRequest,
    current_user: dict = Depends(check_role([UserRole.HOD, UserRole.SUPER_ADMIN]))
):
    """HOD approves or rejects the adjustment request"""
    adjustment = await db.lecture_adjustments.find_one({"id": adjustment_id}, {"_id": 0})
    if not adjustment:
        raise HTTPException(status_code=404, detail="Adjustment not found")
    
    # HOD can only approve their department
    if current_user["role"] == UserRole.HOD and current_user["department"] != adjustment["branch"]:
        raise HTTPException(status_code=403, detail="You can only approve adjustments for your department")
    
    if adjustment["status"] != "pending_hod":
        raise HTTPException(status_code=400, detail="This adjustment is not pending HOD approval")
    
    if approval.action == "approve":
        new_status = "approved"
        # Notify both requester and substitute
        for user_id in [adjustment["requester_id"], adjustment["substitute_lecturer_id"]]:
            notification_doc = {
                "id": str(uuid.uuid4()),
                "user_id": user_id,
                "type": "adjustment_approved",
                "title": "Adjustment Approved",
                "message": f"Lecture adjustment for {adjustment['date']} has been approved by HOD",
                "reference_id": adjustment_id,
                "read": False,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.notifications.insert_one(notification_doc)
        
        # Update the timetable for the specific date to reflect the substitute lecturer
        # This creates an "override" entry for the attendance module
        await _create_overrides_for_adjustment(adjustment)
    else:
        new_status = "rejected_by_hod"
        # Notify requester and substitute of rejection
        for user_id in [adjustment["requester_id"], adjustment["substitute_lecturer_id"]]:
            notification_doc = {
                "id": str(uuid.uuid4()),
                "user_id": user_id,
                "type": "adjustment_rejected",
                "title": "Adjustment Rejected by HOD",
                "message": f"Lecture adjustment for {adjustment['date']} was rejected by HOD. {approval.comment or ''}",
                "reference_id": adjustment_id,
                "read": False,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.notifications.insert_one(notification_doc)
    
    await db.lecture_adjustments.update_one(
        {"id": adjustment_id},
        {"$set": {
            "status": new_status,
            "hod_approval_at": datetime.now(timezone.utc).isoformat(),
            "hod_comment": approval.comment,
            "approved_by": current_user["id"]
        }}
    )
    
    return {"message": f"Adjustment {approval.action}d successfully", "new_status": new_status}

# Get notifications for current user
@router.get("/notifications")
async def get_notifications(
    current_user: dict = Depends(get_current_user)
):
    """Get notifications for the current user"""
    notifications = await db.notifications.find(
        {"user_id": current_user["id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    return notifications

@router.put("/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Mark a notification as read"""
    await db.notifications.update_one(
        {"id": notification_id, "user_id": current_user["id"]},
        {"$set": {"read": True}}
    )
    return {"message": "Notification marked as read"}

@router.get("/lecture-adjustments", response_model=List[LectureAdjustmentResponse])
async def get_lecture_adjustments(
    date: Optional[str] = None,
    branch: Optional[str] = None,
    lecturer_id: Optional[str] = None,
    status: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    query = {}
    if date:
        query["date"] = date
    if branch:
        query["branch"] = branch
    if lecturer_id:
        query["$or"] = [
            {"original_lecturer_id": lecturer_id},
            {"substitute_lecturer_id": lecturer_id}
        ]
    if status:
        query["status"] = status
    
    # Vertical scoping — only for Super Admin
    vertical_id = current_user.get("vertical_id")
    if vertical_id and current_user["role"] == UserRole.SUPER_ADMIN:
        v_depts = await db.departments.distinct("name", {"vertical_id": vertical_id})
        if v_depts and not branch:
            query["branch"] = {"$in": v_depts}

    # Role-based filtering
    if current_user["role"] == UserRole.HOD:
        query["branch"] = current_user["department"]
    elif current_user["role"] == UserRole.LECTURER:
        query["$or"] = [
            {"original_lecturer_id": current_user["id"]},
            {"substitute_lecturer_id": current_user["id"]}
        ]
    
    adjustments = await db.lecture_adjustments.find(query, {"_id": 0}).to_list(100)
    
    if not adjustments:
        return []
    
    # Batch fetch: Collect all unique lecturer IDs and subject IDs
    lecturer_ids = set()
    subject_ids = set()
    for adj in adjustments:
        lecturer_ids.add(adj["original_lecturer_id"])
        lecturer_ids.add(adj["substitute_lecturer_id"])
        subject_ids.add(adj["subject_id"])
    
    # Batch query for lecturers
    lecturers = await db.users.find({"id": {"$in": list(lecturer_ids)}}, {"_id": 0}).to_list(200)
    lecturers_map = {l["id"]: l for l in lecturers}
    
    # Batch query for subjects
    subjects = await db.subjects.find({"id": {"$in": list(subject_ids)}}, {"_id": 0}).to_list(100)
    subjects_map = {s["id"]: s for s in subjects}
    
    result = []
    for adj in adjustments:
        original_lecturer = lecturers_map.get(adj["original_lecturer_id"])
        substitute_lecturer = lecturers_map.get(adj["substitute_lecturer_id"])
        subject = subjects_map.get(adj["subject_id"])
        
        result.append(LectureAdjustmentResponse(
            id=adj["id"],
            original_slot_id=adj["original_slot_id"],
            date=adj["date"],
            original_lecturer_id=adj["original_lecturer_id"],
            original_lecturer_name=original_lecturer["name"] if original_lecturer else "Unknown",
            substitute_lecturer_id=adj["substitute_lecturer_id"],
            substitute_lecturer_name=substitute_lecturer["name"] if substitute_lecturer else "Unknown",
            subject_name=subject["name"] if subject else "Unknown",
            branch=adj["branch"],
            year=adj["year"],
            division=adj["division"],
            slot_number=adj["slot_number"],
            reason=adj["reason"],
            status=adj["status"],
            created_by=adj["created_by"],
            created_at=adj["created_at"]
        ))
    
    return result

@router.put("/lecture-adjustments/{adjustment_id}/approve")
async def approve_lecture_adjustment(
    adjustment_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    result = await db.lecture_adjustments.update_one(
        {"id": adjustment_id},
        {"$set": {"status": "approved", "approved_by": current_user["id"], "approved_at": datetime.now(timezone.utc).isoformat()}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Adjustment not found")
    return {"message": "Adjustment approved"}

@router.put("/lecture-adjustments/{adjustment_id}/reject")
async def reject_lecture_adjustment(
    adjustment_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    result = await db.lecture_adjustments.update_one(
        {"id": adjustment_id},
        {"$set": {"status": "rejected", "rejected_by": current_user["id"], "rejected_at": datetime.now(timezone.utc).isoformat()}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Adjustment not found")
    return {"message": "Adjustment rejected"}

@router.delete("/lecture-adjustments/{adjustment_id}")
async def delete_lecture_adjustment(
    adjustment_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    result = await db.lecture_adjustments.delete_one({"id": adjustment_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Adjustment not found")
    return {"message": "Adjustment deleted"}
