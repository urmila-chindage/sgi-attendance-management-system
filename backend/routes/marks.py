from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from typing import List, Optional
from datetime import datetime, timezone
from pathlib import Path
import uuid, io, os

from database import db
from auth import get_current_user, check_role
from helpers import _roll_sort_key
from models.schemas import (
    UserRole, UserResponse, MarksCreate, MarksBulkCreate, MarksResponse,
    TestCreate, TestResponse, TestMarksEntry, TestMarksResponse
)

router = APIRouter()
ROOT_DIR = Path(__file__).parent.parent

# ==================== MARKS MANAGEMENT ====================

@router.post("/marks/bulk")
async def update_bulk_marks(
    data: MarksBulkCreate,
    current_user: dict = Depends(check_role([UserRole.LECTURER, UserRole.HOD, UserRole.PRINCIPAL]))
):
    for mark in data.marks:
        student_id = mark["student_id"]
        
        # Get student info
        student = await db.users.find_one({"id": student_id}, {"_id": 0})
        
        existing = await db.marks.find_one({
            "student_id": student_id,
            "subject_id": data.subject_id
        }, {"_id": 0})
        
        update_data = {}
        if "ct1_marks" in mark and mark["ct1_marks"] is not None:
            update_data["ct1_marks"] = mark["ct1_marks"]
        if "ct2_marks" in mark and mark["ct2_marks"] is not None:
            update_data["ct2_marks"] = mark["ct2_marks"]
        
        if existing:
            await db.marks.update_one(
                {"id": existing["id"]},
                {"$set": {**update_data, "updated_at": datetime.now(timezone.utc).isoformat()}}
            )
        else:
            mark_id = str(uuid.uuid4())
            mark_doc = {
                "id": mark_id,
                "student_id": student_id,
                "student_name": student["name"] if student else "Unknown",
                "enrollment_no": student.get("enrollment_no", "") if student else "",
                "subject_id": data.subject_id,
                "ct1_marks": mark.get("ct1_marks"),
                "ct2_marks": mark.get("ct2_marks"),
                "max_marks": 20,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.marks.insert_one(mark_doc)
    
    return {"message": "Marks updated successfully"}

@router.get("/marks", response_model=List[MarksResponse])
async def get_marks(
    student_id: Optional[str] = None,
    subject_id: Optional[str] = None,
    branch: Optional[str] = None,
    year: Optional[int] = None,
    division: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    query = {}
    
    if student_id:
        query["student_id"] = student_id
    if subject_id:
        query["subject_id"] = subject_id
    
    # Role-based filtering
    if current_user["role"] == UserRole.STUDENT:
        query["student_id"] = current_user["id"]
    elif current_user["role"] == UserRole.PARENT:
        if current_user.get("ward_id"):
            query["student_id"] = current_user["ward_id"]
        else:
            return []
    elif current_user["role"] == UserRole.HOD:
        students = await db.users.find({
            "role": UserRole.STUDENT,
            "department": current_user["department"]
        }, {"_id": 0, "id": 1}).to_list(1000)
        student_ids = [s["id"] for s in students]
        if student_ids:
            query["student_id"] = {"$in": student_ids}
    elif current_user["role"] == UserRole.SUPER_ADMIN:
        # Vertical scoping
        vertical_id = current_user.get("vertical_id")
        if vertical_id:
            v_students = await db.users.distinct("id", {"role": UserRole.STUDENT, "vertical_id": vertical_id})
            query["student_id"] = {"$in": v_students}
    
    marks = await db.marks.find(query, {"_id": 0}).to_list(1000)
    
    # Enrich with subject names
    result = []
    for m in marks:
        subject = await db.subjects.find_one({"id": m["subject_id"]}, {"_id": 0})
        result.append(MarksResponse(
            id=m["id"],
            student_id=m["student_id"],
            student_name=m.get("student_name", "Unknown"),
            enrollment_no=m.get("enrollment_no", ""),
            subject_id=m["subject_id"],
            subject_name=subject["name"] if subject else "Unknown",
            ct1_marks=m.get("ct1_marks"),
            ct2_marks=m.get("ct2_marks"),
            max_marks=m.get("max_marks", 20)
        ))
    
    return result

@router.get("/marks/students")
async def get_students_for_marks(
    branch: str,
    year: int,
    division: str,
    subject_id: str,
    current_user: dict = Depends(check_role([UserRole.LECTURER, UserRole.HOD, UserRole.PRINCIPAL, UserRole.SUPER_ADMIN]))
):
    # Get all students in this class
    students = await db.users.find({
        "role": UserRole.STUDENT,
        "department": branch,
        "year": year,
        "division": division
    }, {"_id": 0, "password": 0}).to_list(100)
    
    # Get existing marks
    existing_marks = await db.marks.find({"subject_id": subject_id}, {"_id": 0}).to_list(100)
    marks_map = {m["student_id"]: m for m in existing_marks}
    
    result = []
    for student in students:
        existing = marks_map.get(student["id"], {})
        result.append({
            "id": student["id"],
            "name": student["name"],
            "enrollment_no": student.get("enrollment_no", ""),
            "ct1_marks": existing.get("ct1_marks"),
            "ct2_marks": existing.get("ct2_marks")
        })
    
    return result

# ==================== TEST MANAGEMENT ====================

@router.post("/tests")
async def create_test(
    test_data: TestCreate,
    current_user: dict = Depends(check_role([UserRole.LECTURER, UserRole.HOD]))
):
    """Create a new test"""
    test_id = str(uuid.uuid4())
    
    # Get subject name if provided
    subject_name = None
    if test_data.subject_id:
        subject = await db.subjects.find_one({"id": test_data.subject_id}, {"_id": 0})
        if subject:
            subject_name = subject["name"]
    
    test_doc = {
        "id": test_id,
        "test_name": test_data.test_name,
        "date": test_data.date,
        "min_marks": test_data.min_marks,
        "max_marks": test_data.max_marks,
        "branch": test_data.branch,
        "year": test_data.year,
        "division": test_data.division,
        "subject_id": test_data.subject_id,
        "subject_name": subject_name,
        "created_by": current_user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "is_finalized": False
    }
    
    await db.tests.insert_one(test_doc)
    
    return TestResponse(
        id=test_id,
        test_name=test_data.test_name,
        date=test_data.date,
        min_marks=test_data.min_marks,
        max_marks=test_data.max_marks,
        branch=test_data.branch,
        year=test_data.year,
        division=test_data.division,
        subject_id=test_data.subject_id,
        subject_name=subject_name,
        created_by=current_user["id"],
        created_by_name=current_user["name"],
        created_at=test_doc["created_at"],
        is_finalized=False
    )

@router.get("/tests")
async def get_tests(
    branch: Optional[str] = None,
    year: Optional[int] = None,
    division: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Get all tests with optional filters"""
    query = {}
    
    # Role-based filtering
    if current_user["role"] == UserRole.LECTURER:
        query["created_by"] = current_user["id"]
    elif current_user["role"] == UserRole.HOD:
        query["branch"] = current_user["department"]
    
    if branch:
        query["branch"] = branch
    if year:
        query["year"] = year
    if division:
        query["division"] = division
    
    tests = await db.tests.find(query, {"_id": 0}).sort("created_at", -1).to_list(100)
    
    result = []
    for test in tests:
        creator = await db.users.find_one({"id": test["created_by"]}, {"_id": 0})
        result.append(TestResponse(
            id=test["id"],
            test_name=test["test_name"],
            date=test["date"],
            min_marks=test.get("min_marks", 0),
            max_marks=test["max_marks"],
            branch=test["branch"],
            year=test["year"],
            division=test["division"],
            subject_id=test.get("subject_id"),
            subject_name=test.get("subject_name"),
            created_by=test["created_by"],
            created_by_name=creator["name"] if creator else "Unknown",
            created_at=test["created_at"],
            is_finalized=test.get("is_finalized", False)
        ))
    
    return result

@router.get("/tests/{test_id}")
async def get_test(
    test_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get test details with students and marks"""
    test = await db.tests.find_one({"id": test_id}, {"_id": 0})
    if not test:
        raise HTTPException(status_code=404, detail="Test not found")
    
    # Get students for this class
    students = await db.users.find({
        "role": UserRole.STUDENT,
        "department": test["branch"],
        "year": test["year"],
        "division": test["division"]
    }, {"_id": 0, "password": 0}).to_list(200)
    students.sort(key=_roll_sort_key)
    
    # Get existing test marks
    test_marks = await db.test_marks.find({"test_id": test_id}, {"_id": 0}).to_list(200)
    marks_map = {m["student_id"]: m for m in test_marks}
    
    # Build student list with marks
    students_with_marks = []
    for student in students:
        existing = marks_map.get(student["id"], {})
        students_with_marks.append({
            "student_id": student["id"],
            "student_name": student["name"],
            "enrollment_no": student.get("enrollment_no", ""),
            "roll_number": student.get("roll_number", ""),
            "obtained_marks": existing.get("obtained_marks")
        })
    
    # Sort by roll number numerically
    students_with_marks.sort(key=_roll_sort_key)
    
    creator = await db.users.find_one({"id": test["created_by"]}, {"_id": 0})
    
    return {
        "test": {
            "id": test["id"],
            "test_name": test["test_name"],
            "date": test["date"],
            "min_marks": test.get("min_marks", 0),
            "max_marks": test["max_marks"],
            "branch": test["branch"],
            "year": test["year"],
            "division": test["division"],
            "subject_id": test.get("subject_id"),
            "subject_name": test.get("subject_name"),
            "created_by": test["created_by"],
            "created_by_name": creator["name"] if creator else "Unknown",
            "created_at": test["created_at"],
            "is_finalized": test.get("is_finalized", False)
        },
        "students": students_with_marks
    }

@router.post("/tests/{test_id}/marks")
async def save_test_marks(
    test_id: str,
    data: TestMarksEntry,
    current_user: dict = Depends(check_role([UserRole.LECTURER, UserRole.HOD]))
):
    """Save marks for a test"""
    test = await db.tests.find_one({"id": test_id}, {"_id": 0})
    if not test:
        raise HTTPException(status_code=404, detail="Test not found")
    
    # Save marks for each student
    for entry in data.marks:
        student_id = entry.get("student_id")
        obtained_marks = entry.get("obtained_marks")
        
        if student_id and obtained_marks is not None:
            # Validate marks
            if obtained_marks < test.get("min_marks", 0) or obtained_marks > test["max_marks"]:
                continue  # Skip invalid marks
            
            await db.test_marks.update_one(
                {"test_id": test_id, "student_id": student_id},
                {"$set": {
                    "test_id": test_id,
                    "student_id": student_id,
                    "obtained_marks": obtained_marks,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }},
                upsert=True
            )
    
    return {"message": "Marks saved successfully"}

@router.post("/tests/{test_id}/finalize")
async def finalize_test(
    test_id: str,
    current_user: dict = Depends(check_role([UserRole.LECTURER, UserRole.HOD]))
):
    """Finalize test to lock marks"""
    result = await db.tests.update_one(
        {"id": test_id},
        {"$set": {"is_finalized": True}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Test not found")
    return {"message": "Test finalized successfully"}

@router.delete("/tests/{test_id}")
async def delete_test(
    test_id: str,
    current_user: dict = Depends(check_role([UserRole.LECTURER, UserRole.HOD]))
):
    """Delete a test"""
    test = await db.tests.find_one({"id": test_id}, {"_id": 0})
    if not test:
        raise HTTPException(status_code=404, detail="Test not found")
    
    if current_user["role"] == UserRole.LECTURER and test["created_by"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="You can only delete tests you created")
    
    await db.tests.delete_one({"id": test_id})
    await db.test_marks.delete_many({"test_id": test_id})
    return {"message": "Test deleted successfully"}

@router.get("/tests/{test_id}/report/pdf")
async def generate_test_report_pdf(
    test_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Generate PDF report for test"""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    import requests
    
    test = await db.tests.find_one({"id": test_id}, {"_id": 0})
    if not test:
        raise HTTPException(status_code=404, detail="Test not found")
    
    # Get students with marks
    students = await db.users.find({
        "role": UserRole.STUDENT,
        "department": test["branch"],
        "year": test["year"],
        "division": test["division"]
    }, {"_id": 0, "password": 0}).to_list(200)
    
    test_marks = await db.test_marks.find({"test_id": test_id}, {"_id": 0}).to_list(200)
    marks_map = {m["student_id"]: m for m in test_marks}
    
    # Build data
    student_data = []
    for student in students:
        existing = marks_map.get(student["id"], {})
        obtained = existing.get("obtained_marks")
        student_data.append({
            "roll_number": student.get("roll_number", student.get("enrollment_no", "")),
            "name": student["name"],
            "obtained_marks": obtained
        })
    
    student_data.sort(key=_roll_sort_key)
    
    # Calculate statistics
    appeared = [s for s in student_data if s["obtained_marks"] is not None]
    total_appeared = len(appeared)
    
    if total_appeared > 0:
        marks_list = [s["obtained_marks"] for s in appeared]
        min_marks_scored = min(marks_list)
        max_marks_scored = max(marks_list)
        passing_marks = test["max_marks"] * 0.4  # 40% to pass
        passed = sum(1 for m in marks_list if m >= passing_marks)
        failed = total_appeared - passed
        above_60 = sum(1 for m in marks_list if m >= test["max_marks"] * 0.6)
        pass_percentage = round((passed / total_appeared) * 100, 2)
    else:
        min_marks_scored = max_marks_scored = 0
        passed = failed = above_60 = 0
        pass_percentage = 0
    
    # Generate PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=0.3*inch, bottomMargin=0.5*inch, leftMargin=0.5*inch, rightMargin=0.5*inch)
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=14, alignment=TA_CENTER, spaceAfter=4)
    subtitle_style = ParagraphStyle('Subtitle', parent=styles['Normal'], fontSize=11, alignment=TA_CENTER, spaceAfter=6)
    center_style = ParagraphStyle('Center', parent=styles['Normal'], fontSize=12, alignment=TA_CENTER, spaceAfter=8)
    test_name_style = ParagraphStyle('TestName', parent=styles['Heading2'], fontSize=13, alignment=TA_CENTER, spaceAfter=4)
    
    elements = []
    
    # Header Banner - full page width
    try:
        banner_url = "https://customer-assets.emergentagent.com/job_003c830a-30e2-4d0e-b873-09e491dfcf92/artifacts/r8eqkrpp_banner.jpg"
        banner_response = requests.get(banner_url, timeout=10)
        if banner_response.status_code == 200:
            banner_data = io.BytesIO(banner_response.content)
            # Full page width (A4 width minus margins = ~7.5 inches)
            banner = Image(banner_data, width=7.5*inch, height=1.5*inch)
            elements.append(banner)
            elements.append(Spacer(1, 12))
    except:
        elements.append(Paragraph("SANJAY GHODAWAT INSTITUTE", title_style))
    
    # Department
    elements.append(Paragraph(f"Department of {test['branch']}", subtitle_style))
    
    # Test name - after department
    elements.append(Paragraph(f"<b>{test['test_name']}</b>", test_name_style))
    
    # Subject name if available - after test name
    if test.get("subject_name"):
        elements.append(Paragraph(f"Subject: {test['subject_name']}", subtitle_style))
    
    elements.append(Spacer(1, 8))
    
    # Test info row - Date (left) and Class (right)
    date_str = test["date"]
    class_info = f"Class: {test['branch']} Year {test['year']} Div {test['division']}"
    
    info_data = [[
        Paragraph(f"<b>Date:</b> {date_str}", styles['Normal']),
        Paragraph(f"<b>{class_info}</b>", ParagraphStyle('Right', alignment=TA_RIGHT))
    ]]
    info_table = Table(info_data, colWidths=[3*inch, 4*inch])
    elements.append(info_table)
    elements.append(Spacer(1, 8))
    
    # Max marks
    elements.append(Paragraph(f"(Max Marks: {test['max_marks']})", ParagraphStyle('MaxMarks', alignment=TA_CENTER, fontSize=10)))
    elements.append(Spacer(1, 12))
    
    # Student marks table
    table_data = [["Sr.", "Roll No.", "Student Name", "Marks Obtained"]]
    for idx, s in enumerate(student_data, 1):
        marks_display = str(s["obtained_marks"]) if s["obtained_marks"] is not None else "AB"
        table_data.append([str(idx), s["roll_number"], s["name"], marks_display])
    
    marks_table = Table(table_data, colWidths=[0.5*inch, 1.2*inch, 3.5*inch, 1.3*inch])
    marks_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.Color(0.66, 0.1, 0.1)),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('ALIGN', (2, 1), (2, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('TOPPADDING', (0, 0), (-1, 0), 10),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.Color(0.95, 0.95, 0.95)])
    ]))
    elements.append(marks_table)
    elements.append(Spacer(1, 24))
    
    # Result analysis table
    elements.append(Paragraph("<b>Result Analysis</b>", styles['Heading3']))
    elements.append(Spacer(1, 8))
    
    analysis_data = [
        ["Parameter", "Value"],
        ["No. of Students Appeared", str(total_appeared)],
        ["Minimum Marks Scored", str(min_marks_scored)],
        ["Maximum Marks Scored", str(max_marks_scored)],
        ["No. of Students Passed", str(passed)],
        ["No. of Students Failed", str(failed)],
        ["Students Scored > 60%", str(above_60)],
        ["Pass Percentage", f"{pass_percentage}%"]
    ]
    
    analysis_table = Table(analysis_data, colWidths=[3*inch, 2*inch])
    analysis_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.Color(0.2, 0.4, 0.6)),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.Color(0.9, 0.95, 1)])
    ]))
    elements.append(analysis_table)
    elements.append(Spacer(1, 40))
    
    # Signature section - Course Teacher (left) and HOD (right)
    signature_data = [[
        Paragraph("_______________________<br/><b>Course Teacher</b>", ParagraphStyle('SigLeft', alignment=TA_CENTER, fontSize=10)),
        Paragraph("", styles['Normal']),
        Paragraph("_______________________<br/><b>HOD</b>", ParagraphStyle('SigRight', alignment=TA_CENTER, fontSize=10))
    ]]
    sig_table = Table(signature_data, colWidths=[2.5*inch, 2*inch, 2.5*inch])
    sig_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP')
    ]))
    elements.append(sig_table)
    
    doc.build(elements)
    buffer.seek(0)
    
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=test_report_{test_id}.pdf"}
    )

@router.get("/tests/{test_id}/report/word")
async def generate_test_report_word(
    test_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Generate Word report for test"""
    from docx import Document
    from docx.shared import Inches, Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT
    import requests
    
    test = await db.tests.find_one({"id": test_id}, {"_id": 0})
    if not test:
        raise HTTPException(status_code=404, detail="Test not found")
    
    # Get students with marks
    students = await db.users.find({
        "role": UserRole.STUDENT,
        "department": test["branch"],
        "year": test["year"],
        "division": test["division"]
    }, {"_id": 0, "password": 0}).to_list(200)
    
    test_marks = await db.test_marks.find({"test_id": test_id}, {"_id": 0}).to_list(200)
    marks_map = {m["student_id"]: m for m in test_marks}
    
    # Build data
    student_data = []
    for student in students:
        existing = marks_map.get(student["id"], {})
        obtained = existing.get("obtained_marks")
        student_data.append({
            "roll_number": student.get("roll_number", student.get("enrollment_no", "")),
            "name": student["name"],
            "obtained_marks": obtained
        })
    
    student_data.sort(key=_roll_sort_key)
    
    # Calculate statistics
    appeared = [s for s in student_data if s["obtained_marks"] is not None]
    total_appeared = len(appeared)
    
    if total_appeared > 0:
        marks_list = [s["obtained_marks"] for s in appeared]
        min_marks_scored = min(marks_list)
        max_marks_scored = max(marks_list)
        passing_marks = test["max_marks"] * 0.4
        passed = sum(1 for m in marks_list if m >= passing_marks)
        failed = total_appeared - passed
        above_60 = sum(1 for m in marks_list if m >= test["max_marks"] * 0.6)
        pass_percentage = round((passed / total_appeared) * 100, 2)
    else:
        min_marks_scored = max_marks_scored = 0
        passed = failed = above_60 = 0
        pass_percentage = 0
    
    # Create Word document
    doc = Document()
    
    # Set narrow margins for full-width banner
    for section in doc.sections:
        section.left_margin = Inches(0.5)
        section.right_margin = Inches(0.5)
        section.top_margin = Inches(0.3)
    
    # Header Banner - full page width
    try:
        banner_url = "https://customer-assets.emergentagent.com/job_003c830a-30e2-4d0e-b873-09e491dfcf92/artifacts/r8eqkrpp_banner.jpg"
        banner_response = requests.get(banner_url, timeout=10)
        if banner_response.status_code == 200:
            banner_data = io.BytesIO(banner_response.content)
            banner_para = doc.add_paragraph()
            banner_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = banner_para.add_run()
            # Full page width (A4 width minus margins)
            run.add_picture(banner_data, width=Inches(7.5))
    except:
        title = doc.add_heading("SANJAY GHODAWAT INSTITUTE", level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Department
    subtitle = doc.add_paragraph(f"Department of {test['branch']}")
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Test name - after department
    test_para = doc.add_paragraph()
    test_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    test_run = test_para.add_run(test['test_name'])
    test_run.bold = True
    test_run.font.size = Pt(14)
    
    # Subject name if available - after test name
    if test.get("subject_name"):
        subj_para = doc.add_paragraph(f"Subject: {test['subject_name']}")
        subj_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Info row - Date (left) and Class (right)
    info_para = doc.add_paragraph()
    info_para.add_run(f"Date: {test['date']}").bold = True
    info_para.add_run("\t\t\t\t\t")
    info_para.add_run(f"Class: {test['branch']} Year {test['year']} Div {test['division']}").bold = True
    
    # Max marks
    max_marks_para = doc.add_paragraph(f"(Max Marks: {test['max_marks']})")
    max_marks_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Student marks table
    table = doc.add_table(rows=1, cols=4)
    table.style = 'Table Grid'
    
    header_cells = table.rows[0].cells
    header_cells[0].text = 'Sr.'
    header_cells[1].text = 'Roll No.'
    header_cells[2].text = 'Student Name'
    header_cells[3].text = 'Marks'
    
    for idx, s in enumerate(student_data, 1):
        row = table.add_row().cells
        row[0].text = str(idx)
        row[1].text = s["roll_number"]
        row[2].text = s["name"]
        row[3].text = str(s["obtained_marks"]) if s["obtained_marks"] is not None else "AB"
    
    doc.add_paragraph()
    
    # Result Analysis
    doc.add_heading("Result Analysis", level=2)
    
    analysis_table = doc.add_table(rows=8, cols=2)
    analysis_table.style = 'Table Grid'
    
    analysis_data = [
        ("No. of Students Appeared", str(total_appeared)),
        ("Minimum Marks Scored", str(min_marks_scored)),
        ("Maximum Marks Scored", str(max_marks_scored)),
        ("No. of Students Passed", str(passed)),
        ("No. of Students Failed", str(failed)),
        ("Students Scored > 60%", str(above_60)),
        ("Pass Percentage", f"{pass_percentage}%")
    ]
    
    analysis_table.rows[0].cells[0].text = "Parameter"
    analysis_table.rows[0].cells[1].text = "Value"
    
    for idx, (param, val) in enumerate(analysis_data, 1):
        analysis_table.rows[idx].cells[0].text = param
        analysis_table.rows[idx].cells[1].text = val
    
    doc.add_paragraph()
    doc.add_paragraph()
    
    # Signature section
    sig_table = doc.add_table(rows=2, cols=3)
    sig_table.rows[0].cells[0].text = "_______________________"
    sig_table.rows[0].cells[1].text = ""
    sig_table.rows[0].cells[2].text = "_______________________"
    sig_table.rows[1].cells[0].text = "Course Teacher"
    sig_table.rows[1].cells[1].text = ""
    sig_table.rows[1].cells[2].text = "HOD"
    
    # Center align signature cells
    for row in sig_table.rows:
        for cell in row.cells:
            for para in cell.paragraphs:
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Save to buffer
    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename=test_report_{test_id}.docx"}
    )
