from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone
import uuid

from database import db
from auth import hash_password
from models.schemas import UserRole

router = APIRouter()

# ==================== SEED DATA ====================

@router.post("/seed")
async def seed_database():
    """Flush all data and create initial super admin + default vertical"""
    
    # Clear ALL collections
    collections = await db.list_collection_names()
    for collection_name in collections:
        await db[collection_name].delete_many({})
    
    # Create default vertical: Engineering College
    eng_vertical_id = str(uuid.uuid4())
    await db.verticals.insert_one({
        "id": eng_vertical_id,
        "name": "Engineering College",
        "short_name": "ENG",
        "description": "Sanjay Ghodawat Engineering College - Degree Programs",
        "is_active": True,
        "order": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    
    # Create Super Admin (NOT scoped to any vertical - sees all)
    super_admin_id = str(uuid.uuid4())
    await db.users.insert_one({
        "id": super_admin_id,
        "email": "admin@sginstitute.in",
        "password": hash_password("Sgi@6811#@!"),
        "name": "Super Administrator",
        "role": UserRole.SUPER_ADMIN,
        "phone": "",
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    
    # Set default academic year
    await db.academic_config.insert_one({
        "type": "global",
        "academic_year_start": "2025-06-01",
        "academic_year_end": "2026-05-31",
        "academic_year_label": "2025-26",
        "updated_at": datetime.now(timezone.utc).isoformat(),
    })
    
    return {
        "message": "System initialized. Super Admin + Engineering College vertical created.",
        "default_vertical_id": eng_vertical_id,
    }
