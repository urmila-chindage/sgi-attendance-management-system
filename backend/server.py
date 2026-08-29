from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from pathlib import Path
import os

# Load environment
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Import database (initializes connection)
from database import client

# Import route modules
from routes import (
    auth, notices, users, bulk_upload, classes, infrastructure,
    timetable, attendance, marks, mentor, events, reports,
    admin, voice, seed, syllabus, feedback, verticals, executive, iam
)

# Create FastAPI app
app = FastAPI(title="SGI Attendance Management System")

# Include all routers under /api prefix
for module in [
    auth, notices, users, bulk_upload, classes, infrastructure,
    timetable, attendance, marks, mentor, events, reports,
    admin, voice, seed, syllabus, feedback, verticals, executive, iam
]:
    app.include_router(module.router, prefix="/api")

# Root endpoint
@app.get("/api/")
async def root():
    return {"message": "SGI Attendance Management System API"}

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
