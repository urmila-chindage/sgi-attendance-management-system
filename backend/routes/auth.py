from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional
from datetime import datetime, timezone, timedelta
import uuid

from database import db
from auth import hash_password, verify_password, create_access_token, get_current_user, check_role
from models.schemas import (
    UserRole, UserCreate, UserLogin, UserResponse, TokenResponse,
    InviteCreate, InviteResponse, InviteRegister
)

router = APIRouter()

# ==================== AUTH ENDPOINTS ====================

@router.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserCreate):
    existing = await db.users.find_one({"email": user_data.email}, {"_id": 0})
    if existing:
        # If existing user is a lecturer and new registration is also a lecturer with different department, 
        # add the new department to additional_departments
        if (existing["role"] == UserRole.LECTURER and user_data.role == UserRole.LECTURER 
            and user_data.department and user_data.department != existing.get("department")):
            current_additional = existing.get("additional_departments", []) or []
            if user_data.department not in current_additional and user_data.department != existing.get("department"):
                current_additional.append(user_data.department)
                await db.users.update_one(
                    {"id": existing["id"]},
                    {"$set": {"additional_departments": current_additional}}
                )
            # Return the existing user token
            token = create_access_token({"sub": existing["id"], "role": existing["role"]})
            user_response = UserResponse(
                id=existing["id"], email=existing["email"], name=existing["name"],
                role=existing["role"], department=existing.get("department"),
                additional_departments=current_additional,
                phone=existing.get("phone")
            )
            return TokenResponse(access_token=token, token_type="bearer", user=user_response)
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_id = str(uuid.uuid4())
    user_doc = {
        "id": user_id,
        "email": user_data.email,
        "password": hash_password(user_data.password),
        "name": user_data.name,
        "role": user_data.role,
        "department": user_data.department,
        "phone": user_data.phone,
        "enrollment_no": user_data.enrollment_no,
        "year": user_data.year,
        "division": user_data.division,
        "parent_email": user_data.parent_email,
        "ward_id": None,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.insert_one(user_doc)
    
    # If parent, link ward
    if user_data.role == UserRole.PARENT and user_data.parent_email:
        # Find student with this parent email
        student = await db.users.find_one({"parent_email": user_data.email, "role": UserRole.STUDENT}, {"_id": 0})
        if student:
            await db.users.update_one({"id": user_id}, {"$set": {"ward_id": student["id"]}})
            user_doc["ward_id"] = student["id"]
    
    token = create_access_token({"sub": user_id, "role": user_data.role})
    
    user_response = UserResponse(
        id=user_doc["id"],
        email=user_doc["email"],
        name=user_doc["name"],
        role=user_doc["role"],
        department=user_doc.get("department"),
        phone=user_doc.get("phone"),
        enrollment_no=user_doc.get("enrollment_no"),
        year=user_doc.get("year"),
        division=user_doc.get("division"),
        parent_email=user_doc.get("parent_email"),
        ward_id=user_doc.get("ward_id")
    )
    
    return TokenResponse(access_token=token, token_type="bearer", user=user_response)

@router.post("/auth/login", response_model=TokenResponse)
async def login(credentials: UserLogin):
    login_id = credentials.email.strip()
    vertical_id = credentials.vertical_id
    
    # Build query - super_admin is NOT scoped to vertical
    query = {"email": login_id, "role": credentials.role}
    if vertical_id and credentials.role != UserRole.SUPER_ADMIN:
        query["vertical_id"] = vertical_id
    
    # Try finding user by email first
    user = await db.users.find_one(query, {"_id": 0})
    
    # Fallback: try without vertical_id (for users created before vertical support)
    if not user and vertical_id and credentials.role not in [UserRole.SUPER_ADMIN]:
        fallback_query = {"email": login_id, "role": credentials.role}
        user = await db.users.find_one(fallback_query, {"_id": 0})
        # If found, tag them with the vertical_id for future logins
        if user and not user.get("vertical_id"):
            await db.users.update_one({"id": user["id"]}, {"$set": {"vertical_id": vertical_id}})
    
    # Allow super_admin login via the principal tab
    if not user and credentials.role == UserRole.PRINCIPAL:
        sa_query = {"email": login_id, "role": UserRole.SUPER_ADMIN}
        user = await db.users.find_one(sa_query, {"_id": 0})
    # Allow institute_admin login via the principal tab
    if not user and credentials.role == UserRole.PRINCIPAL:
        ia_query = {"email": login_id, "role": UserRole.INSTITUTE_ADMIN}
        if vertical_id:
            ia_query["vertical_id"] = vertical_id
        user = await db.users.find_one(ia_query, {"_id": 0})
    # Allow HOD login via the lecturer tab (HODs also teach)
    if not user and credentials.role == UserRole.LECTURER:
        hod_query = {"email": login_id, "role": UserRole.HOD}
        if vertical_id:
            hod_query["vertical_id"] = vertical_id
        user = await db.users.find_one(hod_query, {"_id": 0})
        # Fallback without vertical_id
        if not user and vertical_id:
            user = await db.users.find_one({"email": login_id, "role": UserRole.HOD}, {"_id": 0})
            if user and not user.get("vertical_id"):
                await db.users.update_one({"id": user["id"]}, {"$set": {"vertical_id": vertical_id}})
    
    # If not found by email, try by mobile number for student
    if not user and credentials.role == UserRole.STUDENT:
        stu_query = {"phone": login_id, "role": UserRole.STUDENT}
        if vertical_id:
            stu_query["vertical_id"] = vertical_id
        user = await db.users.find_one(stu_query, {"_id": 0})
        # Fallback without vertical_id
        if not user and vertical_id:
            user = await db.users.find_one({"phone": login_id, "role": UserRole.STUDENT}, {"_id": 0})
            if user and not user.get("vertical_id"):
                await db.users.update_one({"id": user["id"]}, {"$set": {"vertical_id": vertical_id}})
        # Legacy: also try enrollment_no (PRN)
        if not user:
            stu_query = {"enrollment_no": login_id, "role": UserRole.STUDENT}
            if vertical_id:
                stu_query["vertical_id"] = vertical_id
            user = await db.users.find_one(stu_query, {"_id": 0})
            if not user and vertical_id:
                user = await db.users.find_one({"enrollment_no": login_id, "role": UserRole.STUDENT}, {"_id": 0})
                if user and not user.get("vertical_id"):
                    await db.users.update_one({"id": user["id"]}, {"$set": {"vertical_id": vertical_id}})
    
    if not user and credentials.role == UserRole.PARENT:
        # Parent logs in with their mobile number
        user = await db.users.find_one({"phone": login_id, "role": UserRole.PARENT}, {"_id": 0})
        if not user:
            # Auto-provision parent account from student's parent_phone
            sq = {"parent_phone": login_id, "role": UserRole.STUDENT}
            if vertical_id:
                sq["vertical_id"] = vertical_id
            student = await db.users.find_one(sq, {"_id": 0})
            if not student and vertical_id:
                student = await db.users.find_one({"parent_phone": login_id, "role": UserRole.STUDENT}, {"_id": 0})
            if student:
                parent_id = str(uuid.uuid4())
                parent_doc = {
                    "id": parent_id,
                    "email": f"parent.{login_id}@sginstitute.local",
                    "password": hash_password("Sgi@123"),
                    "name": f"Parent of {student['name']}",
                    "role": UserRole.PARENT,
                    "phone": login_id,
                    "ward_id": student["id"],
                    "department": student.get("department"),
                    "vertical_id": student.get("vertical_id") or vertical_id,
                    "created_at": datetime.now(timezone.utc).isoformat()
                }
                await db.users.insert_one(parent_doc)
                parent_doc.pop("_id", None)
                user = parent_doc
        # Legacy: PRN-based parent lookup
        if not user:
            stu_query = {"enrollment_no": login_id, "role": UserRole.STUDENT}
            if vertical_id:
                stu_query["vertical_id"] = vertical_id
            student = await db.users.find_one(stu_query, {"_id": 0})
            if not student and vertical_id:
                student = await db.users.find_one({"enrollment_no": login_id, "role": UserRole.STUDENT}, {"_id": 0})
            if student:
                user = await db.users.find_one({"ward_id": student["id"], "role": UserRole.PARENT}, {"_id": 0})
                if user and not user.get("vertical_id") and vertical_id:
                    await db.users.update_one({"id": user["id"]}, {"$set": {"vertical_id": vertical_id}})
    
    if not user or not verify_password(credentials.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Track last login timestamp
    await db.users.update_one(
        {"id": user["id"]},
        {"$set": {"last_login_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Determine effective role
    effective_role = credentials.role if (user["role"] == UserRole.HOD and credentials.role == UserRole.LECTURER) else user["role"]
    
    # Get vertical name
    user_vertical_id = user.get("vertical_id")
    vertical_name = None
    if user_vertical_id:
        vertical = await db.verticals.find_one({"id": user_vertical_id}, {"_id": 0})
        vertical_name = vertical["name"] if vertical else None
    
    token = create_access_token({"sub": user["id"], "role": effective_role, "vertical_id": user_vertical_id})
    
    user_response = UserResponse(
        id=user["id"],
        email=user["email"],
        name=user["name"],
        role=effective_role,
        department=user.get("department"),
        additional_departments=user.get("additional_departments", []),
        phone=user.get("phone"),
        enrollment_no=user.get("enrollment_no"),
        year=user.get("year"),
        division=user.get("division"),
        parent_email=user.get("parent_email"),
        ward_id=user.get("ward_id"),
        profile_completed=user.get("profile_completed", False),
        vertical_id=user_vertical_id,
        vertical_name=vertical_name,
    )
    
    return TokenResponse(access_token=token, token_type="bearer", user=user_response)

@router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    vertical_name = None
    if current_user.get("vertical_id"):
        v = await db.verticals.find_one({"id": current_user["vertical_id"]}, {"_id": 0})
        vertical_name = v["name"] if v else None
    return UserResponse(
        id=current_user["id"],
        email=current_user["email"],
        name=current_user["name"],
        role=current_user["role"],
        department=current_user.get("department"),
        additional_departments=current_user.get("additional_departments", []),
        phone=current_user.get("phone"),
        enrollment_no=current_user.get("enrollment_no"),
        roll_number=current_user.get("roll_number"),
        batch=current_user.get("batch"),
        year=current_user.get("year"),
        division=current_user.get("division"),
        parent_email=current_user.get("parent_email"),
        ward_id=current_user.get("ward_id"),
        profile_completed=current_user.get("profile_completed", False),
        vertical_id=current_user.get("vertical_id"),
        vertical_name=vertical_name,
    )


@router.post("/auth/complete-profile")
async def complete_profile(
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """First-login profile completion for students and parents"""
    name = data.get("name", "").strip()
    contact1 = data.get("contact1", "").strip()
    contact2 = data.get("contact2", "").strip()
    address = data.get("address", "").strip()
    email = data.get("email", "").strip()
    
    if not name or not contact1 or not address:
        raise HTTPException(status_code=400, detail="Name, primary contact number, and address are required")
    
    update_fields = {
        "name": name,
        "phone": contact1,
        "contact2": contact2,
        "address": address,
        "profile_completed": True
    }
    if email:
        update_fields["personal_email"] = email
    
    await db.users.update_one({"id": current_user["id"]}, {"$set": update_fields})
    
    # If this is a student, also update the linked parent account
    if current_user["role"] == UserRole.STUDENT:
        parent = await db.users.find_one({"ward_id": current_user["id"], "role": UserRole.PARENT}, {"_id": 0})
        if parent and not parent.get("profile_completed"):
            await db.users.update_one(
                {"id": parent["id"]},
                {"$set": {"name": f"Parent of {name}", "phone": contact1, "profile_completed": True}}
            )
    
    return {"message": "Profile completed successfully", "profile_completed": True}


@router.post("/auth/change-password")
async def change_password(
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Change password for logged-in user"""
    current_password = data.get("current_password", "").strip()
    new_password = data.get("new_password", "").strip()

    if not current_password or not new_password:
        raise HTTPException(status_code=400, detail="Both current and new password are required")

    if len(new_password) < 6:
        raise HTTPException(status_code=400, detail="New password must be at least 6 characters")

    # Verify current password
    user = await db.users.find_one({"id": current_user["id"]}, {"_id": 0})
    if not user or not verify_password(current_password, user["password"]):
        raise HTTPException(status_code=400, detail="Current password is incorrect")

    # Update password
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$set": {"password": hash_password(new_password)}}
    )

    return {"message": "Password changed successfully"}


# ==================== INVITE MANAGEMENT ====================

@router.post("/invites", response_model=InviteResponse)
async def create_invite(
    invite_data: InviteCreate,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    # Check if email already exists
    existing_user = await db.users.find_one({"email": invite_data.email}, {"_id": 0})
    if existing_user:
        raise HTTPException(status_code=400, detail="User with this email already exists")
    
    # Check if invite already exists
    existing_invite = await db.invites.find_one({
        "email": invite_data.email,
        "status": "pending"
    }, {"_id": 0})
    if existing_invite:
        raise HTTPException(status_code=400, detail="Invite already sent to this email")
    
    # HOD can only invite lecturers and students in their department
    if current_user["role"] == UserRole.HOD:
        if invite_data.role not in [UserRole.LECTURER, UserRole.STUDENT]:
            raise HTTPException(status_code=403, detail="HOD can only invite lecturers and students")
        invite_data.department = current_user["department"]
    
    invite_id = str(uuid.uuid4())
    invite_code = str(uuid.uuid4())[:8].upper()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(days=7)
    
    invite_doc = {
        "id": invite_id,
        "email": invite_data.email,
        "role": invite_data.role,
        "department": invite_data.department,
        "year": invite_data.year,
        "division": invite_data.division,
        "invite_code": invite_code,
        "status": "pending",
        "created_at": now.isoformat(),
        "expires_at": expires_at.isoformat(),
        "created_by": current_user["id"]
    }
    
    await db.invites.insert_one(invite_doc)
    
    return InviteResponse(**invite_doc)

@router.get("/invites", response_model=List[InviteResponse])
async def get_invites(
    status: Optional[str] = None,
    role: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.PRINCIPAL, UserRole.HOD]))
):
    query = {}
    if status:
        query["status"] = status
    if role:
        query["role"] = role
    
    if current_user["role"] == UserRole.HOD:
        query["department"] = current_user["department"]
    
    # Vertical scoping
    vertical_id = current_user.get("vertical_id")
    if vertical_id and current_user["role"] == UserRole.SUPER_ADMIN:
        v_depts = await db.departments.distinct("name", {"vertical_id": vertical_id})
        if v_depts:
            query["department"] = {"$in": v_depts}

    invites = await db.invites.find(query, {"_id": 0}).sort("created_at", -1).to_list(100)
    return [InviteResponse(**inv) for inv in invites]

@router.get("/invites/validate/{invite_code}")
async def validate_invite(invite_code: str):
    invite = await db.invites.find_one({
        "invite_code": invite_code,
        "status": "pending"
    }, {"_id": 0})
    
    if not invite:
        raise HTTPException(status_code=404, detail="Invalid or expired invite code")
    
    # Check expiration
    expires_at = datetime.fromisoformat(invite["expires_at"].replace('Z', '+00:00'))
    if datetime.now(timezone.utc) > expires_at:
        await db.invites.update_one({"id": invite["id"]}, {"$set": {"status": "expired"}})
        raise HTTPException(status_code=400, detail="Invite has expired")
    
    return {
        "valid": True,
        "email": invite["email"],
        "role": invite["role"],
        "department": invite["department"],
        "year": invite["year"],
        "division": invite["division"]
    }

@router.post("/invites/register", response_model=TokenResponse)
async def register_via_invite(data: InviteRegister):
    # Validate invite
    invite = await db.invites.find_one({
        "invite_code": data.invite_code,
        "status": "pending"
    }, {"_id": 0})
    
    if not invite:
        raise HTTPException(status_code=404, detail="Invalid or expired invite code")
    
    # Check expiration
    expires_at = datetime.fromisoformat(invite["expires_at"].replace('Z', '+00:00'))
    if datetime.now(timezone.utc) > expires_at:
        await db.invites.update_one({"id": invite["id"]}, {"$set": {"status": "expired"}})
        raise HTTPException(status_code=400, detail="Invite has expired")
    
    user_id = str(uuid.uuid4())
    user_doc = {
        "id": user_id,
        "email": invite["email"],
        "password": hash_password(data.password),
        "name": data.name,
        "role": invite["role"],
        "department": invite["department"],
        "phone": data.phone,
        "enrollment_no": data.enrollment_no,
        "year": invite.get("year"),
        "division": invite.get("division"),
        "parent_email": data.parent_email,
        "ward_id": None,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.insert_one(user_doc)
    
    # Mark invite as accepted
    await db.invites.update_one(
        {"id": invite["id"]},
        {"$set": {"status": "accepted"}}
    )
    
    # If parent, try to link ward
    if invite["role"] == UserRole.PARENT and data.parent_email:
        student = await db.users.find_one({
            "parent_email": invite["email"],
            "role": UserRole.STUDENT
        }, {"_id": 0})
        if student:
            await db.users.update_one({"id": user_id}, {"$set": {"ward_id": student["id"]}})
            user_doc["ward_id"] = student["id"]
    
    token = create_access_token({"sub": user_id, "role": invite["role"]})
    
    user_response = UserResponse(
        id=user_doc["id"],
        email=user_doc["email"],
        name=user_doc["name"],
        role=user_doc["role"],
        department=user_doc.get("department"),
        phone=user_doc.get("phone"),
        enrollment_no=user_doc.get("enrollment_no"),
        year=user_doc.get("year"),
        division=user_doc.get("division"),
        parent_email=user_doc.get("parent_email"),
        ward_id=user_doc.get("ward_id")
    )
    
    return TokenResponse(access_token=token, token_type="bearer", user=user_response)

@router.delete("/invites/{invite_id}")
async def delete_invite(
    invite_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    result = await db.invites.delete_one({"id": invite_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Invite not found")
    return {"message": "Invite deleted"}
