from fastapi import APIRouter, Depends, File, Form, UploadFile, HTTPException
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from fastapi.responses import StreamingResponse
from datetime import datetime, timezone
import io
import openpyxl
import uuid

from database import db
from auth import get_current_user, hash_password, check_role
from models.schemas import UserRole

router = APIRouter()

# ==================== STUDENT BULK UPLOAD ====================

@router.get("/students/template")
async def download_student_template(
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Download Excel template for bulk student upload"""
    wb = Workbook()
    ws = wb.active
    ws.title = "Students"
    
    header_fill = PatternFill(start_color="A81818", end_color="A81818", fill_type="solid")
    req_fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin')
    )
    
    # Headers - Email is optional, Phone is primary
    headers = ["Name *", "Roll Number *", "Enrollment No (PRN) *", "Year *", "Division *", "Batch *", "Phone *", "Email", "Parent Phone"]
    col_widths = [25, 15, 25, 8, 12, 8, 15, 30, 15]
    
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', wrap_text=True)
        cell.border = thin_border
        ws.column_dimensions[chr(64 + col) if col <= 26 else 'A'].width = col_widths[col-1] if col <= len(col_widths) else 15
    
    # Fix column widths for columns > 9
    for i, w in enumerate(col_widths):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i+1)].width = w
    
    dept = current_user.get('department', 'Department')
    
    # Sample data
    sample_data = [
        ["Rahul Sharma", "01", "23068111242001", 2, "A", "B1", "9876543210", "rahul@gmail.com", "9876543200"],
        ["Priya Patil", "02", "23068111242002", 2, "A", "B1", "9876543211", "", "9876543201"],
        ["Amit Kumar", "03", "23068111242003", 2, "A", "B2", "9876543212", "", ""],
    ]
    
    for row_num, row_data in enumerate(sample_data, 2):
        for col, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_num, column=col, value=value)
            cell.border = thin_border
    
    # Instructions sheet
    ws_inst = wb.create_sheet("Instructions")
    instructions = [
        "STUDENT BULK UPLOAD - INSTRUCTIONS",
        "",
        f"Department: {dept}",
        "",
        "COLUMN DETAILS:",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        "1. Name *          → Full name of the student (REQUIRED)",
        "2. Roll Number *   → Student roll number within class e.g. 01, 02 (REQUIRED, unique per class)",
        "3. Enrollment No * → PRN number e.g. 23068111242001 (REQUIRED, globally unique)",
        "                     This becomes the student's LOGIN USERNAME",
        "4. Year *          → 1, 2, or 3 (REQUIRED)",
        "5. Division *      → A, B, C, D, E, or NA (REQUIRED)",
        "6. Batch *         → B1, B2, or B3 - for practical lab sessions (REQUIRED)",
        "7. Phone *         → 10-digit mobile number (REQUIRED)",
        "8. Email           → Student email address (OPTIONAL)",
        "9. Parent Phone    → Parent's mobile number (OPTIONAL)",
        "",
        "IMPORTANT NOTES:",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        "• Fields marked with * are REQUIRED",
        "• Email is OPTIONAL - students are identified by Enrollment No (PRN)",
        "• Default password for all students: 'Sgi@123'",
        "• Students must complete their profile on first login",
        "• After upload, use 'Generate Accounts' to activate login for students",
        "• Enrollment No (PRN) is used as the username for student login",
        "• Batch values: B1, B2, B3 (for dividing students into practical batches)",
        "• Division values: A, B, C, D, E, NA",
        "• Year values: 1 (First Year), 2 (Second Year), 3 (Third Year)",
        "",
        "STEPS AFTER UPLOAD:",
        "1. Upload this file from Students → Bulk Upload",
        "2. Go to Student Accounts page",
        "3. Select Year & Division → Click 'Generate Accounts'",
        "4. Students can now login with PRN as username and 'Sgi@123' as password",
        "5. On first login, students must complete their profile",
    ]
    
    for row, text in enumerate(instructions, 1):
        cell = ws_inst.cell(row=row, column=1, value=text)
        if row == 1:
            cell.font = Font(bold=True, size=14, color="A81818")
        elif "REQUIRED" in text or "NOTES" in text or "STEPS" in text or "COLUMN" in text:
            cell.font = Font(bold=True)
    ws_inst.column_dimensions['A'].width = 70
    
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    filename = f"student_upload_template_{dept}.xlsx"
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


async def _purge_student_record(student_id: str):
    """Permanently delete a student with linked parents and attendance"""
    await db.users.delete_many({"ward_id": student_id, "role": UserRole.PARENT})
    await db.attendance.delete_many({"student_id": student_id})
    await db.users.delete_one({"id": student_id})


@router.post("/students/bulk-upload")
async def bulk_upload_students(
    file: UploadFile = File(...),
    overwrite: bool = Form(False),
    current_user: dict = Depends(check_role([UserRole.SUPER_ADMIN, UserRole.HOD]))
):
    """Bulk upload students from Excel file"""
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Please upload an Excel file (.xlsx or .xls)")
    
    try:
        contents = await file.read()
        wb = openpyxl.load_workbook(io.BytesIO(contents))
        ws = wb.active
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read Excel file: {str(e)}")
    
    department = current_user.get("department") if current_user["role"] == UserRole.HOD else None
    vertical_id = current_user.get("vertical_id")
    
    results = {"success": 0, "failed": 0, "replaced": 0, "errors": [], "created_students": []}
    default_password = hash_password("Sgi@123")
    
    for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
        if not row or not row[0]:
            continue
        
        try:
            # Columns: Name, Roll Number, Enrollment No, Year, Division, Batch, Phone, Email, Parent Phone
            name = str(row[0]).strip() if row[0] else None
            roll_number = str(row[1]).strip() if len(row) > 1 and row[1] else None
            enrollment_no = str(row[2]).strip() if len(row) > 2 and row[2] else None
            year = int(row[3]) if len(row) > 3 and row[3] else None
            division = str(row[4]).strip().upper() if len(row) > 4 and row[4] else None
            batch = str(row[5]).strip().upper() if len(row) > 5 and row[5] else None
            phone = str(row[6]).strip() if len(row) > 6 and row[6] else None
            email = str(row[7]).strip().lower() if len(row) > 7 and row[7] else None
            parent_phone = str(row[8]).strip() if len(row) > 8 and row[8] else None
            
            # Clean phone numbers
            if phone:
                phone = phone.replace('.0', '').replace(' ', '')
            if parent_phone:
                parent_phone = parent_phone.replace('.0', '').replace(' ', '')
            
            # Validation
            if not name:
                results["errors"].append(f"Row {row_num}: Name is required")
                results["failed"] += 1
                continue
            
            if not roll_number:
                results["errors"].append(f"Row {row_num}: Roll Number is required")
                results["failed"] += 1
                continue
            
            if not enrollment_no:
                results["errors"].append(f"Row {row_num}: Enrollment No (PRN) is required")
                results["failed"] += 1
                continue
            
            if not year or year not in [1, 2, 3, 4]:
                results["errors"].append(f"Row {row_num}: Year must be 1, 2, 3, or 4")
                results["failed"] += 1
                continue
            
            if not division:
                results["errors"].append(f"Row {row_num}: Division is required")
                results["failed"] += 1
                continue
            
            if not phone:
                results["errors"].append(f"Row {row_num}: Phone number is required")
                results["failed"] += 1
                continue
            
            # Check for existing enrollment
            existing_enrollment = await db.users.find_one({"enrollment_no": enrollment_no}, {"_id": 0, "id": 1, "name": 1, "department": 1, "year": 1, "division": 1})
            if existing_enrollment:
                if overwrite:
                    await _purge_student_record(existing_enrollment["id"])
                    results["replaced"] += 1
                else:
                    loc = f"{existing_enrollment.get('department', '?')} Y{existing_enrollment.get('year', '?')} {existing_enrollment.get('division', '?')}"
                    results["errors"].append(f"Row {row_num}: Enrollment {enrollment_no} already exists ({existing_enrollment.get('name', 'Unknown')} in {loc}). Enable 'Replace existing records' to overwrite old data.")
                    results["failed"] += 1
                    continue
            
            # Check email uniqueness only if provided
            if email and email != 'none' and email != '':
                existing_email = await db.users.find_one({"email": email}, {"_id": 0, "id": 1, "name": 1, "role": 1, "department": 1})
                if existing_email:
                    if overwrite and existing_email.get("role") == UserRole.STUDENT:
                        await _purge_student_record(existing_email["id"])
                        results["replaced"] += 1
                    else:
                        results["errors"].append(f"Row {row_num}: Email {email} already exists ({existing_email.get('name', 'Unknown')}, {existing_email.get('role', '?')} in {existing_email.get('department', '?')}). Enable 'Replace existing records' to overwrite old data.")
                        results["failed"] += 1
                        continue
            
            # Check for existing roll number in same class
            student_dept = department if department else current_user.get("department", "General")
            existing_roll = await db.users.find_one({
                "roll_number": roll_number,
                "department": student_dept,
                "year": year,
                "division": division
            }, {"_id": 0, "id": 1})
            if existing_roll:
                if overwrite:
                    await _purge_student_record(existing_roll["id"])
                    results["replaced"] += 1
                else:
                    results["errors"].append(f"Row {row_num}: Roll Number {roll_number} already exists in Y{year} {division}. Enable 'Replace existing records' to overwrite old data.")
                    results["failed"] += 1
                    continue
            
            # Use enrollment_no as email if not provided
            student_email = email if (email and email != 'none' and '@' in email) else enrollment_no
            
            student_id = str(uuid.uuid4())
            student_doc = {
                "id": student_id,
                "email": student_email,
                "password": default_password,
                "name": name,
                "role": UserRole.STUDENT,
                "department": student_dept,
                "year": year,
                "division": division,
                "roll_number": roll_number,
                "batch": batch or "B1",
                "enrollment_no": enrollment_no,
                "phone": phone,
                "parent_phone": parent_phone,
                "parent_email": None,
                "ward_id": None,
                "vertical_id": vertical_id,
                "profile_completed": False,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            
            await db.users.insert_one(student_doc)
            results["success"] += 1
            results["created_students"].append({
                "name": name,
                "roll_number": roll_number,
                "enrollment_no": enrollment_no,
                "batch": batch or "B1"
            })
            
        except Exception as e:
            results["errors"].append(f"Row {row_num}: {str(e)}")
            results["failed"] += 1
    
    return {
        "message": f"Bulk upload completed. {results['success']} students created ({results['replaced']} old records replaced), {results['failed']} failed.",
        "success_count": results["success"],
        "failed_count": results["failed"],
        "replaced_count": results["replaced"],
        "errors": results["errors"][:20],
        "created_students": results["created_students"][:10]
    }
