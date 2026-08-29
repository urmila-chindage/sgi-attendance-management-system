from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
from enum import Enum


class UserRole:
    SUPER_ADMIN = "super_admin"
    INSTITUTE_ADMIN = "institute_admin"
    PRINCIPAL = "principal"
    HOD = "hod"
    LECTURER = "lecturer"
    STUDENT = "student"
    PARENT = "parent"

ADMIN_ROLES = [UserRole.SUPER_ADMIN]
MANAGEMENT_ROLES = [UserRole.SUPER_ADMIN, UserRole.INSTITUTE_ADMIN, UserRole.PRINCIPAL, UserRole.HOD]
VIEW_ALL_ROLES = [UserRole.SUPER_ADMIN, UserRole.INSTITUTE_ADMIN, UserRole.PRINCIPAL]


class UserBase(BaseModel):
    email: EmailStr
    name: str
    role: str
    department: Optional[str] = None
    phone: Optional[str] = None

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str
    role: str
    department: Optional[str] = None
    phone: Optional[str] = None
    enrollment_no: Optional[str] = None
    roll_number: Optional[str] = None
    batch: Optional[str] = None
    year: Optional[int] = None
    division: Optional[str] = None
    parent_email: Optional[str] = None

class UserLogin(BaseModel):
    email: str  # Accepts email or PRN
    password: str
    role: str
    vertical_id: Optional[str] = None

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: str
    department: Optional[str] = None
    additional_departments: Optional[List[str]] = None
    phone: Optional[str] = None
    enrollment_no: Optional[str] = None
    roll_number: Optional[str] = None
    batch: Optional[str] = None
    year: Optional[int] = None
    division: Optional[str] = None
    parent_email: Optional[str] = None
    ward_id: Optional[str] = None
    profile_completed: Optional[bool] = False
    vertical_id: Optional[str] = None
    vertical_name: Optional[str] = None
    last_login_at: Optional[str] = None

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class ClassSubjectCreate(BaseModel):
    name: str
    code: str
    subject_type: str
    credits: int = 3

class ClassCreate(BaseModel):
    branch: str
    year: int
    division: str
    section: Optional[str] = None
    subjects: Optional[List[ClassSubjectCreate]] = None
    coordinator_id: Optional[str] = None
    practical_batch_count: int = 3

class ClassSubjectResponse(BaseModel):
    id: str
    name: str
    code: str
    subject_type: str
    credits: int

class ClassResponse(BaseModel):
    id: str
    branch: str
    year: int
    division: str
    section: Optional[str] = None
    student_count: int = 0
    subjects: List[ClassSubjectResponse] = []
    coordinator_id: Optional[str] = None
    coordinator_name: Optional[str] = None
    coordinator_email: Optional[str] = None
    coordinator_phone: Optional[str] = None
    practical_batch_count: int = 3

class ClassBatchCreate(BaseModel):
    name: str
    class_id: str
    student_ids: List[str]

class ClassBatchResponse(BaseModel):
    id: str
    name: str
    class_id: str
    class_name: str
    student_count: int
    students: List[dict] = []
    created_at: str

class SubjectCreate(BaseModel):
    name: str
    code: str
    branch: str
    year: int
    subject_type: str
    credits: int = 3

class SubjectResponse(BaseModel):
    id: str
    name: str
    code: str
    branch: str
    year: int
    subject_type: str
    credits: Optional[int] = 3

class InfrastructureType(str, Enum):
    CLASSROOM = "classroom"
    LABORATORY = "laboratory"
    TUTORIAL_ROOM = "tutorial_room"
    WORKSHOP = "workshop"
    DRAWING_HALL = "drawing_hall"

class InfrastructureCreate(BaseModel):
    name: str
    room_type: str
    building: Optional[str] = None
    floor: Optional[int] = None
    capacity: int = 60
    has_projector: bool = False
    has_ac: bool = False
    department: Optional[str] = None

