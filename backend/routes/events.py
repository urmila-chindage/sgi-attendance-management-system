from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from fastapi.responses import FileResponse
from typing import List, Optional
from datetime import datetime, timezone
from pathlib import Path
import uuid, shutil

from database import db
from auth import get_current_user, check_role
from models.schemas import UserRole, SpecialEventCreate, SpecialEventResponse

router = APIRouter()
ROOT_DIR = Path(__file__).parent.parent

# ==================== SPECIAL EVENTS ====================

# Event photo uploads directory
EVENT_UPLOADS_DIR = Path("/app/backend/uploads/events")
EVENT_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

@router.post("/special-events/upload-photo")
async def upload_event_photo(
    file: UploadFile = File(...),
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD, UserRole.LECTURER]))
):
    """Upload a photo for an event"""
    allowed_types = ['image/jpeg', 'image/png', 'image/webp', 'image/gif']
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Only image files (JPG, PNG, WebP, GIF) are allowed")
    
    # Max 5MB
    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File size must be less than 5MB")
    
    # Generate unique filename
    ext = Path(file.filename).suffix.lower() if file.filename else '.jpg'
    if ext not in ['.jpg', '.jpeg', '.png', '.webp', '.gif']:
        ext = '.jpg'
    filename = f"{uuid.uuid4()}{ext}"
    
    # Save file
    file_path = EVENT_UPLOADS_DIR / filename
    with open(file_path, "wb") as f:
        f.write(content)
    
    return {
        "filename": filename,
        "original_filename": file.filename
    }

@router.get("/special-events/photo/{filename}")
async def get_event_photo(filename: str):
    """Serve event photo"""
    file_path = EVENT_UPLOADS_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Photo not found")
    
    # Determine content type
    ext = Path(filename).suffix.lower()
    content_types = {
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.png': 'image/png',
        '.webp': 'image/webp',
        '.gif': 'image/gif'
    }
    content_type = content_types.get(ext, 'image/jpeg')
    
    return FileResponse(file_path, media_type=content_type)

