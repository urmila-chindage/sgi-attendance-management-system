from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
from datetime import datetime, timezone
import asyncio, logging, uuid

from database import db
from auth import get_current_user, check_role
from models.schemas import (
    UserRole, VoiceCallCreate, VoiceCallResponse, VoiceNotificationSettings
)

from pydantic import BaseModel
from enum import Enum

router = APIRouter()

# ==================== VOICE NOTIFICATION SYSTEM (MOCKED) ====================

import asyncio
from datetime import time as dt_time

# Voice Notification Models
class VoiceCallType(str, Enum):
    ABSENCE_NOTIFICATION = "absence_notification"
    ATTENDANCE_REMINDER = "attendance_reminder"

class VoiceCallStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    MOCKED = "mocked"

class VoiceCallCreate(BaseModel):
    call_type: str
    recipient_id: str
    recipient_type: str  # student, parent, lecturer
    phone_number: str
    message_english: str
    message_hindi: str
    related_date: Optional[str] = None
    related_slot: Optional[int] = None

class VoiceCallResponse(BaseModel):
    id: str
    call_type: str
    recipient_id: str
    recipient_name: str
    recipient_type: str
    phone_number: str
    message_english: str
    message_hindi: str
    related_date: Optional[str] = None
    related_slot: Optional[int] = None
    status: str
    call_duration: Optional[int] = None
    created_at: str
    completed_at: Optional[str] = None
    is_mocked: bool = True

class VoiceNotificationSettings(BaseModel):
    absence_calls_enabled: bool = True
    reminder_calls_enabled: bool = True
    end_of_day_time: str = "17:30"  # 5:30 PM IST
    reminder_delay_minutes: int = 15
    call_language: str = "both"  # english, hindi, both

# MOCKED Voice Call Service
class MockedVoiceService:
    """
    Mocked voice call service for development/testing.
    Logs all calls instead of making real calls.
    Ready to be replaced with Twilio + ElevenLabs integration.
    """
    
    @staticmethod
    async def make_call(
        phone_number: str,
        message_english: str,
        message_hindi: str,
        language: str = "both"
    ) -> dict:
        """
        MOCKED: Simulates making a voice call.
        In production, this would use Twilio to call and ElevenLabs for TTS.
        """
        # Simulate call delay
        await asyncio.sleep(0.5)
        
        # Log the call
        logging.info(f"[MOCKED CALL] To: {phone_number}")
        logging.info(f"[MOCKED CALL] English: {message_english}")
        logging.info(f"[MOCKED CALL] Hindi: {message_hindi}")
        
        return {
            "success": True,
            "is_mocked": True,
            "call_duration": 30,  # Simulated 30 second call
            "message": "Call logged (MOCKED MODE - No actual call made)"
        }

mocked_voice_service = MockedVoiceService()

# Voice Notification Endpoints

@router.get("/voice-notifications/settings")
async def get_voice_settings(
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.PRINCIPAL, UserRole.HOD]))
):
    """Get voice notification settings"""
    settings = await db.voice_settings.find_one({}, {"_id": 0})
    if not settings:
        # Return default settings
        return VoiceNotificationSettings().dict()
    return settings

