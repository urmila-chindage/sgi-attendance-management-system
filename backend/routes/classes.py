from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
from datetime import datetime, timezone
import uuid

from database import db
from auth import get_current_user, check_role
from models.schemas import (
    UserRole, ClassCreate, ClassResponse, ClassSubjectCreate, ClassSubjectResponse,
    ClassBatchCreate, ClassBatchResponse, SubjectCreate, SubjectResponse
)
from helpers import _roll_sort_key

router = APIRouter()

# ==================== CLASS MANAGEMENT ====================

@router.post("/classes", response_model=ClassResponse)
async def create_class(
    class_data: ClassCreate,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    class_id = str(uuid.uuid4())
    
    # Verify coordinator if provided
    coordinator = None
    if class_data.coordinator_id:
        coordinator = await db.users.find_one(
            {"id": class_data.coordinator_id, "role": UserRole.LECTURER}, 
            {"_id": 0}
        )
        if not coordinator:
            raise HTTPException(status_code=404, detail="Coordinator not found or is not a lecturer")
    
    # Process subjects if provided
    subjects_list = []
    if class_data.subjects:
        for subj in class_data.subjects:
            subj_id = str(uuid.uuid4())
            subj_doc = {
                "id": subj_id,
                "name": subj.name,
                "code": subj.code,
                "branch": class_data.branch,
                "year": class_data.year,
                "subject_type": subj.subject_type,
                "credits": subj.credits,
                "class_id": class_id,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.subjects.insert_one(subj_doc)
            subjects_list.append(ClassSubjectResponse(
                id=subj_id,
                name=subj.name,
                code=subj.code,
                subject_type=subj.subject_type,
                credits=subj.credits
            ))
    
    class_doc = {
        "id": class_id,
        "branch": class_data.branch,
        "year": class_data.year,
        "division": class_data.division,
        "section": class_data.section,
        "coordinator_id": class_data.coordinator_id,
        "practical_batch_count": class_data.practical_batch_count,
        "student_count": 0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.classes.insert_one(class_doc)
    
    return ClassResponse(
        id=class_id,
        branch=class_data.branch,
        year=class_data.year,
        division=class_data.division,
        section=class_data.section,
        student_count=0,
        subjects=subjects_list,
        coordinator_id=class_data.coordinator_id,
        coordinator_name=coordinator["name"] if coordinator else None,
        coordinator_email=coordinator["email"] if coordinator else None,
        coordinator_phone=coordinator.get("phone") if coordinator else None,
        practical_batch_count=class_data.practical_batch_count
    )

@router.put("/classes/{class_id}/coordinator")
async def update_class_coordinator(
    class_id: str,
    coordinator_id: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Update or remove class coordinator"""
    cls = await db.classes.find_one({"id": class_id}, {"_id": 0})
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")
    
    coordinator = None
    if coordinator_id:
        coordinator = await db.users.find_one(
            {"id": coordinator_id, "role": UserRole.LECTURER}, 
            {"_id": 0}
        )
        if not coordinator:
            raise HTTPException(status_code=404, detail="Coordinator not found or is not a lecturer")
    
    await db.classes.update_one(
        {"id": class_id},
        {"$set": {"coordinator_id": coordinator_id}}
    )
    
    return {
        "message": "Coordinator updated successfully",
        "coordinator_id": coordinator_id,
        "coordinator_name": coordinator["name"] if coordinator else None,
        "coordinator_email": coordinator["email"] if coordinator else None,
        "coordinator_phone": coordinator.get("phone") if coordinator else None
    }


@router.put("/classes/{class_id}/batch-count")
async def update_class_batch_count(
    class_id: str,
    batch_count: int,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Update the number of practical batches for a class (1, 2, or 3)"""
    if batch_count not in [1, 2, 3]:
        raise HTTPException(status_code=400, detail="Batch count must be 1, 2, or 3")
    
    cls = await db.classes.find_one({"id": class_id}, {"_id": 0})
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")
    
    # HOD can only update classes in their department
    if current_user["role"] == UserRole.HOD and cls["branch"] != current_user["department"]:
        raise HTTPException(status_code=403, detail="Can only update classes in your department")
    
    await db.classes.update_one(
        {"id": class_id},
        {"$set": {"practical_batch_count": batch_count}}
    )
    
    return {
        "message": f"Practical batch count updated to {batch_count}",
        "class_id": class_id,
        "practical_batch_count": batch_count
    }


@router.get("/classes", response_model=List[ClassResponse])
async def get_classes(
    branch: Optional[str] = None,
    year: Optional[int] = None,
    current_user: dict = Depends(get_current_user)
):
    query = {}
    if branch:
        query["branch"] = branch
    if year:
        query["year"] = year
    
    # Vertical scoping — only for Super Admin (other roles use dept scoping)
    vertical_id = current_user.get("vertical_id")
    if vertical_id and current_user["role"] == UserRole.SUPER_ADMIN:
        query["vertical_id"] = vertical_id

    if current_user["role"] == UserRole.HOD:
        query["branch"] = current_user["department"]
    
    classes = await db.classes.find(query, {"_id": 0}).to_list(100)
    
    if not classes:
        return []
    
    # Batch fetch: Collect unique branch/year/division combinations for student counts
    class_keys = [(cls["branch"], cls["year"], cls["division"]) for cls in classes]
    unique_keys = list(set(class_keys))
    
    # Batch query for student counts using aggregation
    student_counts_pipeline = [
        {"$match": {"role": UserRole.STUDENT}},
        {"$group": {
            "_id": {"department": "$department", "year": "$year", "division": "$division"},
            "count": {"$sum": 1}
        }}
    ]
    student_counts_result = await db.users.aggregate(student_counts_pipeline).to_list(500)
    student_counts_map = {
        (r["_id"]["department"], r["_id"]["year"], r["_id"]["division"]): r["count"]
        for r in student_counts_result
    }
    
    # Batch fetch: Get all subjects for branch/year combinations
    branch_year_combos = list(set((cls["branch"], cls["year"]) for cls in classes))
    subjects_query = {"$or": [{"branch": b, "year": y} for b, y in branch_year_combos]} if branch_year_combos else {}
    all_subjects = await db.subjects.find(subjects_query, {"_id": 0}).to_list(500) if subjects_query else []
    subjects_map = {}
    for s in all_subjects:
        key = (s["branch"], s["year"])
        if key not in subjects_map:
            subjects_map[key] = []
        subjects_map[key].append(s)
    
    # Batch fetch: Get all coordinators
    coordinator_ids = [cls["coordinator_id"] for cls in classes if cls.get("coordinator_id")]
    coordinators_map = {}
    if coordinator_ids:
        coordinators = await db.users.find({"id": {"$in": coordinator_ids}}, {"_id": 0}).to_list(100)
        coordinators_map = {c["id"]: c for c in coordinators}
    
    result = []
    for cls in classes:
        # Get student count from batched result
        count = student_counts_map.get((cls["branch"], cls["year"], cls["division"]), 0)
        
        # Get subjects from batched result
        subjects = subjects_map.get((cls["branch"], cls["year"]), [])
        subjects_list = [
            ClassSubjectResponse(
                id=s["id"],
                name=s["name"],
                code=s["code"],
                subject_type=s["subject_type"],
                credits=s.get("credits", 3)
            ) for s in subjects
        ]
        
        # Get coordinator from batched result
        coordinator = coordinators_map.get(cls.get("coordinator_id"))
        
        result.append(ClassResponse(
            id=cls["id"],
            branch=cls["branch"],
            year=cls["year"],
            division=cls["division"],
            section=cls.get("section"),
            student_count=count,
            subjects=subjects_list,
            coordinator_id=cls.get("coordinator_id"),
            coordinator_name=coordinator["name"] if coordinator else None,
            coordinator_email=coordinator["email"] if coordinator else None,
            coordinator_phone=coordinator.get("phone") if coordinator else None,
            practical_batch_count=cls.get("practical_batch_count", 3)
        ))
    
    return result

# IMPORTANT: This route must come BEFORE /classes/{class_id} to prevent path parameter matching
@router.get("/classes/batch-count")
async def get_batch_count_by_class_params(
    branch: str,
    year: int,
    division: str,
    current_user: dict = Depends(get_current_user)
):
    """Get the number of practical batches for a class by branch/year/division"""
    cls = await db.classes.find_one({
        "branch": branch,
        "year": year,
        "division": division
    }, {"_id": 0})
    
    if not cls:
        # Default to 3 batches if class not found
        return {
            "branch": branch,
            "year": year,
            "division": division,
            "practical_batch_count": 3
        }
    
    return {
        "class_id": cls["id"],
        "branch": cls["branch"],
        "year": cls["year"],
        "division": cls["division"],
        "practical_batch_count": cls.get("practical_batch_count", 3)
    }


@router.get("/classes/{class_id}", response_model=ClassResponse)
async def get_class(
    class_id: str,
    current_user: dict = Depends(get_current_user)
):
    cls = await db.classes.find_one({"id": class_id}, {"_id": 0})
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")
    
    # Get student count
    count = await db.users.count_documents({
        "role": UserRole.STUDENT,
        "department": cls["branch"],
        "year": cls["year"],
        "division": cls["division"]
    })
    
    # Get subjects
    subjects = await db.subjects.find({
        "branch": cls["branch"],
        "year": cls["year"]
    }, {"_id": 0}).to_list(50)
    
    subjects_list = [
        ClassSubjectResponse(
            id=s["id"],
            name=s["name"],
            code=s["code"],
            subject_type=s["subject_type"],
            credits=s.get("credits", 3)
        ) for s in subjects
    ]
    
    return ClassResponse(
        id=cls["id"],
        branch=cls["branch"],
        year=cls["year"],
        division=cls["division"],
        section=cls.get("section"),
        student_count=count,
        subjects=subjects_list,
        practical_batch_count=cls.get("practical_batch_count", 3)
    )

@router.get("/classes/{class_id}/batch-count")
async def get_class_batch_count(
    class_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get the number of practical batches for a class"""
    cls = await db.classes.find_one({"id": class_id}, {"_id": 0})
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")
    
    return {
        "class_id": class_id,
        "branch": cls["branch"],
        "year": cls["year"],
        "division": cls["division"],
        "practical_batch_count": cls.get("practical_batch_count", 3)
    }


# Add subjects to existing class
@router.post("/classes/{class_id}/subjects")
async def add_subject_to_class(
    class_id: str,
    subject_data: ClassSubjectCreate,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    # Get class
    cls = await db.classes.find_one({"id": class_id}, {"_id": 0})
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")
    
    # Create subject linked to class
    subject_id = str(uuid.uuid4())
    subject_doc = {
        "id": subject_id,
        "name": subject_data.name,
        "code": subject_data.code,
        "branch": cls["branch"],
        "year": cls["year"],
        "subject_type": subject_data.subject_type,
        "credits": subject_data.credits,
        "class_id": class_id,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.subjects.insert_one(subject_doc)
    
    return ClassSubjectResponse(
        id=subject_id,
        name=subject_data.name,
        code=subject_data.code,
        subject_type=subject_data.subject_type,
        credits=subject_data.credits
    )

@router.delete("/classes/{class_id}")
async def delete_class(
    class_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    result = await db.classes.delete_one({"id": class_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Class not found")
    return {"message": "Class deleted"}

# ==================== SUBJECT MANAGEMENT ====================

@router.post("/subjects", response_model=SubjectResponse)
async def create_subject(
    subject_data: SubjectCreate,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    subject_id = str(uuid.uuid4())
    subject_doc = {
        "id": subject_id,
        **subject_data.model_dump(),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.subjects.insert_one(subject_doc)
    return SubjectResponse(**subject_doc)

@router.get("/subjects", response_model=List[SubjectResponse])
async def get_subjects(
    branch: Optional[str] = None,
    year: Optional[int] = None,
    current_user: dict = Depends(get_current_user)
):
    query = {}
    if branch:
        query["branch"] = branch
    if year:
        query["year"] = year
    
    # Vertical scoping — only for Super Admin
    vertical_id = current_user.get("vertical_id")
    if vertical_id and current_user["role"] == UserRole.SUPER_ADMIN:
        query["vertical_id"] = vertical_id
    
    subjects = await db.subjects.find(query, {"_id": 0}).to_list(100)
    return [SubjectResponse(**s) for s in subjects]

@router.delete("/subjects/{subject_id}")
async def delete_subject(
    subject_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    result = await db.subjects.delete_one({"id": subject_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Subject not found")
    return {"message": "Subject deleted"}