@router.post("/special-events", response_model=SpecialEventResponse)
async def create_special_event(
    event_data: SpecialEventCreate,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD, UserRole.LECTURER]))
):
    # Verify room if provided
    room_name = None
    if event_data.room_id:
        room = await db.infrastructure.find_one({"id": event_data.room_id}, {"_id": 0})
        if room:
            room_name = room["name"]
    
    event_id = str(uuid.uuid4())
    event_doc = {
        "id": event_id,
        "title": event_data.title,
        "event_type": event_data.event_type,
        "date": event_data.date,
        "slot_numbers": event_data.slot_numbers,
        "branch": event_data.branch,
        "year": event_data.year,
        "division": event_data.division,
        "room_id": event_data.room_id,
        "speaker_name": event_data.speaker_name,
        "description": event_data.description,
        "replaces_regular_lecture": event_data.replaces_regular_lecture,
        "attendance_required": event_data.attendance_required,
        "photo_filename": event_data.photo_filename,
        "created_by": current_user["id"],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.special_events.insert_one(event_doc)
    
    return SpecialEventResponse(
        id=event_id,
        title=event_data.title,
        event_type=event_data.event_type,
        date=event_data.date,
        slot_numbers=event_data.slot_numbers,
        branch=event_data.branch,
        year=event_data.year,
        division=event_data.division,
        room_id=event_data.room_id,
        room_name=room_name,
        speaker_name=event_data.speaker_name,
        description=event_data.description,
        replaces_regular_lecture=event_data.replaces_regular_lecture,
        attendance_required=event_data.attendance_required,
        created_by=current_user["id"],
        created_by_name=current_user["name"],
        created_at=event_doc["created_at"],
        photo_filename=event_data.photo_filename
    )

@router.get("/special-events", response_model=List[SpecialEventResponse])
async def get_special_events(
    date: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    branch: Optional[str] = None,
    event_type: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    query = {}
    if date:
        query["date"] = date
    if date_from and date_to:
        query["date"] = {"$gte": date_from, "$lte": date_to}
    elif date_from:
        query["date"] = {"$gte": date_from}
    elif date_to:
        query["date"] = {"$lte": date_to}
    if branch:
        query["$or"] = [{"branch": branch}, {"branch": None}]
    if event_type:
        query["event_type"] = event_type
    
    # Role-based filtering
    if current_user["role"] == UserRole.HOD:
        if "branch" not in query:
            query["$or"] = [{"branch": current_user["department"]}, {"branch": None}]
    elif current_user["role"] == UserRole.STUDENT:
        query["$or"] = [
            {"branch": current_user.get("department"), "year": current_user.get("year")},
            {"branch": None}  # Institute-wide events
        ]
    
    # Vertical scoping for super_admin
    vertical_id = current_user.get("vertical_id")
    if vertical_id and current_user["role"] == UserRole.SUPER_ADMIN:
        v_depts = await db.departments.distinct("name", {"vertical_id": vertical_id})
        query["$or"] = [{"branch": {"$in": v_depts}}, {"branch": None}]

    events = await db.special_events.find(query, {"_id": 0}).to_list(100)
    
    result = []
    for event in events:
        creator = await db.users.find_one({"id": event["created_by"]}, {"_id": 0})
        room = await db.infrastructure.find_one({"id": event.get("room_id")}, {"_id": 0}) if event.get("room_id") else None
        
        result.append(SpecialEventResponse(
            id=event["id"],
            title=event["title"],
            event_type=event["event_type"],
            date=event["date"],
            slot_numbers=event["slot_numbers"],
            branch=event.get("branch"),
            year=event.get("year"),
            division=event.get("division"),
            room_id=event.get("room_id"),
            room_name=room["name"] if room else None,
            speaker_name=event.get("speaker_name"),
            description=event.get("description"),
            replaces_regular_lecture=event.get("replaces_regular_lecture", True),
            attendance_required=event.get("attendance_required", True),
            created_by=event["created_by"],
            created_by_name=creator["name"] if creator else "Unknown",
            created_at=event["created_at"],
            photo_filename=event.get("photo_filename")
        ))
    
    return result

@router.get("/special-events/{event_id}", response_model=SpecialEventResponse)
async def get_special_event(
    event_id: str,
    current_user: dict = Depends(get_current_user)
):
    event = await db.special_events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    creator = await db.users.find_one({"id": event["created_by"]}, {"_id": 0})
    room = await db.infrastructure.find_one({"id": event.get("room_id")}, {"_id": 0}) if event.get("room_id") else None
    
    return SpecialEventResponse(
        id=event["id"],
        title=event["title"],
        event_type=event["event_type"],
        date=event["date"],
        slot_numbers=event["slot_numbers"],
        branch=event.get("branch"),
        year=event.get("year"),
        division=event.get("division"),
        room_id=event.get("room_id"),
        room_name=room["name"] if room else None,
        speaker_name=event.get("speaker_name"),
        description=event.get("description"),
        replaces_regular_lecture=event.get("replaces_regular_lecture", True),
        attendance_required=event.get("attendance_required", True),
        created_by=event["created_by"],
        created_by_name=creator["name"] if creator else "Unknown",
        created_at=event["created_at"],
        photo_filename=event.get("photo_filename")
    )

@router.delete("/special-events/{event_id}")
async def delete_special_event(
    event_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD, UserRole.LECTURER]))
):
    event = await db.special_events.find_one({"id": event_id}, {"_id": 0})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    # Only allow creator or HOD/Principal to delete
    if current_user["role"] == UserRole.LECTURER and event["created_by"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="You can only delete events you created")
    
    await db.special_events.delete_one({"id": event_id})
    return {"message": "Event deleted"}

