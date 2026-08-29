from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Query, Body
from fastapi.responses import StreamingResponse
from typing import List, Optional
from datetime import datetime, timezone
from pathlib import Path
import uuid, io, os

from database import db
from auth import get_current_user, check_role, hash_password
from helpers import _roll_sort_key
from models.schemas import UserRole, UserResponse, UserAccountCreate, StaffUpdateRequest

from pydantic import BaseModel, EmailStr
import openpyxl
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side

router = APIRouter()
ROOT_DIR = Path(__file__).parent.parent

# ==================== HELPDESK CONTACTS ====================

@router.get("/helpdesk-contacts")
async def get_helpdesk_contacts():
    """Get helpdesk contacts (public endpoint for students/parents)"""
    contacts = await db.helpdesk_contacts.find_one({"type": "helpdesk"}, {"_id": 0})
    if not contacts:
        # Return default contacts
        return {
            "account_office": {"name": "Account Office", "phone": "", "email": ""},
            "admin_office": {"name": "Admin Office", "phone": "", "email": ""},
            "scholarship": {"name": "Scholarship Office", "phone": "", "email": ""},
            "transport": {"name": "Transport Office", "phone": "", "email": ""},
            "hostel": {"name": "Hostel Office", "phone": "", "email": ""}
        }
    return contacts.get("contacts", {})