@router.put("/voice-notifications/settings")
async def update_voice_settings(
    settings: VoiceNotificationSettings,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Update voice notification settings"""
    settings_dict = settings.dict()
    settings_dict["updated_by"] = current_user["id"]
    settings_dict["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.voice_settings.update_one(
        {},
        {"$set": settings_dict},
        upsert=True
    )
    return {"message": "Settings updated successfully"}

@router.get("/voice-notifications/calls", response_model=List[VoiceCallResponse])
async def get_voice_calls(
    call_type: Optional[str] = None,
    status: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    limit: int = 50,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.PRINCIPAL, UserRole.HOD]))
):
    """Get voice call history"""
    query = {}
    if call_type:
        query["call_type"] = call_type
    if status:
        query["status"] = status
    if date_from:
        query["created_at"] = {"$gte": date_from}
    if date_to:
        if "created_at" in query:
            query["created_at"]["$lte"] = date_to
        else:
            query["created_at"] = {"$lte": date_to}
    
    calls = await db.voice_calls.find(query, {"_id": 0}).sort("created_at", -1).to_list(limit)
    
    if not calls:
        return []
    
    # Batch fetch: Collect all recipient IDs
    recipient_ids = list(set(call["recipient_id"] for call in calls))
    
    # Batch query for recipients
    recipients = await db.users.find({"id": {"$in": recipient_ids}}, {"_id": 0}).to_list(200)
    recipients_map = {r["id"]: r for r in recipients}
    
    result = []
    for call in calls:
        recipient = recipients_map.get(call["recipient_id"])
        result.append(VoiceCallResponse(
            id=call["id"],
            call_type=call["call_type"],
            recipient_id=call["recipient_id"],
            recipient_name=recipient["name"] if recipient else "Unknown",
            recipient_type=call["recipient_type"],
            phone_number=call["phone_number"],
            message_english=call["message_english"],
            message_hindi=call["message_hindi"],
            related_date=call.get("related_date"),
            related_slot=call.get("related_slot"),
            status=call["status"],
            call_duration=call.get("call_duration"),
            created_at=call["created_at"],
            completed_at=call.get("completed_at"),
            is_mocked=call.get("is_mocked", True)
        ))
    
    return result

@router.post("/voice-notifications/trigger-absence-calls")
async def trigger_absence_calls(
    date: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """
    Manually trigger absence notification calls for a specific date.
    This checks for students who were absent for the whole day.
    """
    target_date = date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    # Get settings
    settings = await db.voice_settings.find_one({}, {"_id": 0})
    if not settings:
        settings = VoiceNotificationSettings().dict()
    
    if not settings.get("absence_calls_enabled", True):
        return {"message": "Absence calls are disabled", "calls_made": 0}
    
    # Find students who were absent for all classes on this date
    all_attendance = await db.attendance.find({"date": target_date}, {"_id": 0}).to_list(10000)
    
    # Group by student
    student_attendance = {}
    for att in all_attendance:
        sid = att["student_id"]
        if sid not in student_attendance:
            student_attendance[sid] = {"present": 0, "absent": 0}
        if att["status"] == "present":
            student_attendance[sid]["present"] += 1
        else:
            student_attendance[sid]["absent"] += 1
    
    # Find students absent for ALL classes (no present at all)
    absent_all_day = [sid for sid, counts in student_attendance.items() 
                      if counts["present"] == 0 and counts["absent"] > 0]
    
    calls_made = []
    for student_id in absent_all_day:
        student = await db.users.find_one({"id": student_id}, {"_id": 0})
        if not student:
            continue
        
        student_name = student["name"]
        student_phone = student.get("phone")
        
        # Create call record for student (if has phone)
        if student_phone:
            call_id = str(uuid.uuid4())
            message_en = f"Hello, this is SGI Polytechnic. {student_name} was absent for the entire day on {target_date} and did not attend any classes. Please ensure regular attendance."
            message_hi = f"नमस्ते, यह SGI पॉलिटेक्निक से है। {student_name} {target_date} को पूरे दिन अनुपस्थित रहे और किसी भी कक्षा में उपस्थित नहीं हुए। कृपया नियमित उपस्थिति सुनिश्चित करें।"
            
            # Make mocked call
            call_result = await mocked_voice_service.make_call(
                student_phone, message_en, message_hi, settings.get("call_language", "both")
            )
            
            call_doc = {
                "id": call_id,
                "call_type": VoiceCallType.ABSENCE_NOTIFICATION,
                "recipient_id": student_id,
                "recipient_type": "student",
                "phone_number": student_phone,
                "message_english": message_en,
                "message_hindi": message_hi,
                "related_date": target_date,
                "status": VoiceCallStatus.MOCKED if call_result["is_mocked"] else VoiceCallStatus.COMPLETED,
                "call_duration": call_result.get("call_duration"),
                "is_mocked": call_result["is_mocked"],
                "created_at": datetime.now(timezone.utc).isoformat(),
                "completed_at": datetime.now(timezone.utc).isoformat()
            }
            await db.voice_calls.insert_one(call_doc)
            calls_made.append({"type": "student", "name": student_name, "phone": student_phone})
        
        # Find parent and call them too
        parent = await db.users.find_one({"ward_id": student_id, "role": UserRole.PARENT}, {"_id": 0})
        if parent and parent.get("phone"):
            call_id = str(uuid.uuid4())
            message_en = f"Hello, this is SGI Polytechnic. Your ward {student_name} was absent for the entire day on {target_date} and did not attend college. Please ensure regular attendance."
            message_hi = f"नमस्ते, यह SGI पॉलिटेक्निक से है। आपके वार्ड {student_name} {target_date} को पूरे दिन अनुपस्थित रहे और कॉलेज नहीं आए। कृपया नियमित उपस्थिति सुनिश्चित करें।"
            
            call_result = await mocked_voice_service.make_call(
                parent["phone"], message_en, message_hi, settings.get("call_language", "both")
            )
            
            call_doc = {
                "id": call_id,
                "call_type": VoiceCallType.ABSENCE_NOTIFICATION,
                "recipient_id": parent["id"],
                "recipient_type": "parent",
                "phone_number": parent["phone"],
                "message_english": message_en,
                "message_hindi": message_hi,
                "related_date": target_date,
                "related_student_id": student_id,
                "related_student_name": student_name,
                "status": VoiceCallStatus.MOCKED if call_result["is_mocked"] else VoiceCallStatus.COMPLETED,
                "call_duration": call_result.get("call_duration"),
                "is_mocked": call_result["is_mocked"],
                "created_at": datetime.now(timezone.utc).isoformat(),
                "completed_at": datetime.now(timezone.utc).isoformat()
            }
            await db.voice_calls.insert_one(call_doc)
            calls_made.append({"type": "parent", "name": parent["name"], "phone": parent["phone"], "ward": student_name})
    
    return {
        "message": f"Absence calls triggered for {target_date}",
        "students_absent_all_day": len(absent_all_day),
        "calls_made": len(calls_made),
        "call_details": calls_made,
        "is_mocked": True
    }

@router.post("/voice-notifications/trigger-attendance-reminder")
async def trigger_attendance_reminder(
    slot_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD, UserRole.LECTURER]))
):
    """
    Manually trigger attendance reminder for a lecturer who hasn't marked attendance.
    """
    # Get the timetable slot
    slot = await db.timetable.find_one({"id": slot_id}, {"_id": 0})
    if not slot:
        raise HTTPException(status_code=404, detail="Timetable slot not found")
    
    # Get lecturer
    lecturer = await db.users.find_one({"id": slot["lecturer_id"]}, {"_id": 0})
    if not lecturer:
        raise HTTPException(status_code=404, detail="Lecturer not found")
    
    if not lecturer.get("phone"):
        return {"message": "Lecturer has no phone number registered", "call_made": False}
    
    # Get subject
    subject = await db.subjects.find_one({"id": slot["subject_id"]}, {"_id": 0})
    subject_name = subject["name"] if subject else "Unknown Subject"
    
    call_id = str(uuid.uuid4())
    message_en = f"Hello {lecturer['name']}, this is a reminder from SGI Polytechnic. You have not marked attendance for {subject_name}, Slot {slot['slot_number']}. If you have completed the lecture, please mark the attendance."
    message_hi = f"नमस्ते {lecturer['name']}, यह SGI पॉलिटेक्निक से एक रिमाइंडर है। आपने {subject_name}, स्लॉट {slot['slot_number']} के लिए उपस्थिति नहीं लगाई है। यदि आपने लेक्चर पूरा कर लिया है, तो कृपया उपस्थिति लगाएं।"
    
    # Get settings
    settings = await db.voice_settings.find_one({}, {"_id": 0})
    language = settings.get("call_language", "both") if settings else "both"
    
    call_result = await mocked_voice_service.make_call(
        lecturer["phone"], message_en, message_hi, language
    )
    
    call_doc = {
        "id": call_id,
        "call_type": VoiceCallType.ATTENDANCE_REMINDER,
        "recipient_id": lecturer["id"],
        "recipient_type": "lecturer",
        "phone_number": lecturer["phone"],
        "message_english": message_en,
        "message_hindi": message_hi,
        "related_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "related_slot": slot["slot_number"],
        "related_slot_id": slot_id,
        "related_subject": subject_name,
        "status": VoiceCallStatus.MOCKED if call_result["is_mocked"] else VoiceCallStatus.COMPLETED,
        "call_duration": call_result.get("call_duration"),
        "is_mocked": call_result["is_mocked"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "completed_at": datetime.now(timezone.utc).isoformat()
    }
    await db.voice_calls.insert_one(call_doc)
    
    return {
        "message": "Attendance reminder call triggered",
        "lecturer": lecturer["name"],
        "phone": lecturer["phone"],
        "subject": subject_name,
        "slot": slot["slot_number"],
        "is_mocked": True
    }

@router.get("/voice-notifications/pending-reminders")
async def get_pending_reminders(
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.PRINCIPAL, UserRole.HOD]))
):
    """
    Get list of lecturers who haven't marked attendance for completed slots.
    Shows which reminders would be sent.
    """
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    ist = pytz.timezone('Asia/Kolkata')
    now_ist = datetime.now(ist)
    current_time = now_ist.strftime("%H:%M")
    current_day = now_ist.weekday()  # 0=Monday
    
    # Get all slots for today
    slots = await db.timetable.find({"day_of_week": current_day}, {"_id": 0}).to_list(100)
    
    pending_reminders = []
    for slot in slots:
        slot_end_time = SLOT_TIMES.get(slot["slot_number"], ("", ""))[1]
        if not slot_end_time:
            continue
        
        # Check if slot has ended (add 15 min delay)
        slot_end_dt = datetime.strptime(slot_end_time, "%H:%M")
        reminder_time = (slot_end_dt + timedelta(minutes=15)).strftime("%H:%M")
        
        if current_time < reminder_time:
            continue  # Slot hasn't ended + 15 min
        
        # Check if attendance is marked for this slot today
        attendance_count = await db.attendance.count_documents({
            "slot_id": slot["id"],
            "date": today
        })
        
        if attendance_count == 0:
            # No attendance marked - this lecturer needs a reminder
            lecturer = await db.users.find_one({"id": slot["lecturer_id"]}, {"_id": 0})
            subject = await db.subjects.find_one({"id": slot["subject_id"]}, {"_id": 0})
            
            pending_reminders.append({
                "slot_id": slot["id"],
                "slot_number": slot["slot_number"],
                "slot_end_time": slot_end_time,
                "reminder_due_time": reminder_time,
                "lecturer_id": slot["lecturer_id"],
                "lecturer_name": lecturer["name"] if lecturer else "Unknown",
                "lecturer_phone": lecturer.get("phone") if lecturer else None,
                "subject_name": subject["name"] if subject else "Unknown",
                "branch": slot["branch"],
                "year": slot["year"],
                "division": slot["division"]
            })
    
    return {
        "date": today,
        "current_time_ist": current_time,
        "pending_reminders": pending_reminders,
        "total_pending": len(pending_reminders)
    }

@router.get("/voice-notifications/absent-today")
async def get_absent_students_today(
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.PRINCIPAL, UserRole.HOD]))
):
    """
    Get list of students absent for the whole day (would receive absence calls).
    """
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    # Get all attendance for today
    all_attendance = await db.attendance.find({"date": today}, {"_id": 0}).to_list(10000)
    
    # Group by student
    student_attendance = {}
    for att in all_attendance:
        sid = att["student_id"]
        if sid not in student_attendance:
            student_attendance[sid] = {"present": 0, "absent": 0, "total": 0}
        student_attendance[sid]["total"] += 1
        if att["status"] == "present":
            student_attendance[sid]["present"] += 1
        else:
            student_attendance[sid]["absent"] += 1
    
    # Find students absent for ALL classes
    absent_all_day = []
    for sid, counts in student_attendance.items():
        if counts["present"] == 0 and counts["absent"] > 0:
            student = await db.users.find_one({"id": sid}, {"_id": 0, "password": 0})
            if student:
                parent = await db.users.find_one({"ward_id": sid, "role": UserRole.PARENT}, {"_id": 0, "password": 0})
                absent_all_day.append({
                    "student_id": sid,
                    "student_name": student["name"],
                    "student_phone": student.get("phone"),
                    "student_email": student["email"],
                    "department": student.get("department"),
                    "year": student.get("year"),
                    "division": student.get("division"),
                    "classes_missed": counts["absent"],
                    "parent_name": parent["name"] if parent else None,
                    "parent_phone": parent.get("phone") if parent else None
                })
    
    return {
        "date": today,
        "students_absent_all_day": absent_all_day,
        "total_absent": len(absent_all_day),
        "note": "These students/parents would receive absence notification calls at 5:30 PM IST"
    }

@router.delete("/voice-notifications/calls/{call_id}")
async def delete_voice_call(
    call_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Delete a voice call record"""
    result = await db.voice_calls.delete_one({"id": call_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Call record not found")
    return {"message": "Call record deleted"}
