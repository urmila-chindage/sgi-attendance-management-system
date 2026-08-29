from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
from datetime import datetime, timezone

from database import db
from auth import get_current_user, check_role, hash_password
from helpers import _roll_sort_key
from models.schemas import UserRole, UserResponse

from pydantic import BaseModel, EmailStr

router = APIRouter()

# ==================== USER MANAGEMENT ====================

@router.get("/users", response_model=List[UserResponse])
async def get_users(
    role: Optional[str] = None,
    department: Optional[str] = None,
    year: Optional[int] = None,
    division: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.PRINCIPAL, UserRole.HOD]))
):
    query = {}
    if role:
        query["role"] = role
    if year:
        query["year"] = year
    if division:
        query["division"] = division
    
    # Vertical scoping — only for Super Admin (HOD uses dept filter already)
    vertical_id = current_user.get("vertical_id")
    vid_filter = None
    if vertical_id and current_user["role"] == UserRole.SUPER_ADMIN:
        vid_filter = {"vertical_id": vertical_id}

    # HOD can only see their department
    target_dept = department
    if current_user["role"] == UserRole.HOD:
        target_dept = current_user["department"]
    
    if target_dept and role == "lecturer":
        query["$or"] = [
            {"department": target_dept},
            {"additional_departments": target_dept}
        ]
    elif target_dept:
        query["department"] = target_dept
    
    # Combine vertical filter with main query using $and if needed
    final_query = query
    if vid_filter:
        final_query = {"$and": [query, vid_filter]} if query else vid_filter

    users = await db.users.find(final_query, {"_id": 0, "password": 0}).to_list(1000)
    # Sort students by roll_number numerically
    if role == "student":
        users.sort(key=_roll_sort_key)
    return [UserResponse(**{**u, "additional_departments": u.get("additional_departments", [])}) for u in users]


@router.get("/lecturers/department", response_model=List[UserResponse])
async def get_department_lecturers(
    current_user: dict = Depends(get_current_user)
):
    """Get lecturers + HODs filtered by user's department and vertical"""
    query = {"role": {"$in": ["lecturer", "hod"]}}
    
    # HOD and Lecturer see staff of ALL their departments (home + shared), including shared staff
    if current_user["role"] in [UserRole.HOD, UserRole.LECTURER]:
        my_depts = [d for d in [current_user.get("department")] + (current_user.get("additional_departments") or []) if d]
        if my_depts:
            query["$or"] = [
                {"department": {"$in": my_depts}},
                {"additional_departments": {"$in": my_depts}}
            ]
    
    # Scope by vertical — only strict for Super Admin; HOD/Lecturer use dept filter
    vertical_id = current_user.get("vertical_id")
    if vertical_id and current_user["role"] == UserRole.SUPER_ADMIN:
        query["vertical_id"] = vertical_id
    
    lecturers = await db.users.find(query, {"_id": 0, "password": 0}).to_list(500)
    
    return [UserResponse(**{**l, "additional_departments": l.get("additional_departments", [])}) for l in lecturers]


@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user(user_id: str, current_user: dict = Depends(get_current_user)):
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return UserResponse(**user)

@router.put("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    update_data: dict,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    # Remove sensitive fields
    update_data.pop("password", None)
    update_data.pop("id", None)
    update_data.pop("_id", None)
    
    result = await db.users.update_one({"id": user_id}, {"$set": update_data})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
    return UserResponse(**user)

@router.delete("/users/{user_id}")
async def delete_user(
    user_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "role": 1})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user["role"] == UserRole.STUDENT:
        await db.users.delete_many({"ward_id": user_id, "role": UserRole.PARENT})
        await db.attendance.delete_many({"student_id": user_id})
    await db.users.delete_one({"id": user_id})
    return {"message": "User deleted"}


@router.post("/students/batches/bulk-update")
async def bulk_update_batches(
    data: dict,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.INSTITUTE_ADMIN, UserRole.HOD]))
):
    """Rearrange students across practical batches. Never touches attendance records."""
    updates = data.get("updates", [])
    count = 0
    for u in updates:
        if u.get("student_id") and u.get("batch"):
            r = await db.users.update_one(
                {"id": u["student_id"], "role": UserRole.STUDENT},
                {"$set": {"batch": u["batch"]}}
            )
            count += r.modified_count
    return {"message": f"Batch updated for {count} student(s). Already marked attendance is unchanged.", "updated": count}


class StudentPurgeRequest(BaseModel):
    department: str
    year: Optional[int] = None
    division: Optional[str] = None

