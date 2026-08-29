from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
from datetime import datetime, timezone
import uuid

from database import db
from auth import get_current_user
from models.schemas import UserRole

router = APIRouter()


# ==================== ACADEMIC CONFIG ====================

@router.get("/config/academic")
async def get_academic_config():
    """Get academic year configuration (public - needed for home page)"""
    config = await db.academic_config.find_one({"type": "global"}, {"_id": 0})
    if not config:
        return {"academic_year_start": None, "academic_year_end": None, "academic_year_label": None, "is_configured": False}
    return {
        "academic_year_start": config.get("academic_year_start"),
        "academic_year_end": config.get("academic_year_end"),
        "academic_year_label": config.get("academic_year_label"),
        "is_configured": True,
    }


@router.put("/config/academic")
async def update_academic_config(
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Set academic year start and end dates (Super Admin only)"""
    if current_user["role"] != UserRole.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="Only Super Admin can configure academic year")

    start = data.get("academic_year_start")
    end = data.get("academic_year_end")
    label = data.get("academic_year_label", "")

    if not start or not end:
        raise HTTPException(status_code=400, detail="Both start and end dates required")

    await db.academic_config.update_one(
        {"type": "global"},
        {"$set": {
            "type": "global",
            "academic_year_start": start,
            "academic_year_end": end,
            "academic_year_label": label,
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "updated_by": current_user["id"],
        }},
        upsert=True
    )
    return {"message": "Academic year configured successfully"}


# ==================== VERTICALS (ENTITIES) ====================

@router.get("/verticals")
async def get_verticals():
    """Get all verticals/entities (public - needed for home page)"""
    verticals = await db.verticals.find({}, {"_id": 0}).to_list(50)
    verticals.sort(key=lambda v: v.get("order", 999))
    return verticals


@router.get("/verticals/active")
async def get_active_verticals():
    """Get only active verticals for the home page"""
    verticals = await db.verticals.find({"is_active": True}, {"_id": 0}).to_list(50)
    verticals.sort(key=lambda v: v.get("order", 999))
    return verticals


@router.post("/verticals")
async def create_vertical(
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Create a new vertical/entity (Super Admin only)"""
    if current_user["role"] != UserRole.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="Only Super Admin can manage verticals")

    name = data.get("name", "").strip()
    short_name = data.get("short_name", "").strip()
    description = data.get("description", "").strip()

    if not name:
        raise HTTPException(status_code=400, detail="Vertical name is required")

    # Check duplicate
    existing = await db.verticals.find_one({"name": name}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Vertical with this name already exists")

    count = await db.verticals.count_documents({})
    vertical_id = str(uuid.uuid4())
    vertical = {
        "id": vertical_id,
        "name": name,
        "short_name": short_name or name[:3].upper(),
        "description": description,
        "is_active": True,
        "order": count + 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "created_by": current_user["id"],
    }
    await db.verticals.insert_one(vertical)
    vertical.pop("_id", None)
    return {"message": f"Vertical '{name}' created", "vertical": vertical}


@router.put("/verticals/{vertical_id}")
async def update_vertical(
    vertical_id: str,
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update a vertical (Super Admin only)"""
    if current_user["role"] != UserRole.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="Only Super Admin can manage verticals")

    existing = await db.verticals.find_one({"id": vertical_id}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Vertical not found")

    update = {}
    if "name" in data:
        update["name"] = data["name"].strip()
    if "short_name" in data:
        update["short_name"] = data["short_name"].strip()
    if "description" in data:
        update["description"] = data["description"].strip()
    if "is_active" in data:
        update["is_active"] = data["is_active"]
    if "order" in data:
        update["order"] = data["order"]

    if update:
        update["updated_at"] = datetime.now(timezone.utc).isoformat()
        await db.verticals.update_one({"id": vertical_id}, {"$set": update})

    return {"message": "Vertical updated"}


@router.delete("/verticals/{vertical_id}")
async def delete_vertical(
    vertical_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a vertical and ALL its associated data (Super Admin only)"""
    if current_user["role"] != UserRole.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="Only Super Admin can manage verticals")

    vertical = await db.verticals.find_one({"id": vertical_id}, {"_id": 0})
    if not vertical:
        raise HTTPException(status_code=404, detail="Vertical not found")

    deleted = {}

    # Get all student IDs for attendance cleanup
    student_ids = await db.users.distinct("id", {"vertical_id": vertical_id, "role": UserRole.STUDENT})

    # Delete all users (students, parents, lecturers, HODs, institute admins)
    res = await db.users.delete_many({"vertical_id": vertical_id})
    deleted["users"] = res.deleted_count

    # Delete departments
    res = await db.departments.delete_many({"vertical_id": vertical_id})
    deleted["departments"] = res.deleted_count

    # Delete data collections
    for col_name in ["subjects", "classes", "infrastructure", "timetable", "timetable_locks",
                     "syllabus_plans", "syllabus_tracking", "syllabus_coverage",
                     "mentor_batches", "mentor_meetings", "lecture_adjustments",
                     "special_events", "notices", "marks", "invites", "feedback_ratings",
                     "feedback_comments"]:
        res = await db[col_name].delete_many({"vertical_id": vertical_id})
        deleted[col_name] = res.deleted_count

    # Delete attendance records for this vertical's students
    if student_ids:
        res = await db.attendance.delete_many({"student_id": {"$in": student_ids}})
        deleted["attendance"] = res.deleted_count

    # Delete the vertical itself
    await db.verticals.delete_one({"id": vertical_id})
    deleted["vertical"] = 1

    return {
        "message": f"Vertical '{vertical['name']}' and ALL associated data permanently deleted.",
        "deleted": deleted
    }



@router.get("/institute/departments/by-vertical/{vertical_id}")
async def get_departments_by_vertical(vertical_id: str):
    """Get departments for a vertical (public - needed for dropdowns)"""
    departments = await db.departments.find({"vertical_id": vertical_id}, {"_id": 0}).to_list(100)
    return departments


@router.get("/institute/departments/my")
async def get_my_departments(
    current_user: dict = Depends(get_current_user)
):
    """Get departments for current user's vertical (for dropdowns)"""
    vertical_id = current_user.get("vertical_id")
    if vertical_id:
        departments = await db.departments.find({"vertical_id": vertical_id}, {"_id": 0}).to_list(100)
    else:
        departments = await db.departments.find({}, {"_id": 0}).to_list(200)
    return departments



# ==================== INSTITUTE ADMINS ====================

@router.post("/institute-admins")
async def create_institute_admin(
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Create an Institute Admin for a vertical (Super Admin only)"""
    if current_user["role"] != UserRole.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="Only Super Admin can create Institute Admins")

    from auth import hash_password

    name = data.get("name", "").strip()
    email = data.get("email", "").strip()
    password = data.get("password", "").strip()
    vertical_id = data.get("vertical_id", "").strip()
    phone = data.get("phone", "").strip()

    if not all([name, email, password, vertical_id]):
        raise HTTPException(status_code=400, detail="Name, email, password, and vertical are required")

    # Verify vertical exists
    vertical = await db.verticals.find_one({"id": vertical_id}, {"_id": 0})
    if not vertical:
        raise HTTPException(status_code=404, detail="Vertical not found")

    # Check duplicate
    existing = await db.users.find_one({"email": email}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="User with this email already exists")

    admin_id = str(uuid.uuid4())
    await db.users.insert_one({
        "id": admin_id,
        "email": email,
        "password": hash_password(password),
        "name": name,
        "role": UserRole.INSTITUTE_ADMIN,
        "vertical_id": vertical_id,
        "phone": phone,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "created_by": current_user["id"],
    })

    return {
        "message": f"Institute Admin created for {vertical['name']}",
        "user_id": admin_id,
        "generated_password": password,
    }


@router.get("/institute-admins")
async def get_institute_admins(
    current_user: dict = Depends(get_current_user)
):
    """Get all Institute Admins (Super Admin only)"""
    if current_user["role"] != UserRole.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="Only Super Admin can view Institute Admins")

    admins = await db.users.find(
        {"role": UserRole.INSTITUTE_ADMIN},
        {"_id": 0, "password": 0}
    ).to_list(100)

    # Enrich with vertical name
    for a in admins:
        v = await db.verticals.find_one({"id": a.get("vertical_id")}, {"_id": 0})
        a["vertical_name"] = v["name"] if v else "Unknown"

    return admins


@router.delete("/institute-admins/{admin_id}")
async def delete_institute_admin(
    admin_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete an Institute Admin (Super Admin only)"""
    if current_user["role"] != UserRole.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="Only Super Admin can delete Institute Admins")

    result = await db.users.delete_one({"id": admin_id, "role": UserRole.INSTITUTE_ADMIN})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Institute Admin not found")
    return {"message": "Institute Admin deleted"}


# ==================== INSTITUTE ADMIN - DEPARTMENT & HOD MANAGEMENT ====================

@router.get("/institute/departments")
async def get_institute_departments(
    current_user: dict = Depends(get_current_user)
):
    """Get departments for Institute Admin's vertical"""
    if current_user["role"] not in [UserRole.SUPER_ADMIN, UserRole.INSTITUTE_ADMIN]:
        raise HTTPException(status_code=403, detail="Access denied")

    query = {}
    if current_user["role"] == UserRole.INSTITUTE_ADMIN:
        query["vertical_id"] = current_user.get("vertical_id")

    departments = await db.departments.find(query, {"_id": 0}).to_list(100)
    return departments


@router.post("/institute/departments")
async def create_department(
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Create a department (Institute Admin only)"""
    if current_user["role"] not in [UserRole.SUPER_ADMIN, UserRole.INSTITUTE_ADMIN]:
        raise HTTPException(status_code=403, detail="Access denied")

    name = data.get("name", "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="Department name is required")

    vertical_id = current_user.get("vertical_id") or data.get("vertical_id")
    if not vertical_id:
        raise HTTPException(status_code=400, detail="Vertical ID is required")

    existing = await db.departments.find_one({"name": name, "vertical_id": vertical_id}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Department already exists in this vertical")

    dept_id = str(uuid.uuid4())
    dept = {
        "id": dept_id,
        "name": name,
        "vertical_id": vertical_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "created_by": current_user["id"],
    }
    await db.departments.insert_one(dept)
    dept.pop("_id", None)
    return {"message": f"Department '{name}' created", "department": dept}


@router.put("/institute/departments/{dept_id}")
async def update_department(
    dept_id: str,
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update a department — cascades name change to all related collections"""
    if current_user["role"] not in [UserRole.SUPER_ADMIN, UserRole.INSTITUTE_ADMIN]:
        raise HTTPException(status_code=403, detail="Access denied")

    dept = await db.departments.find_one({"id": dept_id}, {"_id": 0})
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")

    update = {}
    if "name" in data:
        new_name = data["name"].strip()
        old_name = dept.get("name", "")
        update["name"] = new_name

        # Cascade rename across all collections
        if old_name and new_name != old_name:
            await db.users.update_many({"department": old_name}, {"$set": {"department": new_name}})
            await db.subjects.update_many({"branch": old_name}, {"$set": {"branch": new_name}})
            await db.classes.update_many({"branch": old_name}, {"$set": {"branch": new_name}})
            await db.timetable.update_many({"branch": old_name}, {"$set": {"branch": new_name}})
            await db.infrastructure.update_many({"department": old_name}, {"$set": {"department": new_name}})
            await db.mentor_batches.update_many({"branch": old_name}, {"$set": {"branch": new_name}})
            await db.syllabus_plans.update_many({"branch": old_name}, {"$set": {"branch": new_name}})
            await db.lecture_adjustments.update_many({"branch": old_name}, {"$set": {"branch": new_name}})
            await db.special_events.update_many({"branch": old_name}, {"$set": {"branch": new_name}})
            await db.notices.update_many({"department": old_name}, {"$set": {"department": new_name}})

    if update:
        await db.departments.update_one({"id": dept_id}, {"$set": update})
    return {"message": "Department updated"}


@router.delete("/institute/departments/{dept_id}")
async def delete_department(
    dept_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a department"""
    if current_user["role"] not in [UserRole.SUPER_ADMIN, UserRole.INSTITUTE_ADMIN]:
        raise HTTPException(status_code=403, detail="Access denied")

    result = await db.departments.delete_one({"id": dept_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Department not found")
    return {"message": "Department deleted"}


@router.post("/institute/hods")
async def create_hod(
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Create an HOD for a department (Institute Admin only)"""
    if current_user["role"] not in [UserRole.SUPER_ADMIN, UserRole.INSTITUTE_ADMIN]:
        raise HTTPException(status_code=403, detail="Access denied")

    from auth import hash_password

    name = data.get("name", "").strip()
    email = data.get("email", "").strip()
    password = data.get("password", "").strip()
    department = data.get("department", "").strip()
    phone = data.get("phone", "").strip()

    if not all([name, email, password, department]):
        raise HTTPException(status_code=400, detail="Name, email, password, and department are required")

    vertical_id = current_user.get("vertical_id") or data.get("vertical_id")

    existing = await db.users.find_one({"email": email}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="User with this email already exists")

    hod_id = str(uuid.uuid4())
    await db.users.insert_one({
        "id": hod_id,
        "email": email,
        "password": hash_password(password),
        "name": name,
        "role": UserRole.HOD,
        "department": department,
        "vertical_id": vertical_id,
        "phone": phone,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "created_by": current_user["id"],
    })

    return {
        "message": f"HOD created for {department}",
        "user_id": hod_id,
        "generated_password": password,
    }


@router.get("/institute/hods")
async def get_institute_hods(
    current_user: dict = Depends(get_current_user)
):
    """Get HODs for Institute Admin's vertical"""
    if current_user["role"] not in [UserRole.SUPER_ADMIN, UserRole.INSTITUTE_ADMIN]:
        raise HTTPException(status_code=403, detail="Access denied")

    query = {"role": UserRole.HOD}
    if current_user["role"] == UserRole.INSTITUTE_ADMIN:
        query["vertical_id"] = current_user.get("vertical_id")

    hods = await db.users.find(query, {"_id": 0, "password": 0}).to_list(100)
    return hods



@router.put("/institute/hods/{hod_id}")
async def update_hod(
    hod_id: str,
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update an HOD"""
    if current_user["role"] not in [UserRole.SUPER_ADMIN, UserRole.INSTITUTE_ADMIN]:
        raise HTTPException(status_code=403, detail="Access denied")

    update = {}
    for field in ["name", "email", "department", "phone"]:
        if field in data and data[field]:
            update[field] = data[field].strip()
    if "password" in data and data["password"]:
        from auth import hash_password
        update["password"] = hash_password(data["password"])
    if update:
        update["updated_at"] = datetime.now(timezone.utc).isoformat()
        await db.users.update_one({"id": hod_id, "role": UserRole.HOD}, {"$set": update})
    return {"message": "HOD updated"}


@router.delete("/institute/hods/{hod_id}")
async def delete_hod(
    hod_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete an HOD"""
    if current_user["role"] not in [UserRole.SUPER_ADMIN, UserRole.INSTITUTE_ADMIN]:
        raise HTTPException(status_code=403, detail="Access denied")

    result = await db.users.delete_one({"id": hod_id, "role": UserRole.HOD})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="HOD not found")
    return {"message": "HOD deleted"}


@router.put("/institute-admins/{admin_id}")
async def update_institute_admin(
    admin_id: str,
    data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update an Institute Admin"""
    if current_user["role"] != UserRole.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="Only Super Admin can update Institute Admins")

    update = {}
    for field in ["name", "email", "phone", "vertical_id"]:
        if field in data and data[field]:
            update[field] = data[field].strip()
    if "password" in data and data["password"]:
        from auth import hash_password
        update["password"] = hash_password(data["password"])
    if update:
        update["updated_at"] = datetime.now(timezone.utc).isoformat()
        await db.users.update_one({"id": admin_id, "role": UserRole.INSTITUTE_ADMIN}, {"$set": update})
    return {"message": "Institute Admin updated"}