# Get effective timetable for a specific date (considering adjustments and events)
@router.get("/timetable/effective")
async def get_effective_timetable(
    date: str,
    branch: str,
    year: int,
    division: str,
    current_user: dict = Depends(get_current_user)
):
    # Get day of week from date
    from datetime import datetime as dt
    date_obj = dt.strptime(date, "%Y-%m-%d")
    day_of_week = date_obj.weekday()
    
    # Get regular timetable for this day
    regular_slots = await db.timetable.find({
        "branch": branch,
        "year": year,
        "division": division,
        "day_of_week": day_of_week
    }, {"_id": 0}).to_list(10)
    
    # Get adjustments for this date
    adjustments = await db.lecture_adjustments.find({
        "date": date,
        "branch": branch,
        "year": year,
        "division": division,
        "status": "approved"
    }, {"_id": 0}).to_list(10)
    adjustment_by_slot = {adj["slot_number"]: adj for adj in adjustments}
    
    # Get special events for this date
    events = await db.special_events.find({
        "date": date,
        "$or": [
            {"branch": branch, "year": year},
            {"branch": branch, "year": None},
            {"branch": None}  # Institute-wide
        ]
    }, {"_id": 0}).to_list(10)
    event_slots = set()
    for event in events:
        if event.get("replaces_regular_lecture", True):
            for slot in event.get("slot_numbers", []):
                event_slots.add(slot)
    
    # Build effective timetable
    effective = []
    for slot in regular_slots:
        slot_num = slot["slot_number"]
        
        # Check if slot is replaced by an event
        if slot_num in event_slots:
            # Find the event
            for event in events:
                if slot_num in event.get("slot_numbers", []):
                    effective.append({
                        "slot_number": slot_num,
                        "type": "event",
                        "event_id": event["id"],
                        "event_title": event["title"],
                        "event_type": event["event_type"],
                        "attendance_required": event.get("attendance_required", True)
                    })
                    break
        # Check if there's an adjustment
        elif slot_num in adjustment_by_slot:
            adj = adjustment_by_slot[slot_num]
            substitute = await db.users.find_one({"id": adj["substitute_lecturer_id"]}, {"_id": 0})
            subject = await db.subjects.find_one({"id": adj["subject_id"]}, {"_id": 0})
            effective.append({
                "slot_number": slot_num,
                "type": "adjusted",
                "original_slot_id": slot["id"],
                "subject_id": slot["subject_id"],
                "subject_name": subject["name"] if subject else "Unknown",
                "lecturer_id": adj["substitute_lecturer_id"],
                "lecturer_name": substitute["name"] if substitute else "Unknown",
                "adjustment_reason": adj["reason"],
                "original_lecturer_id": adj["original_lecturer_id"]
            })
        else:
            # Regular slot
            lecturer = await db.users.find_one({"id": slot["lecturer_id"]}, {"_id": 0})
            subject = await db.subjects.find_one({"id": slot["subject_id"]}, {"_id": 0})
            room = await db.infrastructure.find_one({"id": slot.get("room_id")}, {"_id": 0}) if slot.get("room_id") else None
            effective.append({
                "slot_number": slot_num,
                "type": "regular",
                "slot_id": slot["id"],
                "subject_id": slot["subject_id"],
                "subject_name": subject["name"] if subject else "Unknown",
                "subject_type": subject["subject_type"] if subject else "theory",
                "lecturer_id": slot["lecturer_id"],
                "lecturer_name": lecturer["name"] if lecturer else "Unknown",
                "room_id": slot.get("room_id"),
                "room_name": room["name"] if room else None
            })
    
    # Add events that don't replace regular lectures (additional events)
    for event in events:
        if not event.get("replaces_regular_lecture", True):
            for slot_num in event.get("slot_numbers", []):
                effective.append({
                    "slot_number": slot_num,
                    "type": "additional_event",
                    "event_id": event["id"],
                    "event_title": event["title"],
                    "event_type": event["event_type"]
                })
    
    # Sort by slot number
    effective.sort(key=lambda x: x["slot_number"])
    
    return {
        "date": date,
        "branch": branch,
        "year": year,
        "division": division,
        "day_of_week": day_of_week,
        "slots": effective,
        "events": events
    }