@router.post("/students/purge")
async def purge_students(
    data: StudentPurgeRequest,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.INSTITUTE_ADMIN, UserRole.HOD]))
):
    """Permanently delete ALL students matching filters, including linked parent accounts,
    attendance records, and hidden legacy records without a vertical."""
    department = data.department
    if current_user["role"] == UserRole.HOD:
        department = current_user.get("department")
    
    query = {"role": UserRole.STUDENT, "department": department}
    if data.year:
        query["year"] = data.year
    if data.division:
        query["division"] = data.division
    
    vid = current_user.get("vertical_id")
    if vid:
        valid_vids = await db.verticals.distinct("id")
        query["$or"] = [
            {"vertical_id": vid},
            {"vertical_id": {"$nin": valid_vids}}
        ]
    
    students = await db.users.find(query, {"_id": 0, "id": 1}).to_list(10000)
    ids = [s["id"] for s in students]
    if not ids:
        return {"message": "No students found matching the filters", "students_deleted": 0, "parents_deleted": 0, "attendance_deleted": 0}
    
    parents = await db.users.delete_many({"ward_id": {"$in": ids}, "role": UserRole.PARENT})
    att = await db.attendance.delete_many({"student_id": {"$in": ids}})
    res = await db.users.delete_many({"id": {"$in": ids}})
    
    return {
        "message": f"Permanently deleted {res.deleted_count} students, {parents.deleted_count} parent accounts and {att.deleted_count} attendance records",
        "students_deleted": res.deleted_count,
        "parents_deleted": parents.deleted_count,
        "attendance_deleted": att.deleted_count
    }

# ==================== PROFILE MANAGEMENT ====================

class ProfileUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None

class PasswordChange(BaseModel):
    current_password: str
    new_password: str

class PasswordResetRequest(BaseModel):
    email: EmailStr
    role: Optional[str] = None  # Optional - will search all roles if not provided

class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str

@router.get("/profile")
async def get_profile(current_user: dict = Depends(get_current_user)):
    user = await db.users.find_one({"id": current_user["id"]}, {"_id": 0, "password": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@router.put("/profile")
async def update_profile(
    profile_data: ProfileUpdate,
    current_user: dict = Depends(get_current_user)
):
    updates = {}
    if profile_data.name:
        updates["name"] = profile_data.name
    if profile_data.phone is not None:
        updates["phone"] = profile_data.phone
    if profile_data.email:
        # Check if email already exists
        existing = await db.users.find_one({"email": profile_data.email, "id": {"$ne": current_user["id"]}})
        if existing:
            raise HTTPException(status_code=400, detail="Email already in use")
        updates["email"] = profile_data.email
    
    if updates:
        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        await db.users.update_one({"id": current_user["id"]}, {"$set": updates})
    
    user = await db.users.find_one({"id": current_user["id"]}, {"_id": 0, "password": 0})
    return user

@router.post("/profile/change-password")
async def change_password(
    password_data: PasswordChange,
    current_user: dict = Depends(get_current_user)
):
    user = await db.users.find_one({"id": current_user["id"]})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if not pwd_context.verify(password_data.current_password, user["password"]):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    
    hashed_password = pwd_context.hash(password_data.new_password)
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$set": {"password": hashed_password, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": "Password changed successfully"}

@router.post("/auth/forgot-password")
async def forgot_password(request: PasswordResetRequest):
    # Search by email (with optional role filter)
    query = {"email": request.email}
    if request.role:
        query["role"] = request.role
    user = await db.users.find_one(query, {"_id": 0})
    # Also check for super_admin if principal role was specified
    if not user and request.role == UserRole.PRINCIPAL:
        user = await db.users.find_one({"email": request.email, "role": UserRole.SUPER_ADMIN}, {"_id": 0})
    if not user:
        return {"message": "If an account exists with this email, a reset link has been sent"}
    
    # Generate reset token
    reset_token = str(uuid.uuid4())
    expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
    
    await db.password_resets.insert_one({
        "token": reset_token,
        "user_id": user["id"],
        "email": request.email,
        "expires_at": expires_at.isoformat(),
        "used": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    
    # In production, send email here
    # For now, return the token (for testing purposes)
    return {
        "message": "If an account exists with this email, a reset link has been sent",
        "reset_token": reset_token,  # Remove this in production
        "reset_link": f"/reset-password?token={reset_token}"  # For testing
    }

@router.post("/auth/reset-password")
async def reset_password(request: PasswordResetConfirm):
    reset_record = await db.password_resets.find_one({
        "token": request.token,
        "used": False
    })
    
    if not reset_record:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    
    # Check expiration
    expires_at = datetime.fromisoformat(reset_record["expires_at"].replace('Z', '+00:00'))
    if datetime.now(timezone.utc) > expires_at:
        raise HTTPException(status_code=400, detail="Reset token has expired")
    
    # Update password
    hashed_password = pwd_context.hash(request.new_password)
    await db.users.update_one(
        {"id": reset_record["user_id"]},
        {"$set": {"password": hashed_password, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Mark token as used
    await db.password_resets.update_one(
        {"token": request.token},
        {"$set": {"used": True}}
    )
    
    return {"message": "Password reset successfully"}