class InfrastructureResponse(BaseModel):
    id: str
    name: str
    room_type: str
    building: Optional[str] = None
    floor: Optional[int] = None
    capacity: int
    has_projector: bool
    has_ac: bool
    department: Optional[str] = None
    is_available: bool = True
    created_at: str

class LectureAdjustmentCreate(BaseModel):
    original_slot_id: str
    date: str
    substitute_lecturer_id: str
    reason: str

class LectureAdjustmentResponse(BaseModel):
    id: str
    original_slot_id: str
    date: str
    original_lecturer_id: str
    original_lecturer_name: str
    substitute_lecturer_id: str
    substitute_lecturer_name: str
    subject_name: str
    branch: str
    year: int
    division: str
    slot_number: int
    reason: str
    status: str
    created_by: str
    created_at: str

class SpecialEventType(str, Enum):
    SEMINAR = "seminar"
    EXPERT_LECTURE = "expert_lecture"
    WORKSHOP = "workshop"
    COLLEGE_EVENT = "college_event"
    INDUSTRIAL_VISIT = "industrial_visit"
    OTHER = "other"

class SpecialEventCreate(BaseModel):
    title: str
    event_type: str
    date: str
    slot_numbers: List[int]
    branch: Optional[str] = None
    year: Optional[int] = None
    division: Optional[str] = None
    room_id: Optional[str] = None
    speaker_name: Optional[str] = None
    description: Optional[str] = None
    replaces_regular_lecture: bool = True
    attendance_required: bool = True
    photo_filename: Optional[str] = None

class SpecialEventResponse(BaseModel):
    id: str
    title: str
    event_type: str
    date: str
    slot_numbers: List[int]
    branch: Optional[str] = None
    year: Optional[int] = None
    division: Optional[str] = None
    room_id: Optional[str] = None
    room_name: Optional[str] = None
    speaker_name: Optional[str] = None
    description: Optional[str] = None
    replaces_regular_lecture: bool
    attendance_required: bool
    created_by: str
    created_by_name: str
    created_at: str
    photo_filename: Optional[str] = None

class TimetableSlotCreate(BaseModel):
    branch: str
    year: int
    division: str
    day_of_week: int
    slot_number: int
    subject_id: str
    lecturer_id: str
    room_id: Optional[str] = None
    batch: Optional[str] = None

class TimetableSlotResponse(BaseModel):
    id: str
    branch: str
    year: int
    division: str
    day_of_week: int
    slot_number: int
    subject_id: str
    subject_name: str
    subject_type: str
    lecturer_id: str
    lecturer_name: str
    lecturer_department: Optional[str] = None
    room: Optional[str] = None
    start_time: str
    end_time: str
    batch: Optional[str] = None
    is_adjusted: Optional[bool] = False
    original_lecturer_id: Optional[str] = None
    original_lecturer_name: Optional[str] = None
    substitute_lecturer_id: Optional[str] = None
    substitute_lecturer_name: Optional[str] = None
    adjustment_id: Optional[str] = None

class AttendanceCreate(BaseModel):
    student_id: str
    subject_id: str
    date: str
    slot_number: int
    status: str

class AttendanceBulkCreate(BaseModel):
    subject_id: str
    date: str
    slot_number: int
    branch: str
    year: int
    division: str
    batch: Optional[str] = None
    merged_slots: Optional[List[int]] = None
    attendance: List[dict]

class AttendanceResponse(BaseModel):
    id: str
    student_id: str
    student_name: str
    subject_id: str
    subject_name: str
    date: str
    slot_number: int
    status: str
    marked_by: str
    marked_at: str

class MarksCreate(BaseModel):
    student_id: str
    subject_id: str
    ct1_marks: Optional[float] = None
    ct2_marks: Optional[float] = None
    max_marks: float = 20

class MarksBulkCreate(BaseModel):
    subject_id: str
    branch: str
    year: int
    division: str
    marks: List[dict]