@router.put("/helpdesk-contacts")
async def update_helpdesk_contacts(
    contacts: dict,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Update helpdesk contacts (Super Admin only)"""
    await db.helpdesk_contacts.update_one(
        {"type": "helpdesk"},
        {"$set": {"contacts": contacts, "updated_at": datetime.now(timezone.utc).isoformat(), "updated_by": current_user["id"]}},
        upsert=True
    )
    return {"message": "Helpdesk contacts updated successfully", "contacts": contacts}

@router.get("/department-contacts/{branch}")
async def get_department_contacts(branch: str):
    """Get department contacts (HOD, lecturers) for a specific branch"""
    # Get HOD
    hod = await db.users.find_one(
        {"role": UserRole.HOD, "department": branch},
        {"_id": 0, "password": 0}
    )
    
    # Get all lecturers in department
    lecturers = await db.users.find(
        {"role": UserRole.LECTURER, "department": branch},
        {"_id": 0, "password": 0}
    ).to_list(50)
    
    return {
        "branch": branch,
        "hod": {
            "name": hod["name"] if hod else "",
            "email": hod["email"] if hod else "",
            "phone": hod.get("phone", "") if hod else ""
        } if hod else None,
        "lecturers": [
            {
                "id": l["id"],
                "name": l["name"],
                "email": l["email"],
                "phone": l.get("phone", "")
            } for l in lecturers
        ]
    }

# ==================== USER MANAGEMENT (SUPER ADMIN) ====================

class UserAccountCreate(BaseModel):
    email: EmailStr
    name: str
    role: str  # principal or hod
    department: Optional[str] = None
    phone: Optional[str] = None

@router.post("/admin/create-user")
async def admin_create_user(
    user_data: UserAccountCreate,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Super Admin creates Principal or HOD accounts"""
    if user_data.role not in [UserRole.PRINCIPAL, UserRole.HOD]:
        raise HTTPException(status_code=400, detail="Can only create Principal or HOD accounts")
    
    if user_data.role == UserRole.HOD and not user_data.department:
        raise HTTPException(status_code=400, detail="Department is required for HOD")
    
    existing = await db.users.find_one({"email": user_data.email}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Generate a temporary password
    import secrets
    import string
    temp_password = ''.join(secrets.choice(string.ascii_letters + string.digits + "!@#$") for _ in range(12))
    
    user_id = str(uuid.uuid4())
    user_doc = {
        "id": user_id,
        "email": user_data.email,
        "password": hash_password(temp_password),
        "name": user_data.name,
        "role": user_data.role,
        "department": user_data.department,
        "phone": user_data.phone or "",
        "must_change_password": True,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.insert_one(user_doc)
    
    return {
        "message": f"{user_data.role.replace('_', ' ').title()} account created successfully",
        "user_id": user_id,
        "email": user_data.email,
        "temporary_password": temp_password,
        "name": user_data.name,
        "role": user_data.role,
        "department": user_data.department
    }

@router.get("/admin/managed-users")
async def get_managed_users(
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Get all Principal and HOD accounts"""
    users = await db.users.find(
        {"role": {"$in": [UserRole.PRINCIPAL, UserRole.HOD]}},
        {"_id": 0, "password": 0}
    ).to_list(100)
    return users

@router.post("/admin/reset-password/{user_id}")
async def admin_reset_password(
    user_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Super Admin resets password for a user"""
    target_user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    import secrets
    import string
    new_password = ''.join(secrets.choice(string.ascii_letters + string.digits + "!@#$") for _ in range(12))
    
    await db.users.update_one(
        {"id": user_id},
        {"$set": {"password": hash_password(new_password), "must_change_password": True}}
    )
    
    return {
        "message": "Password reset successfully",
        "email": target_user["email"],
        "new_password": new_password
    }

@router.delete("/admin/delete-user/{user_id}")
async def admin_delete_user(
    user_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN]))
):
    """Super Admin deletes a managed user"""
    target_user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")
    if target_user["role"] == UserRole.SUPER_ADMIN:
        raise HTTPException(status_code=400, detail="Cannot delete Super Admin")
    
    await db.users.delete_one({"id": user_id})
    return {"message": "User deleted successfully"}

# ==================== HOD STAFF MANAGEMENT ====================

class StaffUpdateRequest(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    department: Optional[str] = None

class SharedStaffRequest(BaseModel):
    email: str

@router.post("/hod/shared-staff")
async def add_shared_staff(
    data: SharedStaffRequest,
    current_user: dict = Depends(check_role([UserRole.HOD]))
):
    """Link an existing lecturer from another department to the HOD's department"""
    hod_dept = current_user.get("department")
    lecturer = await db.users.find_one({"email": data.email.strip().lower(), "role": UserRole.LECTURER}, {"_id": 0, "password": 0})
    if not lecturer:
        raise HTTPException(status_code=404, detail="No lecturer found with this email. The lecturer must already have an account (created by their own department's HOD).")
    if lecturer.get("department") == hod_dept:
        raise HTTPException(status_code=400, detail="This lecturer already belongs to your department")
    if hod_dept in (lecturer.get("additional_departments") or []):
        raise HTTPException(status_code=400, detail="This lecturer is already shared with your department")
    await db.users.update_one({"id": lecturer["id"]}, {"$addToSet": {"additional_departments": hod_dept}})
    return {
        "message": f"{lecturer['name']} ({lecturer['department']}) is now shared with {hod_dept}",
        "lecturer": {"id": lecturer["id"], "name": lecturer["name"], "email": lecturer["email"], "department": lecturer["department"]}
    }

@router.delete("/hod/shared-staff/{lecturer_id}")
async def remove_shared_staff(
    lecturer_id: str,
    current_user: dict = Depends(check_role([UserRole.HOD]))
):
    """Unlink a shared lecturer from the HOD's department"""
    hod_dept = current_user.get("department")
    lecturer = await db.users.find_one({"id": lecturer_id, "role": UserRole.LECTURER}, {"_id": 0})
    if not lecturer:
        raise HTTPException(status_code=404, detail="Lecturer not found")
    if hod_dept not in (lecturer.get("additional_departments") or []):
        raise HTTPException(status_code=400, detail="This lecturer is not shared with your department")
    await db.users.update_one({"id": lecturer_id}, {"$pull": {"additional_departments": hod_dept}})
    return {"message": f"{lecturer['name']} removed from {hod_dept}"}

@router.post("/hod/reset-staff-password/{user_id}")
async def hod_reset_staff_password(
    user_id: str,
    current_user: dict = Depends(check_role([UserRole.HOD, UserRole.SUPER_ADMIN]))
):
    """HOD resets password for a lecturer in their department"""
    target_user = await db.users.find_one({"id": user_id, "role": UserRole.LECTURER}, {"_id": 0})
    if not target_user:
        raise HTTPException(status_code=404, detail="Lecturer not found")
    
    # HOD can only reset for lecturers in their department (primary or additional)
    if current_user["role"] == UserRole.HOD:
        hod_dept = current_user.get("department")
        target_depts = [target_user.get("department")] + (target_user.get("additional_departments") or [])
        if hod_dept not in target_depts:
            raise HTTPException(status_code=403, detail="You can only manage lecturers in your department")
    
    import secrets
    import string
    new_password = ''.join(secrets.choice(string.ascii_letters + string.digits + "!@#$") for _ in range(12))
    
    await db.users.update_one(
        {"id": user_id},
        {"$set": {"password": hash_password(new_password), "must_change_password": True}}
    )
    
    return {
        "message": "Password reset successfully",
        "email": target_user["email"],
        "name": target_user["name"],
        "new_password": new_password
    }

@router.put("/hod/update-staff/{user_id}")
async def hod_update_staff(
    user_id: str,
    update_data: StaffUpdateRequest,
    current_user: dict = Depends(check_role([UserRole.HOD, UserRole.SUPER_ADMIN]))
):
    """HOD updates lecturer details"""
    target_user = await db.users.find_one({"id": user_id, "role": UserRole.LECTURER}, {"_id": 0})
    if not target_user:
        raise HTTPException(status_code=404, detail="Lecturer not found")
    
    # HOD can only edit lecturers in their department
    if current_user["role"] == UserRole.HOD:
        hod_dept = current_user.get("department")
        target_depts = [target_user.get("department")] + (target_user.get("additional_departments") or [])
        if hod_dept not in target_depts:
            raise HTTPException(status_code=403, detail="You can only manage lecturers in your department")
    
    update_fields = {}
    if update_data.name:
        update_fields["name"] = update_data.name
    if update_data.email:
        # Check email uniqueness (only if changed)
        if update_data.email != target_user["email"]:
            existing = await db.users.find_one({"email": update_data.email, "id": {"$ne": user_id}}, {"_id": 0})
            if existing:
                raise HTTPException(status_code=400, detail="Email already in use by another account")
        update_fields["email"] = update_data.email
    if update_data.phone is not None:
        update_fields["phone"] = update_data.phone
    if update_data.department:
        update_fields["department"] = update_data.department
    
    if update_fields:
        update_fields["updated_at"] = datetime.now(timezone.utc).isoformat()
        await db.users.update_one({"id": user_id}, {"$set": update_fields})
    
    updated_user = await db.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
    return updated_user

# ==================== HOD STUDENT & PARENT ACCOUNT MANAGEMENT ====================

@router.get("/hod/account-creation-template")
async def download_account_creation_template(
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Download Excel template for student & parent account creation"""
    wb = Workbook()
    ws = wb.active
    ws.title = "Account Creation"
    
    header_fill = PatternFill(start_color="A81818", end_color="A81818", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin')
    )
    
    headers = ["Roll No *", "Student Name *", "Student Phone *", "Student Email", "Parent Phone", "Parent Email"]
    col_widths = [12, 25, 15, 30, 15, 30]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', wrap_text=True)
        cell.border = thin_border
    for i, w in enumerate(col_widths):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i+1)].width = w
    
    sample_data = [
        ["01", "Rahul Sharma", "9876543210", "rahul@gmail.com", "9876543200", "parent.rahul@gmail.com"],
        ["02", "Priya Patil", "9876543211", "", "9876543201", ""],
    ]
    for row_num, row_data in enumerate(sample_data, 2):
        for col, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_num, column=col, value=value)
            cell.border = thin_border
    
    ws_inst = wb.create_sheet("Instructions")
    instructions = [
        "STUDENT & PARENT ACCOUNT CREATION - INSTRUCTIONS",
        "",
        f"Department: {current_user.get('department', 'All')}",
        "",
        "COLUMN DETAILS:",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        "1. Roll No *        → Student roll number (REQUIRED, must match existing record)",
        "2. Student Name *   → For verification, must match existing record (REQUIRED)",
        "3. Student Phone *  → Mobile number (REQUIRED)",
        "4. Student Email    → Email address (OPTIONAL)",
        "5. Parent Phone     → Parent's mobile number (OPTIONAL)",
        "6. Parent Email     → Parent's email (OPTIONAL)",
        "",
        "IMPORTANT NOTES:",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        "• Fields marked with * are REQUIRED",
        "• Email is OPTIONAL for students and parents",
        "• Students login using their Enrollment No (PRN) as username",
        "• Students must already exist in system (uploaded via Students → Bulk Upload)",
        "• System matches by Roll No + Department + Year + Division",
        "",
        "PROCESS FLOW:",
        "1. First upload students via Students → Bulk Upload (create student records)",
        "2. Then use 'Generate Accounts' button to activate their login",
        "3. Default password after account generation: Sgi@123",
        "4. Students login with PRN and complete their profile on first login",
    ]
    for row, text in enumerate(instructions, 1):
        cell = ws_inst.cell(row=row, column=1, value=text)
        if row == 1:
            cell.font = Font(bold=True, size=14)
    ws_inst.column_dimensions['A'].width = 65
    
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=account_creation_template.xlsx"}
    )

@router.post("/hod/generate-accounts")
async def generate_accounts(
    data: dict,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Generate login accounts for existing students using PRN as username and Sgi@123 as default password"""
    year = data.get("year")
    division = data.get("division")
    if not year or not division:
        raise HTTPException(status_code=400, detail="Year and division are required")
    
    department = current_user.get("department") if current_user["role"] == UserRole.HOD else data.get("department")
    default_password = "Sgi@123"
    hashed_pw = hash_password(default_password)
    
    query = {"role": UserRole.STUDENT, "year": int(year), "division": division}
    if department:
        query["department"] = department
    
    students = await db.users.find(query, {"_id": 0}).to_list(1000)
    
    created_count = 0
    parent_count = 0
    skipped = 0
    errors = []
    
    for student in students:
        prn = student.get("enrollment_no")
        if not prn:
            errors.append(f"{student.get('name', 'Unknown')}: No PRN/Enrollment No")
            continue
        
        if student.get("account_created"):
            skipped += 1
            continue
        
        # Update student: set password, mark account as created
        await db.users.update_one(
            {"id": student["id"]},
            {"$set": {
                "password": hashed_pw,
                "plain_password": default_password,
                "account_created": True,
                "profile_completed": False
            }}
        )
        created_count += 1
        
        # Create linked parent account
        existing_parent = await db.users.find_one({"ward_id": student["id"], "role": UserRole.PARENT}, {"_id": 0})
        if not existing_parent:
            parent_id = str(uuid.uuid4())
            await db.users.insert_one({
                "id": parent_id,
                "email": f"parent.{prn}@sgi.parent",
                "password": hashed_pw,
                "name": f"Parent of {student.get('name', 'Student')}",
                "role": UserRole.PARENT,
                "phone": "",
                "ward_id": student["id"],
                "plain_password": default_password,
                "account_created": True,
                "profile_completed": False,
                "enrollment_no": prn,
                "department": student.get("department"),
                "created_at": datetime.now(timezone.utc).isoformat()
            })
            parent_count += 1
    
    return {
        "message": f"Accounts generated: {created_count} students, {parent_count} parents. {skipped} already existed.",
        "students_created": created_count,
        "parents_created": parent_count,
        "skipped": skipped,
        "errors": errors
    }

@router.get("/hod/accounts-status")
async def get_accounts_status(
    year: Optional[int] = None,
    division: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Get student accounts with profile completion status"""
    department = current_user.get("department") if current_user["role"] == UserRole.HOD else None
    
    query = {"role": UserRole.STUDENT, "year": int(year)} if year else {"role": UserRole.STUDENT}
    if department:
        query["department"] = department
    if division:
        query["division"] = division
    
    # Vertical scoping — only for Super Admin
    vertical_id = current_user.get("vertical_id")
    if vertical_id and current_user["role"] == UserRole.SUPER_ADMIN:
        query["vertical_id"] = vertical_id
    
    students = await db.users.find(query, {"_id": 0, "password": 0}).to_list(1000)
    students.sort(key=_roll_sort_key)
    
    result = []
    for s in students:
        parent = await db.users.find_one(
            {"ward_id": s["id"], "role": UserRole.PARENT},
            {"_id": 0, "password": 0}
        )
        result.append({
            "student_id": s["id"],
            "name": s.get("name", ""),
            "roll_number": s.get("roll_number", ""),
            "enrollment_no": s.get("enrollment_no", ""),
            "year": s.get("year"),
            "division": s.get("division"),
            "batch": s.get("batch", ""),
            "account_created": s.get("account_created", False),
            "profile_completed": s.get("profile_completed", False),
            "phone": s.get("phone", ""),
            "personal_email": s.get("personal_email", ""),
            "address": s.get("address", ""),
            "parent_profile_completed": parent.get("profile_completed", False) if parent else False,
            "has_parent_account": parent is not None
        })
    
    return result



@router.post("/hod/create-accounts-bulk")
async def create_accounts_bulk(
    file: UploadFile = File(...),
    year: int = Query(...),
    division: str = Query(...),
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Create student & parent login accounts from Excel by matching existing students"""
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Please upload an Excel file")
    
    try:
        contents = await file.read()
        wb = openpyxl.load_workbook(io.BytesIO(contents))
        ws = wb.active
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read Excel file: {str(e)}")
    
    department = current_user.get("department") if current_user["role"] == UserRole.HOD else None
    
    results = {"student_accounts": 0, "parent_accounts": 0, "failed": 0, "errors": [], "created": []}
    
    for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
        if not row or not row[0]:
            continue
        try:
            roll_no = str(row[0]).strip() if row[0] else None
            student_name = str(row[1]).strip() if len(row) > 1 and row[1] else None
            student_email = str(row[2]).strip().lower() if len(row) > 2 and row[2] else None
            student_phone = str(row[3]).strip() if len(row) > 3 and row[3] else None
            parent_email = str(row[4]).strip().lower() if len(row) > 4 and row[4] else None
            parent_phone = str(row[5]).strip() if len(row) > 5 and row[5] else None
            
            if not roll_no:
                results["errors"].append(f"Row {row_num}: Roll No is required")
                results["failed"] += 1
                continue
            
            if not student_phone:
                results["errors"].append(f"Row {row_num}: Student Phone is required (used as password)")
                results["failed"] += 1
                continue
            
            # Find existing student by roll_number + department + year + division
            match_query = {"roll_number": roll_no, "year": year, "division": division, "role": UserRole.STUDENT}
            if department:
                match_query["department"] = department
            
            student = await db.users.find_one(match_query, {"_id": 0})
            
            if not student:
                results["errors"].append(f"Row {row_num}: No student found with Roll No '{roll_no}' in Year {year} Div {division}")
                results["failed"] += 1
                continue
            
            # Update student account: set password = phone, update phone/email if provided
            update_fields = {
                "password": hash_password(str(student_phone)),
                "phone": str(student_phone),
                "account_created": True,
                "plain_password": str(student_phone),
            }
            if student_email:
                update_fields["email"] = student_email
            if student_name:
                update_fields["name"] = student_name
            if parent_email:
                update_fields["parent_email"] = parent_email
            
            await db.users.update_one({"id": student["id"]}, {"$set": update_fields})
            results["student_accounts"] += 1
            
            created_entry = {
                "roll_no": roll_no,
                "student_name": student_name or student["name"],
                "student_email": student_email or student["email"],
                "student_phone": str(student_phone),
                "student_password": str(student_phone),
            }
            
            # Create parent account if parent email provided
            if parent_email and parent_phone:
                existing_parent = await db.users.find_one({"email": parent_email, "role": UserRole.PARENT}, {"_id": 0})
                
                if existing_parent:
                    # Update existing parent
                    await db.users.update_one(
                        {"id": existing_parent["id"]},
                        {"$set": {
                            "password": hash_password(str(parent_phone)),
                            "phone": str(parent_phone),
                            "ward_id": student["id"],
                            "plain_password": str(parent_phone),
                            "account_created": True,
                        }}
                    )
                else:
                    # Create new parent
                    parent_id = str(uuid.uuid4())
                    await db.users.insert_one({
                        "id": parent_id,
                        "email": parent_email,
                        "password": hash_password(str(parent_phone)),
                        "name": f"Parent of {student_name or student['name']}",
                        "role": UserRole.PARENT,
                        "phone": str(parent_phone),
                        "ward_id": student["id"],
                        "plain_password": str(parent_phone),
                        "account_created": True,
                        "created_at": datetime.now(timezone.utc).isoformat()
                    })
                
                results["parent_accounts"] += 1
                created_entry["parent_email"] = parent_email
                created_entry["parent_phone"] = str(parent_phone)
                created_entry["parent_password"] = str(parent_phone)
            
            results["created"].append(created_entry)
            
        except Exception as e:
            results["errors"].append(f"Row {row_num}: {str(e)}")
            results["failed"] += 1
    
    return {
        "message": f"Account creation complete. {results['student_accounts']} student + {results['parent_accounts']} parent accounts.",
        "student_accounts_created": results["student_accounts"],
        "parent_accounts_created": results["parent_accounts"],
        "failed_count": results["failed"],
        "errors": results["errors"][:20],
        "created": results["created"]
    }

@router.get("/hod/student-credentials")
async def get_student_credentials(
    year: Optional[int] = None,
    division: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Get all student & parent credentials for HOD's department"""
    department = current_user.get("department") if current_user["role"] == UserRole.HOD else None
    
    query = {"role": UserRole.STUDENT, "account_created": True}
    if department:
        query["department"] = department
    if year:
        query["year"] = year
    if division:
        query["division"] = division
    
    students = await db.users.find(query, {"_id": 0, "password": 0}).to_list(1000)
    students.sort(key=_roll_sort_key)
    
    credentials = []
    for s in students:
        parent = await db.users.find_one(
            {"ward_id": s["id"], "role": UserRole.PARENT},
            {"_id": 0, "password": 0}
        )
        credentials.append({
            "student_id": s["id"],
            "roll_no": s.get("roll_number", ""),
            "student_name": s.get("name", ""),
            "student_email": s.get("email", ""),
            "student_phone": s.get("phone", ""),
            "student_password": s.get("plain_password", s.get("phone", "")),
            "year": s.get("year"),
            "division": s.get("division"),
            "department": s.get("department"),
            "parent_id": parent["id"] if parent else None,
            "parent_name": parent.get("name", "") if parent else "",
            "parent_email": parent.get("email", "") if parent else "",
            "parent_phone": parent.get("phone", "") if parent else "",
            "parent_password": parent.get("plain_password", parent.get("phone", "")) if parent else "",
        })
    
    return credentials

@router.get("/hod/download-credentials")
async def download_credentials_excel(
    year: Optional[int] = None,
    division: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Download all student & parent credentials as Excel"""
    department = current_user.get("department") if current_user["role"] == UserRole.HOD else None
    
    query = {"role": UserRole.STUDENT, "account_created": True}
    if department:
        query["department"] = department
    if year:
        query["year"] = year
    if division:
        query["division"] = division
    
    students = await db.users.find(query, {"_id": 0}).to_list(1000)
    students.sort(key=_roll_sort_key)
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Credentials"
    
    header_fill = PatternFill(start_color="A81818", end_color="A81818", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin')
    )
    
    headers = ["Roll No", "Student Name", "Student Email", "Student Password", "Student Phone",
               "Parent Email", "Parent Password", "Parent Phone", "Year", "Division"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')
        cell.border = thin_border
        ws.column_dimensions[chr(64 + col) if col <= 26 else ('A' + chr(64 + col - 26))].width = 22
    
    for row_num, s in enumerate(students, 2):
        parent = await db.users.find_one({"ward_id": s["id"], "role": UserRole.PARENT}, {"_id": 0})
        
        row_data = [
            s.get("roll_number", ""),
            s.get("name", ""),
            s.get("email", ""),
            s.get("plain_password", s.get("phone", "")),
            s.get("phone", ""),
            parent.get("email", "") if parent else "",
            parent.get("plain_password", parent.get("phone", "")) if parent else "",
            parent.get("phone", "") if parent else "",
            s.get("year", ""),
            s.get("division", ""),
        ]
        for col, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_num, column=col, value=value)
            cell.border = thin_border
    
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    dept_label = department or "All"
    filename = f"credentials_{dept_label}_Y{year or 'All'}_D{division or 'All'}.xlsx"
    
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@router.post("/hod/bulk-reset-passwords")
async def bulk_reset_passwords(
    request: dict = Body(...),
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Reset passwords for multiple students/parents to their phone numbers"""
    user_ids = request.get("user_ids", [])
    if not user_ids:
        raise HTTPException(status_code=400, detail="No user IDs provided")
    
    reset_count = 0
    for uid in user_ids:
        user = await db.users.find_one({"id": uid}, {"_id": 0})
        if user and user.get("phone"):
            phone = user["phone"]
            await db.users.update_one(
                {"id": uid},
                {"$set": {"password": hash_password(phone), "plain_password": phone}}
            )
            reset_count += 1
    
    return {"message": f"{reset_count} passwords reset to phone numbers"}

@router.post("/hod/bulk-delete-accounts")
async def bulk_delete_accounts(
    request: dict = Body(...),
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Delete multiple student/parent accounts"""
    user_ids = request.get("user_ids", [])
    if not user_ids:
        raise HTTPException(status_code=400, detail="No user IDs provided")
    
    delete_count = 0
    for uid in user_ids:
        user = await db.users.find_one({"id": uid}, {"_id": 0})
        if user and user["role"] in [UserRole.STUDENT, UserRole.PARENT]:
            # If student, also delete linked parent
            if user["role"] == UserRole.STUDENT:
                await db.users.delete_many({"ward_id": uid, "role": UserRole.PARENT})
            await db.users.delete_one({"id": uid})
            delete_count += 1
    
    return {"message": f"{delete_count} accounts deleted"}

@router.put("/hod/update-student-account/{user_id}")
async def update_student_account(
    user_id: str,
    update_data: dict = Body(...),
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Update student or parent account details"""
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    update_fields = {}
    for field in ["name", "email", "phone"]:
        if field in update_data and update_data[field]:
            update_fields[field] = update_data[field]
    
    if "phone" in update_fields:
        # Also update password to new phone
        update_fields["password"] = hash_password(update_fields["phone"])
        update_fields["plain_password"] = update_fields["phone"]
    
    if update_fields:
        await db.users.update_one({"id": user_id}, {"$set": update_fields})
    
    updated = await db.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
    return updated

# ==================== BULK UPLOAD: LECTURERS ====================

@router.get("/lecturers/template")
async def download_lecturer_template(
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Download Excel template for bulk lecturer upload"""
    wb = Workbook()
    ws = wb.active
    ws.title = "Lecturers"
    
    header_fill = PatternFill(start_color="A81818", end_color="A81818", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin')
    )
    
    headers = ["Name", "Email", "Department", "Phone"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')
        cell.border = thin_border
        ws.column_dimensions[chr(64 + col)].width = 25
    
    dept = current_user.get('department', 'All')
    
    # Get valid department names
    vertical_id = current_user.get("vertical_id")
    dept_query = {"vertical_id": vertical_id} if vertical_id else {}
    dept_docs = await db.departments.find(dept_query, {"_id": 0}).to_list(100)
    dept_names = ", ".join([d["name"] for d in dept_docs]) if dept_docs else "As created by Institute Admin"
    
    sample_data = [
        ["Prof. Rahul Sharma", "rahul.sharma@sginstitute.in", dept if dept != 'All' else "Computer Science & Engineering", "9876543210"],
        ["Prof. Priya Patil", "priya.patil@sginstitute.in", dept if dept != 'All' else "Mechanical Engineering", "9876543211"],
    ]
    for row_num, row_data in enumerate(sample_data, 2):
        for col, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_num, column=col, value=value)
            cell.border = thin_border
    
    ws_instructions = wb.create_sheet("Instructions")
    instructions = [
        "LECTURER / FACULTY BULK UPLOAD - INSTRUCTIONS",
        "",
        f"Department: {dept}",
        "",
        "COLUMN DETAILS:",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        "1. Name *       → Full name of the lecturer (REQUIRED)",
        "2. Email *      → Valid email address (REQUIRED, must be unique)",
        "                  This becomes the lecturer's LOGIN USERNAME",
        "3. Department * → Department name (REQUIRED)",
        f"                  Available departments: {dept_names}",
        "                  MUST match exactly as created by Institute Admin",
        "4. Phone        → Phone number (OPTIONAL)",
        "",
        "IMPORTANT NOTES:",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        "• Fields marked with * are REQUIRED",
        "• Default password for all lecturers: 'lecturer123'",
        "• Lecturers can change password after first login",
        "• Department name must match EXACTLY (case-sensitive) as set by Institute Admin",
        f"• If you are HOD, department will auto-set to: {dept}",
        "• Email must be unique across the system",
    ]
    for row, text in enumerate(instructions, 1):
        cell = ws_instructions.cell(row=row, column=1, value=text)
        if row == 1:
            cell.font = Font(bold=True, size=14)
    ws_instructions.column_dimensions['A'].width = 60
    
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=lecturer_upload_template.xlsx"}
    )

@router.post("/lecturers/bulk-upload")
async def bulk_upload_lecturers(
    file: UploadFile = File(...),
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Bulk upload lecturers from Excel file"""
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Please upload an Excel file (.xlsx or .xls)")
    
    try:
        contents = await file.read()
        wb = openpyxl.load_workbook(io.BytesIO(contents))
        ws = wb.active
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read Excel file: {str(e)}")
    
    department = current_user.get("department") if current_user["role"] == UserRole.HOD else None
    # Fetch valid departments dynamically from departments collection
    vertical_id = current_user.get("vertical_id")
    dept_query = {"vertical_id": vertical_id} if vertical_id else {}
    dept_docs = await db.departments.find(dept_query, {"_id": 0}).to_list(100)
    valid_departments = [d["name"] for d in dept_docs] if dept_docs else None
    
    results = {"success_count": 0, "failed_count": 0, "errors": []}
    default_password = hash_password("lecturer123")
    
    for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
        if not row or not row[0]:
            continue
        try:
            name = str(row[0]).strip() if row[0] else None
            email = str(row[1]).strip().lower() if row[1] else None
            dept = str(row[2]).strip() if len(row) > 2 and row[2] else None
            phone = str(row[3]).strip() if len(row) > 3 and row[3] else None
            
            if not name:
                results["errors"].append(f"Row {row_num}: Name is required")
                results["failed_count"] += 1
                continue
            if not email:
                results["errors"].append(f"Row {row_num}: Email is required")
                results["failed_count"] += 1
                continue
            if department:
                dept = department
            if not dept or (valid_departments and dept not in valid_departments):
                results["errors"].append(f"Row {row_num}: Invalid department '{dept}'")
                results["failed_count"] += 1
                continue
            
            existing = await db.users.find_one({"email": email}, {"_id": 0})
            if existing:
                # If existing is a lecturer with different dept, add as additional department
                if existing["role"] == UserRole.LECTURER and dept != existing.get("department"):
                    current_additional = existing.get("additional_departments", []) or []
                    if dept not in current_additional:
                        current_additional.append(dept)
                        await db.users.update_one(
                            {"id": existing["id"]},
                            {"$set": {"additional_departments": current_additional}}
                        )
                        results["success_count"] += 1
                    else:
                        results["errors"].append(f"Row {row_num}: {email} already has dept {dept}")
                        results["failed_count"] += 1
                else:
                    results["errors"].append(f"Row {row_num}: Email {email} already exists")
                    results["failed_count"] += 1
                continue
            
            lecturer_id = str(uuid.uuid4())
            await db.users.insert_one({
                "id": lecturer_id,
                "email": email,
                "password": default_password,
                "name": name,
                "role": UserRole.LECTURER,
                "department": dept,
                "vertical_id": current_user.get("vertical_id"),
                "phone": phone or "",
                "created_at": datetime.now(timezone.utc).isoformat()
            })
            results["success_count"] += 1
        except Exception as e:
            results["errors"].append(f"Row {row_num}: {str(e)}")
            results["failed_count"] += 1
    
    return results

# ==================== BULK UPLOAD: SUBJECTS ====================

@router.get("/subjects/template")
async def download_subject_template(
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Download Excel template for bulk subject upload"""
    wb = Workbook()
    ws = wb.active
    ws.title = "Subjects"
    
    header_fill = PatternFill(start_color="A81818", end_color="A81818", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin')
    )
    
    headers = ["Subject Name", "Subject Code", "Department", "Year", "Type (theory/practical)", "Credits"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')
        cell.border = thin_border
        ws.column_dimensions[chr(64 + col)].width = 25
    
    dept = current_user.get('department', 'All')
    
    # Get valid department names
    vertical_id = current_user.get("vertical_id")
    dept_query = {"vertical_id": vertical_id} if vertical_id else {}
    dept_docs = await db.departments.find(dept_query, {"_id": 0}).to_list(100)
    dept_names = ", ".join([d["name"] for d in dept_docs]) if dept_docs else "As created by Institute Admin"
    
    sample_data = [
        ["Data Structures", "CS301", dept if dept != 'All' else "Computer Science & Engineering", 2, "theory", 3],
        ["DS Lab", "CS302", dept if dept != 'All' else "Computer Science & Engineering", 2, "practical", 2],
        ["Applied Mathematics", "BSH101", dept if dept != 'All' else "Basic Sciences", 1, "theory", 4],
    ]
    for row_num, row_data in enumerate(sample_data, 2):
        for col, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_num, column=col, value=value)
            cell.border = thin_border
    
    ws_instructions = wb.create_sheet("Instructions")
    instructions = [
        "SUBJECT BULK UPLOAD - INSTRUCTIONS",
        "",
        f"Department: {dept}",
        "",
        "COLUMN DETAILS:",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        "1. Subject Name *  → Full name of the subject (REQUIRED)",
        "2. Subject Code *  → Unique subject code e.g. CS301, ME201 (REQUIRED, globally unique)",
        "3. Department *    → Department name (REQUIRED)",
        f"                    Available: {dept_names}",
        "                    MUST match exactly as created by Institute Admin",
        "4. Year *          → 1, 2, 3, or 4 (REQUIRED)",
        "5. Type *          → 'theory' or 'practical' (REQUIRED, lowercase)",
        "6. Credits         → Number of credits (default: 3)",
        "",
        "IMPORTANT NOTES:",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        "• Fields marked with * are REQUIRED",
        "• Department name must match EXACTLY (case-sensitive) as set by Institute Admin",
        f"• If you are HOD, department will auto-set to: {dept}",
        "• Subject Code must be unique across the system",
        "• Type must be lowercase: 'theory' or 'practical'",
        "• Practical subjects are used for batch-wise attendance tracking",
    ]
    for row, text in enumerate(instructions, 1):
        cell = ws_instructions.cell(row=row, column=1, value=text)
        if row == 1:
            cell.font = Font(bold=True, size=14)
    ws_instructions.column_dimensions['A'].width = 60
    
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=subject_upload_template.xlsx"}
    )

@router.post("/subjects/bulk-upload")
async def bulk_upload_subjects(
    file: UploadFile = File(...),
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Bulk upload subjects from Excel file"""
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Please upload an Excel file (.xlsx or .xls)")
    
    try:
        contents = await file.read()
        wb = openpyxl.load_workbook(io.BytesIO(contents))
        ws = wb.active
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read Excel file: {str(e)}")
    
    department = current_user.get("department") if current_user["role"] == UserRole.HOD else None
    # Fetch valid departments dynamically from departments collection
    vertical_id = current_user.get("vertical_id")
    dept_query = {"vertical_id": vertical_id} if vertical_id else {}
    dept_docs = await db.departments.find(dept_query, {"_id": 0}).to_list(100)
    valid_departments = [d["name"] for d in dept_docs] if dept_docs else None
    
    results = {"success_count": 0, "failed_count": 0, "errors": []}
    
    for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
        if not row or not row[0]:
            continue
        try:
            name = str(row[0]).strip() if row[0] else None
            code = str(row[1]).strip() if len(row) > 1 and row[1] else None
            dept = str(row[2]).strip() if len(row) > 2 and row[2] else None
            year = int(row[3]) if len(row) > 3 and row[3] else None
            subject_type = str(row[4]).strip().lower() if len(row) > 4 and row[4] else None
            credits = int(row[5]) if len(row) > 5 and row[5] else 3
            
            if not name:
                results["errors"].append(f"Row {row_num}: Subject Name is required")
                results["failed_count"] += 1
                continue
            if not code:
                results["errors"].append(f"Row {row_num}: Subject Code is required")
                results["failed_count"] += 1
                continue
            if department:
                dept = department
            if not dept or (valid_departments and dept not in valid_departments):
                results["errors"].append(f"Row {row_num}: Invalid department '{dept}'")
                results["failed_count"] += 1
                continue
            if not year or year not in [1, 2, 3]:
                results["errors"].append(f"Row {row_num}: Year must be 1, 2, or 3")
                results["failed_count"] += 1
                continue
            if not subject_type or subject_type not in ["theory", "practical"]:
                results["errors"].append(f"Row {row_num}: Type must be 'theory' or 'practical'")
                results["failed_count"] += 1
                continue
            
            existing = await db.subjects.find_one({"code": code, "branch": dept, "year": year}, {"_id": 0})
            if existing:
                results["errors"].append(f"Row {row_num}: Subject {code} already exists for {dept} Year {year}")
                results["failed_count"] += 1
                continue
            
            subject_id = str(uuid.uuid4())
            await db.subjects.insert_one({
                "id": subject_id,
                "name": name,
                "code": code,
                "branch": dept,
                "year": year,
                "subject_type": subject_type,
                "credits": credits,
                "created_at": datetime.now(timezone.utc).isoformat()
            })
            results["success_count"] += 1
        except Exception as e:
            results["errors"].append(f"Row {row_num}: {str(e)}")
            results["failed_count"] += 1
    
    return results
