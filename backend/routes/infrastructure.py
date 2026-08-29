from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
from datetime import datetime, timezone
import uuid

from database import db
from auth import get_current_user, check_role
from models.schemas import UserRole, InfrastructureCreate, InfrastructureResponse

router = APIRouter()

# ==================== INFRASTRUCTURE MANAGEMENT ====================

@router.post("/infrastructure", response_model=InfrastructureResponse)
async def create_infrastructure(
    infra_data: InfrastructureCreate,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.INSTITUTE_ADMIN, UserRole.HOD]))
):
    # Auto-set department for HOD
    department = infra_data.department
    if current_user["role"] == UserRole.HOD:
        department = current_user.get("department") or department

    infra_id = str(uuid.uuid4())
    infra_doc = {
        "id": infra_id,
        "name": infra_data.name,
        "room_type": infra_data.room_type,
        "building": infra_data.building,
        "floor": infra_data.floor,
        "capacity": infra_data.capacity,
        "has_projector": infra_data.has_projector,
        "has_ac": infra_data.has_ac,
        "department": department,
        "vertical_id": current_user.get("vertical_id"),
        "is_available": True,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.infrastructure.insert_one(infra_doc)
    return InfrastructureResponse(**infra_doc)

@router.get("/infrastructure", response_model=List[InfrastructureResponse])
async def get_infrastructure(
    room_type: Optional[str] = None,
    department: Optional[str] = None,
    is_available: Optional[bool] = None,
    current_user: dict = Depends(get_current_user)
):
    query = {}

    # Vertical scoping — only for Super Admin
    vertical_id = current_user.get("vertical_id")
    if vertical_id and current_user["role"] == UserRole.SUPER_ADMIN:
        query["vertical_id"] = vertical_id

    # HOD sees only their department infra
    if current_user["role"] == UserRole.HOD:
        query["department"] = current_user.get("department")
    elif department:
        query["department"] = department

    if room_type:
        query["room_type"] = room_type
    if is_available is not None:
        query["is_available"] = is_available
    
    infra_list = await db.infrastructure.find(query, {"_id": 0}).to_list(500)
    return [InfrastructureResponse(**i) for i in infra_list]

@router.get("/infrastructure/{infra_id}", response_model=InfrastructureResponse)
async def get_infrastructure_by_id(
    infra_id: str,
    current_user: dict = Depends(get_current_user)
):
    infra = await db.infrastructure.find_one({"id": infra_id}, {"_id": 0})
    if not infra:
        raise HTTPException(status_code=404, detail="Infrastructure not found")
    return InfrastructureResponse(**infra)

@router.put("/infrastructure/{infra_id}", response_model=InfrastructureResponse)
async def update_infrastructure(
    infra_id: str,
    infra_data: InfrastructureCreate,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.INSTITUTE_ADMIN, UserRole.HOD]))
):
    existing = await db.infrastructure.find_one({"id": infra_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Infrastructure not found")
    
    department = infra_data.department
    if current_user["role"] == UserRole.HOD:
        department = current_user.get("department") or department

    updates = {
        "name": infra_data.name,
        "room_type": infra_data.room_type,
        "building": infra_data.building,
        "floor": infra_data.floor,
        "capacity": infra_data.capacity,
        "has_projector": infra_data.has_projector,
        "has_ac": infra_data.has_ac,
        "department": department,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.infrastructure.update_one({"id": infra_id}, {"$set": updates})
    updated = await db.infrastructure.find_one({"id": infra_id}, {"_id": 0})
    return InfrastructureResponse(**updated)

@router.delete("/infrastructure/{infra_id}")
async def delete_infrastructure(
    infra_id: str,
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.INSTITUTE_ADMIN, UserRole.HOD]))
):
    result = await db.infrastructure.delete_one({"id": infra_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Infrastructure not found")
    return {"message": "Infrastructure deleted"}