class MarksResponse(BaseModel):
    id: str
    student_id: str
    student_name: str
    enrollment_no: str
    subject_id: str
    subject_name: str
    ct1_marks: Optional[float] = None
    ct2_marks: Optional[float] = None
    max_marks: float

class TestCreate(BaseModel):
    test_name: str
    date: str
    min_marks: float = 0
    max_marks: float
    branch: str
    year: int
    division: str
    subject_id: Optional[str] = None

class TestResponse(BaseModel):
    id: str
    test_name: str
    date: str
    min_marks: float
    max_marks: float
    branch: str
    year: int
    division: str
    subject_id: Optional[str] = None
    subject_name: Optional[str] = None
    created_by: str
    created_by_name: str
    created_at: str
    is_finalized: bool = False

class TestMarksEntry(BaseModel):
    test_id: str
    marks: List[dict]

class TestMarksResponse(BaseModel):
    student_id: str
    student_name: str
    enrollment_no: str
    roll_number: Optional[str] = None
    obtained_marks: Optional[float] = None

class DashboardStats(BaseModel):
    total_students: int
    total_lecturers: int
    total_classes: int
    today_attendance_percentage: float
    branches: List[dict]

class InviteCreate(BaseModel):
    email: EmailStr
    role: str
    department: Optional[str] = None
    year: Optional[int] = None
    division: Optional[str] = None

class InviteResponse(BaseModel):
    id: str
    email: str
    role: str
    department: Optional[str] = None
    year: Optional[int] = None
    division: Optional[str] = None
    invite_code: str
    status: str
    created_at: str
    expires_at: str
    created_by: str

class InviteRegister(BaseModel):
    invite_code: str
    name: str
    password: str
    phone: Optional[str] = None
    enrollment_no: Optional[str] = None
    parent_email: Optional[str] = None

class NoticeAttachment(BaseModel):
    id: str
    filename: str
    original_filename: str
    file_type: str
    file_size: int
    mime_type: str

class NoticeCreate(BaseModel):
    title: str
    content: str
    target_audience: List[str]
    department: Optional[str] = None
    priority: str = "normal"
    attachments: List[NoticeAttachment] = []

class NoticeResponse(BaseModel):
    id: str
    title: str
    content: str
    target_audience: List[str]
    department: Optional[str] = None
    priority: str
    created_by: str
    created_by_name: str
    created_at: str
    read_by: List[str] = []
    attachments: List[NoticeAttachment] = []

class MentorBatchCreate(BaseModel):
    name: str
    branch: str
    year: int
    division: str
    mentor_id: str
    student_ids: List[str]
    class_batch_id: Optional[str] = None

class MentorBatchUpdate(BaseModel):
    name: Optional[str] = None
    mentor_id: Optional[str] = None
    student_ids: Optional[List[str]] = None

class MentorBatchResponse(BaseModel):
    id: str
    name: str
    branch: str
    year: int
    division: str
    mentor_id: str
    mentor_name: str
    mentor_email: str
    mentor_phone: Optional[str] = None
    student_count: int = 0
    students: List[dict]
    class_batch_id: Optional[str] = None
    created_at: str

class MentorMeetingCreate(BaseModel):
    batch_id: str
    title: str
    description: Optional[str] = None
    meeting_date: str
    duration_minutes: int = 30
    attendee_ids: List[str] = []
    notes: Optional[str] = None

class MentorMeetingResponse(BaseModel):
    id: str
    batch_id: str
    batch_name: str
    mentor_id: str
    mentor_name: str
    title: str
    description: Optional[str] = None
    meeting_date: str
    duration_minutes: int
    attendee_count: int
    total_students: int
    attendees: List[dict] = []
    notes: Optional[str] = None
    created_at: str

class UserAccountCreate(BaseModel):
    email: EmailStr
    name: str
    role: str
    department: Optional[str] = None
    phone: Optional[str] = None

class StaffUpdateRequest(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    department: Optional[str] = None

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
    recipient_type: str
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
    end_of_day_time: str = "17:30"
    reminder_delay_minutes: int = 15
    call_language: str = "both"
