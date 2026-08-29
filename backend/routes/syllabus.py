from fastapi import APIRouter, HTTPException, Depends, Query, UploadFile, File
from fastapi.responses import StreamingResponse
from typing import Optional, List
from datetime import datetime, timezone, timedelta
import uuid
import io
import math

from database import db
from auth import get_current_user, check_role
from helpers import _get_lecturer_ids
from models.schemas import UserRole

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl import Workbook
except ImportError:
    pass

router = APIRouter()

# ==================== SYLLABUS PLAN CRUD ====================

@router.post("/syllabus/plans")
async def create_syllabus_plan(
    data: dict,
    current_user: dict = Depends(check_role([UserRole.LECTURER, UserRole.HOD]))
):
    """Create a new syllabus plan for a subject"""
    subject_id = data.get("subject_id")
    branch = data.get("branch")
    year = data.get("year")
    division = data.get("division")
    term_start = data.get("term_start")
    term_end = data.get("term_end")
    weekly_theory_hours = int(data.get("weekly_theory_hours", 0))
    weekly_practical_hours = int(data.get("weekly_practical_hours", 0))
    
    if not all([subject_id, branch, year, term_start, term_end]):
        raise HTTPException(status_code=400, detail="Subject, branch, year, term start and end dates are required")
    
    # Calculate weeks and total lectures
    start = datetime.strptime(term_start, "%Y-%m-%d")
    end = datetime.strptime(term_end, "%Y-%m-%d")
    total_weeks = max(1, math.ceil((end - start).days / 7))
    total_theory = total_weeks * weekly_theory_hours
    total_practical = total_weeks * weekly_practical_hours
    
    # Get subject name
    subject = await db.subjects.find_one({"id": subject_id}, {"_id": 0})
    subject_name = subject.get("name", "Unknown") if subject else "Unknown"
    
    # Check for existing plan
    existing = await db.syllabus_plans.find_one({
        "subject_id": subject_id,
        "lecturer_id": current_user["id"],
        "branch": branch,
        "year": int(year),
        "division": division or "",
        "status": "active"
    }, {"_id": 0})
    
    if existing:
        raise HTTPException(status_code=400, detail="An active plan already exists for this subject. Delete or deactivate it first.")
    
    plan_id = str(uuid.uuid4())
    plan = {
        "id": plan_id,
        "lecturer_id": current_user["id"],
        "lecturer_name": current_user.get("name", ""),
        "subject_id": subject_id,
        "subject_name": subject_name,
        "branch": branch,
        "year": int(year),
        "division": division or "",
        "term_start": term_start,
        "term_end": term_end,
        "weekly_theory_hours": weekly_theory_hours,
        "weekly_practical_hours": weekly_practical_hours,
        "total_weeks": total_weeks,
        "total_theory_lectures": total_theory,
        "total_practical_sessions": total_practical,
        "theory_topics": [],
        "practical_topics": [],
        "status": "active",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.syllabus_plans.insert_one(plan)
    plan.pop("_id", None)
    return plan


@router.get("/syllabus/plans")
async def get_syllabus_plans(
    subject_id: Optional[str] = None,
    branch: Optional[str] = None,
    year: Optional[int] = None,
    lecturer_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Get syllabus plans - lecturers see their own, HODs see department"""
    query = {"status": "active"}
    
    if current_user["role"] == UserRole.LECTURER:
        search_ids = await _get_lecturer_ids(current_user)
        taught_subjects = await db.timetable.distinct("subject_id", {"lecturer_id": {"$in": search_ids}})
        query["$or"] = [
            {"lecturer_id": {"$in": search_ids}},
            {"subject_id": {"$in": taught_subjects}}
        ]
    elif current_user["role"] == UserRole.HOD:
        query["branch"] = current_user.get("department")
        if lecturer_id:
            query["lecturer_id"] = lecturer_id
    
    # Vertical scoping — only for Super Admin
    vertical_id = current_user.get("vertical_id")
    if vertical_id and current_user["role"] == UserRole.SUPER_ADMIN:
        query["vertical_id"] = vertical_id

    if subject_id:
        query["subject_id"] = subject_id
    if branch:
        query["branch"] = branch
    if year:
        query["year"] = int(year)
    
    plans = await db.syllabus_plans.find(query, {"_id": 0}).to_list(100)
    return plans


@router.get("/syllabus/plans/{plan_id}")
async def get_syllabus_plan(plan_id: str, current_user: dict = Depends(get_current_user)):
    plan = await db.syllabus_plans.find_one({"id": plan_id}, {"_id": 0})
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    return plan


@router.put("/syllabus/plans/{plan_id}")
async def update_syllabus_plan(plan_id: str, data: dict, current_user: dict = Depends(get_current_user)):
    """Update syllabus plan topics"""
    plan = await db.syllabus_plans.find_one({"id": plan_id}, {"_id": 0})
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    update_fields = {}
    if "theory_topics" in data:
        update_fields["theory_topics"] = data["theory_topics"]
    if "practical_topics" in data:
        update_fields["practical_topics"] = data["practical_topics"]
    if "term_start" in data:
        update_fields["term_start"] = data["term_start"]
    if "term_end" in data:
        update_fields["term_end"] = data["term_end"]
    if "weekly_theory_hours" in data:
        update_fields["weekly_theory_hours"] = int(data["weekly_theory_hours"])
    if "weekly_practical_hours" in data:
        update_fields["weekly_practical_hours"] = int(data["weekly_practical_hours"])
    
    # Recalculate if dates or hours changed
    ts = data.get("term_start", plan["term_start"])
    te = data.get("term_end", plan["term_end"])
    wth = int(data.get("weekly_theory_hours", plan["weekly_theory_hours"]))
    wph = int(data.get("weekly_practical_hours", plan["weekly_practical_hours"]))
    start = datetime.strptime(ts, "%Y-%m-%d")
    end = datetime.strptime(te, "%Y-%m-%d")
    total_weeks = max(1, math.ceil((end - start).days / 7))
    update_fields["total_weeks"] = total_weeks
    update_fields["total_theory_lectures"] = total_weeks * wth
    update_fields["total_practical_sessions"] = total_weeks * wph
    
    await db.syllabus_plans.update_one({"id": plan_id}, {"$set": update_fields})
    return {"message": "Plan updated successfully"}


@router.delete("/syllabus/plans/{plan_id}")
async def delete_syllabus_plan(plan_id: str, current_user: dict = Depends(get_current_user)):
    await db.syllabus_plans.update_one({"id": plan_id}, {"$set": {"status": "inactive"}})
    return {"message": "Plan deactivated"}


# ==================== TEMPLATE DOWNLOAD/UPLOAD ====================

@router.get("/syllabus/template/{plan_id}")
async def download_plan_template(plan_id: str, current_user: dict = Depends(get_current_user)):
    """Download Excel template for lesson/practical plan"""
    plan = await db.syllabus_plans.find_one({"id": plan_id}, {"_id": 0})
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    wb = Workbook()
    
    header_fill = PatternFill(start_color="A81818", end_color="A81818", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    info_font = Font(bold=True, size=11)
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin')
    )
    
    # Theory sheet
    ws_theory = wb.active
    ws_theory.title = "Lesson Plan"
    ws_theory["A1"] = "Subject:"
    ws_theory["B1"] = plan["subject_name"]
    ws_theory["A2"] = "Total Theory Lectures:"
    ws_theory["B2"] = plan["total_theory_lectures"]
    ws_theory["A3"] = "Term:"
    ws_theory["B3"] = f"{plan['term_start']} to {plan['term_end']}"
    for r in range(1, 4):
        ws_theory.cell(row=r, column=1).font = info_font
    
    headers = ["Sr. No", "Unit/Module", "Topic Title", "Planned Hours"]
    for col, h in enumerate(headers, 1):
        cell = ws_theory.cell(row=5, column=col, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')
        cell.border = thin_border
    
    # Pre-fill row numbers
    for i in range(1, plan["total_theory_lectures"] + 1):
        ws_theory.cell(row=5 + i, column=1, value=i).border = thin_border
        ws_theory.cell(row=5 + i, column=2).border = thin_border
        ws_theory.cell(row=5 + i, column=3).border = thin_border
        ws_theory.cell(row=5 + i, column=4, value=1).border = thin_border
    
    ws_theory.column_dimensions['A'].width = 8
    ws_theory.column_dimensions['B'].width = 20
    ws_theory.column_dimensions['C'].width = 50
    ws_theory.column_dimensions['D'].width = 15
    
    # Practical sheet
    ws_prac = wb.create_sheet("Practical Plan")
    ws_prac["A1"] = "Subject:"
    ws_prac["B1"] = plan["subject_name"]
    ws_prac["A2"] = "Total Practical Sessions:"
    ws_prac["B2"] = plan["total_practical_sessions"]
    ws_prac["A3"] = "Term:"
    ws_prac["B3"] = f"{plan['term_start']} to {plan['term_end']}"
    for r in range(1, 4):
        ws_prac.cell(row=r, column=1).font = info_font
    
    p_headers = ["Sr. No", "Practical Title", "Planned Hours"]
    for col, h in enumerate(p_headers, 1):
        cell = ws_prac.cell(row=5, column=col, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')
        cell.border = thin_border
    
    for i in range(1, plan["total_practical_sessions"] + 1):
        ws_prac.cell(row=5 + i, column=1, value=i).border = thin_border
        ws_prac.cell(row=5 + i, column=2).border = thin_border
        ws_prac.cell(row=5 + i, column=3, value=1).border = thin_border
    
    ws_prac.column_dimensions['A'].width = 8
    ws_prac.column_dimensions['B'].width = 50
    ws_prac.column_dimensions['C'].width = 15
    
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=syllabus_plan_{plan['subject_name']}.xlsx"}
    )


@router.post("/syllabus/plans/{plan_id}/upload")
async def upload_plan_template(
    plan_id: str,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Upload filled lesson/practical plan template"""
    plan = await db.syllabus_plans.find_one({"id": plan_id}, {"_id": 0})
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    contents = await file.read()
    wb = openpyxl.load_workbook(io.BytesIO(contents))
    
    theory_topics = []
    practical_topics = []
    
    # Parse Lesson Plan sheet
    if "Lesson Plan" in wb.sheetnames:
        ws = wb["Lesson Plan"]
        for row in ws.iter_rows(min_row=6, values_only=True):
            if not row or not row[0]:
                continue
            sr = int(row[0]) if row[0] else len(theory_topics) + 1
            unit = str(row[1]).strip() if len(row) > 1 and row[1] else ""
            title = str(row[2]).strip() if len(row) > 2 and row[2] else ""
            hours = int(row[3]) if len(row) > 3 and row[3] else 1
            if title:
                theory_topics.append({
                    "topic_no": sr,
                    "unit": unit,
                    "title": title,
                    "planned_hours": hours,
                    "completed": False
                })
    
    # Parse Practical Plan sheet
    if "Practical Plan" in wb.sheetnames:
        ws = wb["Practical Plan"]
        for row in ws.iter_rows(min_row=6, values_only=True):
            if not row or not row[0]:
                continue
            sr = int(row[0]) if row[0] else len(practical_topics) + 1
            title = str(row[1]).strip() if len(row) > 1 and row[1] else ""
            hours = int(row[2]) if len(row) > 2 and row[2] else 1
            if title:
                practical_topics.append({
                    "practical_no": sr,
                    "title": title,
                    "planned_hours": hours,
                    "completed": False
                })
    
    await db.syllabus_plans.update_one(
        {"id": plan_id},
        {"$set": {"theory_topics": theory_topics, "practical_topics": practical_topics}}
    )
    
    return {
        "message": f"Uploaded {len(theory_topics)} theory topics and {len(practical_topics)} practical topics",
        "theory_count": len(theory_topics),
        "practical_count": len(practical_topics)
    }


# ==================== COVERAGE TRACKING ====================

@router.post("/syllabus/coverage")
async def mark_coverage(data: dict, current_user: dict = Depends(get_current_user)):
    """Mark which topics were covered after attendance"""
    plan_id = data.get("plan_id")
    topics_covered = data.get("topics_covered", [])  # list of topic_no for theory
    practicals_covered = data.get("practicals_covered", [])  # list of practical_no
    date = data.get("date")
    slot_number = data.get("slot_number")
    coverage_type = data.get("type", "theory")  # theory or practical
    batch = data.get("batch")
    
    if not plan_id:
        raise HTTPException(status_code=400, detail="Plan ID is required")
    
    plan = await db.syllabus_plans.find_one({"id": plan_id}, {"_id": 0})
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    # Save coverage record
    coverage_id = str(uuid.uuid4())
    coverage = {
        "id": coverage_id,
        "plan_id": plan_id,
        "lecturer_id": current_user["id"],
        "date": date or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "slot_number": slot_number,
        "type": coverage_type,
        "topics_covered": topics_covered,
        "practicals_covered": practicals_covered,
        "batch": batch,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.syllabus_coverage.insert_one(coverage)
    
    # Update topic completion status in the plan
    if topics_covered:
        theory_topics = plan.get("theory_topics", [])
        for t in theory_topics:
            if t["topic_no"] in topics_covered:
                t["completed"] = True
        await db.syllabus_plans.update_one({"id": plan_id}, {"$set": {"theory_topics": theory_topics}})
    
    if practicals_covered:
        practical_topics = plan.get("practical_topics", [])
        for p in practical_topics:
            if p["practical_no"] in practicals_covered:
                p["completed"] = True
        await db.syllabus_plans.update_one({"id": plan_id}, {"$set": {"practical_topics": practical_topics}})
    
    return {"message": "Coverage recorded", "id": coverage_id}


@router.get("/syllabus/coverage/{plan_id}")
async def get_coverage_history(plan_id: str, current_user: dict = Depends(get_current_user)):
    """Get coverage history for a plan"""
    records = await db.syllabus_coverage.find(
        {"plan_id": plan_id}, {"_id": 0}
    ).sort("date", -1).to_list(500)
    return records


# ==================== ANALYTICS ====================

@router.get("/syllabus/analytics")
async def get_syllabus_analytics(
    branch: Optional[str] = None,
    year: Optional[int] = None,
    division: Optional[str] = None,
    lecturer_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Get syllabus completion analytics"""
    query = {"status": "active"}
    
    if current_user["role"] == UserRole.LECTURER:
        search_ids = await _get_lecturer_ids(current_user)
        taught_subjects = await db.timetable.distinct("subject_id", {"lecturer_id": {"$in": search_ids}})
        query["$or"] = [
            {"lecturer_id": {"$in": search_ids}},
            {"subject_id": {"$in": taught_subjects}}
        ]
    elif current_user["role"] == UserRole.HOD:
        query["branch"] = current_user.get("department")
        if lecturer_id:
            query["lecturer_id"] = lecturer_id
    
    if branch:
        query["branch"] = branch
    if year:
        query["year"] = int(year)
    if division:
        query["division"] = division
    
    plans = await db.syllabus_plans.find(query, {"_id": 0}).to_list(100)
    
    analytics = []
    for plan in plans:
        theory_topics = plan.get("theory_topics", [])
        practical_topics = plan.get("practical_topics", [])
        
        theory_completed = sum(1 for t in theory_topics if t.get("completed"))
        practical_completed = sum(1 for p in practical_topics if p.get("completed"))
        theory_total = len(theory_topics) or 1
        practical_total = len(practical_topics) or 1
        
        # Get actual lectures taken from attendance
        att_query = {
            "subject_id": plan["subject_id"],
            "branch": plan["branch"],
            "year": plan["year"],
        }
        if plan.get("division"):
            att_query["division"] = plan["division"]
        att_query["date"] = {"$gte": plan["term_start"], "$lte": plan["term_end"]}
        
        actual_theory = await db.attendance.count_documents({**att_query, "subject_type": {"$ne": "practical"}})
        actual_practical = await db.attendance.count_documents({**att_query, "subject_type": "practical"})
        
        # Calculate time progress
        start = datetime.strptime(plan["term_start"], "%Y-%m-%d")
        end = datetime.strptime(plan["term_end"], "%Y-%m-%d")
        now = datetime.now()
        total_days = (end - start).days or 1
        elapsed_days = min((now - start).days, total_days)
        time_progress = round((elapsed_days / total_days) * 100)
        
        theory_pct = round((theory_completed / theory_total) * 100) if theory_total > 0 else 0
        practical_pct = round((practical_completed / practical_total) * 100) if practical_total > 0 else 0
        
        # Status
        expected_pct = time_progress
        if theory_pct >= expected_pct - 5:
            status = "on_track"
        elif theory_pct >= expected_pct - 20:
            status = "slightly_behind"
        else:
            status = "behind"
        
        analytics.append({
            "plan_id": plan["id"],
            "subject_id": plan["subject_id"],
            "subject_name": plan["subject_name"],
            "lecturer_name": plan.get("lecturer_name", ""),
            "lecturer_id": plan.get("lecturer_id", ""),
            "branch": plan["branch"],
            "year": plan["year"],
            "division": plan.get("division", ""),
            "term_start": plan["term_start"],
            "term_end": plan["term_end"],
            "total_weeks": plan["total_weeks"],
            "weekly_theory_hours": plan["weekly_theory_hours"],
            "weekly_practical_hours": plan["weekly_practical_hours"],
            "total_theory_planned": plan["total_theory_lectures"],
            "total_practical_planned": plan["total_practical_sessions"],
            "actual_theory_taken": actual_theory,
            "actual_practical_taken": actual_practical,
            "theory_topics_total": len(theory_topics),
            "theory_topics_completed": theory_completed,
            "theory_completion_pct": theory_pct,
            "practical_topics_total": len(practical_topics),
            "practical_topics_completed": practical_completed,
            "practical_completion_pct": practical_pct,
            "time_progress": time_progress,
            "status": status,
            "coverage_of_marks": round(((theory_completed + practical_completed) / max(theory_total + practical_total, 1)) * 100)
        })
    
    return analytics



@router.get("/syllabus/dashboard-overview")
async def get_syllabus_dashboard_overview(
    branch: Optional[str] = None,
    year: Optional[int] = None,
    division: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.HOD, UserRole.SUPER_ADMIN, UserRole.PRINCIPAL]))
):
    """Get syllabus completion overview for dashboard widgets"""
    query = {"status": "active"}
    if current_user["role"] == UserRole.HOD:
        query["branch"] = current_user.get("department")
    if branch:
        query["branch"] = branch
    if year:
        query["year"] = int(year)
    if division:
        query["division"] = division

    plans = await db.syllabus_plans.find(query, {"_id": 0}).to_list(200)

    if not plans:
        return {"subjects": [], "summary": {"total_plans": 0, "avg_theory_pct": 0, "avg_practical_pct": 0, "avg_overall_pct": 0, "on_track": 0, "behind": 0, "slightly_behind": 0}, "divisions": []}

    now = datetime.now()
    subjects = []
    division_map = {}

    for plan in plans:
        theory_topics = plan.get("theory_topics", [])
        practical_topics = plan.get("practical_topics", [])
        theory_completed = sum(1 for t in theory_topics if t.get("completed"))
        practical_completed = sum(1 for p in practical_topics if p.get("completed"))
        theory_total = len(theory_topics) or 1
        practical_total = len(practical_topics) or 1
        theory_pct = round((theory_completed / theory_total) * 100)
        practical_pct = round((practical_completed / practical_total) * 100)
        overall_pct = round(((theory_completed + practical_completed) / max(theory_total + practical_total, 1)) * 100)

        start = datetime.strptime(plan["term_start"], "%Y-%m-%d")
        end = datetime.strptime(plan["term_end"], "%Y-%m-%d")
        total_days = (end - start).days or 1
        elapsed_days = min((now - start).days, total_days)
        time_progress = round((elapsed_days / total_days) * 100)

        if theory_pct >= time_progress - 5:
            status = "on_track"
        elif theory_pct >= time_progress - 20:
            status = "slightly_behind"
        else:
            status = "behind"

        entry = {
            "plan_id": plan["id"],
            "subject_name": plan.get("subject_name", "Unknown"),
            "lecturer_name": plan.get("lecturer_name", ""),
            "branch": plan["branch"],
            "year": plan["year"],
            "division": plan.get("division", ""),
            "theory_pct": theory_pct,
            "practical_pct": practical_pct,
            "overall_pct": overall_pct,
            "time_progress": time_progress,
            "status": status,
        }
        subjects.append(entry)

        # Division aggregation
        div_key = f"{plan['branch']}_Y{plan['year']}_{plan.get('division', 'NA')}"
        if div_key not in division_map:
            division_map[div_key] = {"branch": plan["branch"], "year": plan["year"], "division": plan.get("division", "NA"), "plans": 0, "theory_sum": 0, "practical_sum": 0, "overall_sum": 0, "on_track": 0, "behind": 0, "slightly_behind": 0}
        division_map[div_key]["plans"] += 1
        division_map[div_key]["theory_sum"] += theory_pct
        division_map[div_key]["practical_sum"] += practical_pct
        division_map[div_key]["overall_sum"] += overall_pct
        division_map[div_key][status] += 1

    divisions = []
    for key, d in sorted(division_map.items()):
        n = d["plans"]
        divisions.append({
            "branch": d["branch"], "year": d["year"], "division": d["division"],
            "total_subjects": n,
            "avg_theory_pct": round(d["theory_sum"] / n) if n else 0,
            "avg_practical_pct": round(d["practical_sum"] / n) if n else 0,
            "avg_overall_pct": round(d["overall_sum"] / n) if n else 0,
            "on_track": d["on_track"], "behind": d["behind"], "slightly_behind": d["slightly_behind"],
        })

    total = len(subjects)
    summary = {
        "total_plans": total,
        "avg_theory_pct": round(sum(s["theory_pct"] for s in subjects) / total) if total else 0,
        "avg_practical_pct": round(sum(s["practical_pct"] for s in subjects) / total) if total else 0,
        "avg_overall_pct": round(sum(s["overall_pct"] for s in subjects) / total) if total else 0,
        "on_track": sum(1 for s in subjects if s["status"] == "on_track"),
        "behind": sum(1 for s in subjects if s["status"] == "behind"),
        "slightly_behind": sum(1 for s in subjects if s["status"] == "slightly_behind"),
    }

    return {"subjects": subjects, "summary": summary, "divisions": divisions}




@router.get("/syllabus/completion-report")
async def get_syllabus_completion_report(
    branch: Optional[str] = None,
    year: Optional[int] = None,
    division: Optional[str] = None,
    lecturer_id: Optional[str] = None,
    group_by: Optional[str] = "staff",  # staff, class, department
    current_user: dict = Depends(check_role([UserRole.HOD, UserRole.SUPER_ADMIN, UserRole.PRINCIPAL, UserRole.INSTITUTE_ADMIN]))
):
    """Comprehensive syllabus completion report - staff-wise, class-wise, department-wise"""
    query = {"status": "active"}

    if current_user["role"] == UserRole.HOD:
        query["branch"] = current_user.get("department")
    if branch:
        query["branch"] = branch
    if year:
        query["year"] = int(year)
    if division:
        query["division"] = division
    if lecturer_id:
        query["lecturer_id"] = lecturer_id

    plans = await db.syllabus_plans.find(query, {"_id": 0}).to_list(500)

    if not plans:
        return {"report": [], "summary": {"total_plans": 0}, "group_by": group_by}

    now = datetime.now()
    entries = []
    for plan in plans:
        theory = plan.get("theory_topics", [])
        practical = plan.get("practical_topics", [])
        th_done = sum(1 for t in theory if t.get("completed"))
        pr_done = sum(1 for p in practical if p.get("completed"))
        th_total = len(theory) or 1
        pr_total = len(practical) or 1
        th_pct = round(th_done / th_total * 100)
        pr_pct = round(pr_done / pr_total * 100)
        overall = round((th_done + pr_done) / max(th_total + pr_total, 1) * 100)

        start = datetime.strptime(plan["term_start"], "%Y-%m-%d")
        end = datetime.strptime(plan["term_end"], "%Y-%m-%d")
        total_days = (end - start).days or 1
        elapsed = min((now - start).days, total_days)
        time_pct = round(elapsed / total_days * 100)

        status = "on_track" if th_pct >= time_pct - 5 else ("slightly_behind" if th_pct >= time_pct - 20 else "behind")

        entries.append({
            "plan_id": plan["id"],
            "lecturer_id": plan.get("lecturer_id", ""),
            "lecturer_name": plan.get("lecturer_name", "Unknown"),
            "subject_name": plan.get("subject_name", "Unknown"),
            "branch": plan.get("branch", ""),
            "year": plan.get("year"),
            "division": plan.get("division", ""),
            "theory_completed": th_done,
            "theory_total": len(theory),
            "theory_pct": th_pct,
            "practical_completed": pr_done,
            "practical_total": len(practical),
            "practical_pct": pr_pct,
            "overall_pct": overall,
            "time_progress": time_pct,
            "status": status,
        })

    # Group by requested dimension
    if group_by == "staff":
        grouped = {}
        for e in entries:
            key = e["lecturer_id"]
            if key not in grouped:
                grouped[key] = {"lecturer_name": e["lecturer_name"], "subjects": [], "avg_theory": 0, "avg_practical": 0, "avg_overall": 0}
            grouped[key]["subjects"].append(e)
        for g in grouped.values():
            n = len(g["subjects"])
            g["avg_theory"] = round(sum(s["theory_pct"] for s in g["subjects"]) / n)
            g["avg_practical"] = round(sum(s["practical_pct"] for s in g["subjects"]) / n)
            g["avg_overall"] = round(sum(s["overall_pct"] for s in g["subjects"]) / n)
        report = [{"key": k, **v} for k, v in grouped.items()]
        report.sort(key=lambda x: x["avg_overall"], reverse=True)

    elif group_by == "class":
        grouped = {}
        for e in entries:
            key = f"{e['branch']}_Y{e['year']}_{e['division']}"
            if key not in grouped:
                grouped[key] = {"class_label": f"{e['branch']} Y{e['year']} {e['division']}", "branch": e["branch"], "year": e["year"], "division": e["division"], "subjects": [], "avg_theory": 0, "avg_practical": 0, "avg_overall": 0}
            grouped[key]["subjects"].append(e)
        for g in grouped.values():
            n = len(g["subjects"])
            g["avg_theory"] = round(sum(s["theory_pct"] for s in g["subjects"]) / n)
            g["avg_practical"] = round(sum(s["practical_pct"] for s in g["subjects"]) / n)
            g["avg_overall"] = round(sum(s["overall_pct"] for s in g["subjects"]) / n)
        report = [{"key": k, **v} for k, v in grouped.items()]
        report.sort(key=lambda x: x["key"])

    elif group_by == "department":
        grouped = {}
        for e in entries:
            key = e["branch"]
            if key not in grouped:
                grouped[key] = {"department": e["branch"], "subjects": [], "lecturers": set(), "avg_theory": 0, "avg_practical": 0, "avg_overall": 0}
            grouped[key]["subjects"].append(e)
            grouped[key]["lecturers"].add(e["lecturer_name"])
        for g in grouped.values():
            n = len(g["subjects"])
            g["avg_theory"] = round(sum(s["theory_pct"] for s in g["subjects"]) / n)
            g["avg_practical"] = round(sum(s["practical_pct"] for s in g["subjects"]) / n)
            g["avg_overall"] = round(sum(s["overall_pct"] for s in g["subjects"]) / n)
            g["lecturer_count"] = len(g["lecturers"])
            g["lecturers"] = list(g["lecturers"])
        report = [{"key": k, **v} for k, v in grouped.items()]
        report.sort(key=lambda x: x["avg_overall"], reverse=True)
    else:
        report = entries

    total = len(entries)
    summary = {
        "total_plans": total,
        "avg_theory": round(sum(e["theory_pct"] for e in entries) / total) if total else 0,
        "avg_practical": round(sum(e["practical_pct"] for e in entries) / total) if total else 0,
        "avg_overall": round(sum(e["overall_pct"] for e in entries) / total) if total else 0,
        "on_track": sum(1 for e in entries if e["status"] == "on_track"),
        "behind": sum(1 for e in entries if e["status"] == "behind"),
        "slightly_behind": sum(1 for e in entries if e["status"] == "slightly_behind"),
    }

    return {"report": report, "summary": summary, "group_by": group_by}



# ==================== HOD REPORT DOWNLOAD ====================

@router.get("/syllabus/report/download")
async def download_syllabus_report(
    branch: Optional[str] = None,
    year: Optional[int] = None,
    division: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    current_user: dict = Depends(check_role([UserRole.HOD, UserRole.SUPER_ADMIN, UserRole.PRINCIPAL]))
):
    """Download syllabus completion report as Excel (format matching user's sample)"""
    query = {"status": "active"}
    department = current_user.get("department") if current_user["role"] == UserRole.HOD else branch
    if department:
        query["branch"] = department
    if year:
        query["year"] = int(year)
    if division:
        query["division"] = division
    
    plans = await db.syllabus_plans.find(query, {"_id": 0}).to_list(200)
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Syllabus Completion"
    
    header_fill = PatternFill(start_color="A81818", end_color="A81818", fill_type="solid")
    sub_header_fill = PatternFill(start_color="D4A574", end_color="D4A574", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    sub_font = Font(bold=True, size=10)
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin')
    )
    center = Alignment(horizontal='center', vertical='center', wrap_text=True)
    
    # Title rows
    ws.merge_cells('A1:N1')
    title_cell = ws['A1']
    title_cell.value = f"DEPARTMENT OF {(department or 'ALL').upper()}"
    title_cell.font = Font(bold=True, size=14)
    title_cell.alignment = center
    
    ws.merge_cells('A2:N2')
    ws['A2'].value = "SYLLABUS COMPLETION REPORT"
    ws['A2'].font = Font(bold=True, size=12)
    ws['A2'].alignment = center
    
    class_label = f"CLASS - Y{year or 'ALL'}{division or ''}"
    date_label = f"DATE: {date_from or plans[0]['term_start'] if plans else ''} to {date_to or plans[0]['term_end'] if plans else ''}"
    ws.merge_cells('A3:G3')
    ws['A3'].value = class_label
    ws['A3'].font = Font(bold=True, size=11)
    ws.merge_cells('H3:N3')
    ws['H3'].value = date_label
    ws['H3'].font = Font(bold=True, size=11)
    
    # Headers - matching the sample report format
    headers_row1 = [
        "SN", "Subject", "Name of Faculty",
        "No. of lec.\nas per\nTime Table", "Actual No.\nof lec.\ntaken",
        "Coverage\nof Marks", "% of\nSyllabus\ncovered",
        "No. of Practical as per Time Table", "", "",
        "Actual No. of Practical Taken", "", "",
        "% of Practical Covered"
    ]
    
    row = 5
    for col, h in enumerate(headers_row1, 1):
        cell = ws.cell(row=row, column=col, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center
        cell.border = thin_border
    
    # Merge practical header groups
    ws.merge_cells(start_row=5, start_column=8, end_row=5, end_column=10)
    ws.merge_cells(start_row=5, start_column=11, end_row=5, end_column=13)
    ws.merge_cells(start_row=5, start_column=14, end_row=5, end_column=14)
    
    # Sub-headers for batches
    batch_labels = ["B1", "B2", "B3"]
    for i, label in enumerate(batch_labels):
        for offset in [7, 10, 13]:
            cell = ws.cell(row=6, column=offset + i + 1, value=label)
            cell.fill = sub_header_fill
            cell.font = sub_font
            cell.alignment = center
            cell.border = thin_border
    
    # Empty sub-headers for non-batch columns
    for col in range(1, 8):
        cell = ws.cell(row=6, column=col)
        cell.border = thin_border
    
    # Column widths
    widths = [5, 15, 22, 12, 12, 12, 12, 8, 8, 8, 8, 8, 8, 8]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[chr(64 + i) if i <= 26 else 'N'].width = w
    
    # Data rows
    data_row = 7
    for idx, plan in enumerate(plans, 1):
        theory_topics = plan.get("theory_topics", [])
        practical_topics = plan.get("practical_topics", [])
        theory_completed = sum(1 for t in theory_topics if t.get("completed"))
        practical_completed = sum(1 for p in practical_topics if p.get("completed"))
        theory_total = len(theory_topics) or 1
        practical_total = len(practical_topics) or 1
        
        theory_pct = round((theory_completed / theory_total) * 100)
        practical_pct = round((practical_completed / practical_total) * 100)
        coverage = round(((theory_completed + practical_completed) / max(theory_total + practical_total, 1)) * 100)
        
        row_data = [
            idx,
            plan["subject_name"],
            plan.get("lecturer_name", ""),
            plan["total_theory_lectures"],
            theory_completed,
            coverage,
            theory_pct,
            # Practical planned per batch (divide equally)
            math.ceil(plan["total_practical_sessions"] / 3) if plan["total_practical_sessions"] > 0 else 0,
            math.ceil(plan["total_practical_sessions"] / 3) if plan["total_practical_sessions"] > 0 else 0,
            math.ceil(plan["total_practical_sessions"] / 3) if plan["total_practical_sessions"] > 0 else 0,
            # Actual practical per batch
            math.ceil(practical_completed / 3) if practical_completed > 0 else 0,
            math.ceil(practical_completed / 3) if practical_completed > 0 else 0,
            math.ceil(practical_completed / 3) if practical_completed > 0 else 0,
            practical_pct
        ]
        
        for col, val in enumerate(row_data, 1):
            cell = ws.cell(row=data_row, column=col, value=val)
            cell.border = thin_border
            if col >= 4:
                cell.alignment = center
        
        data_row += 1
    
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=Syllabus_Completion_Report.xlsx"}
    )
