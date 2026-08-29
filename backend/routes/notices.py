from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from fastapi.responses import FileResponse
from typing import List, Optional
from datetime import datetime, timezone
from pathlib import Path
import uuid, os, shutil

from database import db
from auth import get_current_user, check_role
from models.schemas import UserRole, NoticeCreate, NoticeResponse, NoticeAttachment

router = APIRouter()
ROOT_DIR = Path(__file__).parent.parent

# ==================== NOTICE MANAGEMENT ====================

# Allowed file types for notice attachments
ALLOWED_NOTICE_FILE_TYPES = {
    'application/pdf': 'pdf',
    'application/msword': 'doc',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'docx',
    'image/jpeg': 'image',
    'image/jpg': 'image',
    'image/png': 'image',
    'image/gif': 'image',
    'image/webp': 'image',
}

# Max file size: 10MB
MAX_FILE_SIZE = 10 * 1024 * 1024

# Ensure uploads directory exists
UPLOADS_DIR = Path("/app/backend/uploads/notices")
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

@router.post("/notices/upload")
async def upload_notice_attachment(
    file: UploadFile = File(...),
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Upload a file attachment for a notice"""
    # Validate file type
    content_type = file.content_type
    if content_type not in ALLOWED_NOTICE_FILE_TYPES:
        raise HTTPException(
            status_code=400, 
            detail="File type not allowed. Allowed types: PDF, Word documents (doc, docx), and images (jpg, png, gif, webp)"
        )
    
    # Read file content
    content = await file.read()
    file_size = len(content)
    
    # Validate file size
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File size exceeds 10MB limit")
    
    # Generate unique filename
    file_id = str(uuid.uuid4())
    file_ext = file.filename.split('.')[-1] if '.' in file.filename else 'bin'
    new_filename = f"{file_id}.{file_ext}"
    file_path = UPLOADS_DIR / new_filename
    
    # Save file
    with open(file_path, 'wb') as f:
        f.write(content)
    
    return {
        "id": file_id,
        "filename": new_filename,
        "original_filename": file.filename,
        "file_type": ALLOWED_NOTICE_FILE_TYPES[content_type],
        "file_size": file_size,
        "mime_type": content_type
    }

@router.get("/notices/attachment/{filename}")
async def get_notice_attachment(filename: str):
    """Download a notice attachment"""
    from fastapi.responses import FileResponse
    
    file_path = UPLOADS_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    # Determine content type from extension
    ext = filename.split('.')[-1].lower()
    content_type_map = {
        'pdf': 'application/pdf',
        'doc': 'application/msword',
        'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'jpg': 'image/jpeg',
        'jpeg': 'image/jpeg',
        'png': 'image/png',
        'gif': 'image/gif',
        'webp': 'image/webp',
    }
    content_type = content_type_map.get(ext, 'application/octet-stream')
    
    return FileResponse(
        path=file_path,
        media_type=content_type,
        filename=filename
    )

@router.post("/notices", response_model=NoticeResponse)
async def create_notice(
    notice_data: NoticeCreate,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    # HOD can only send notices to their department
    if current_user["role"] == UserRole.HOD:
        notice_data.department = current_user["department"]
    
    notice_id = str(uuid.uuid4())
    notice_doc = {
        "id": notice_id,
        "title": notice_data.title,
        "content": notice_data.content,
        "target_audience": notice_data.target_audience,
        "department": notice_data.department,
        "priority": notice_data.priority,
        "created_by": current_user["id"],
        "created_by_name": current_user["name"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "read_by": [],
        "attachments": [att.dict() for att in notice_data.attachments]
    }
    
    await db.notices.insert_one(notice_doc)
    
    return NoticeResponse(**notice_doc)

@router.get("/notices", response_model=List[NoticeResponse])
async def get_notices(
    current_user: dict = Depends(get_current_user)
):
    user_role = current_user["role"]
    user_dept = current_user.get("department")
    
    # Build query based on role
    if user_role == UserRole.PRINCIPAL:
        # Principal sees all notices
        query = {}
    elif user_role == UserRole.HOD:
        # HOD sees notices for their department or all
        query = {
            "$or": [
                {"target_audience": {"$in": ["all", "hod", "lecturer"]}},
                {"department": user_dept},
                {"department": None}
            ]
        }
    elif user_role == UserRole.LECTURER:
        # Lecturer sees notices for lecturers/HOD
        query = {
            "$and": [
                {"$or": [
                    {"target_audience": {"$in": ["all", "lecturer", "hod"]}},
                ]},
                {"$or": [
                    {"department": user_dept},
                    {"department": None}
                ]}
            ]
        }
    elif user_role == UserRole.STUDENT:
        # Student sees notices for students
        query = {
            "$and": [
                {"$or": [
                    {"target_audience": {"$in": ["all", "student"]}},
                ]},
                {"$or": [
                    {"department": user_dept},
                    {"department": None}
                ]}
            ]
        }
    elif user_role == UserRole.PARENT:
        # Parent sees notices for parents
        query = {
            "target_audience": {"$in": ["all", "parent"]}
        }
    else:
        query = {}
    
    # Vertical scoping for super_admin
    vertical_id = current_user.get("vertical_id")
    if vertical_id and user_role == UserRole.SUPER_ADMIN:
        v_depts = await db.departments.distinct("name", {"vertical_id": vertical_id})
        query["$or"] = [
            {"department": {"$in": v_depts}},
            {"department": None},
            {"department": {"$exists": False}},
        ]

    notices = await db.notices.find(query, {"_id": 0}).sort("created_at", -1).to_list(50)
    return [NoticeResponse(**n) for n in notices]

@router.post("/notices/{notice_id}/read")
async def mark_notice_read(
    notice_id: str,
    current_user: dict = Depends(get_current_user)
):
    result = await db.notices.update_one(
        {"id": notice_id},
        {"$addToSet": {"read_by": current_user["id"]}}
    )
    if result.modified_count == 0:
        # Either already read or notice not found
        pass
    return {"message": "Notice marked as read"}

@router.delete("/notices/{notice_id}")
async def delete_notice(
    notice_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    result = await db.notices.delete_one({"id": notice_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Notice not found")
    return {"message": "Notice deleted"}
