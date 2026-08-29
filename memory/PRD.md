# SGI Attendance Management System - PRD

## Original Problem Statement
Build a comprehensive attendance management system for Sanjay Ghodawat Institute, Kolhapur with support for multiple user roles, timetable management, attendance tracking, marks management, and reporting.

## User Roles & Permissions
- **Super Admin**: Full system access (logs in via Principal tab with admin@sginstitue.in)
- **Principal**: View-only access with notices and exports
- **HOD**: Department-level management
- **Lecturer**: Attendance marking, marks entry, reports
- **Student**: View attendance, timetable
- **Parent**: View ward's attendance

## Departments
Computer, Mechanical, Civil, Electrical, Electronics, Basic Sci. & Humanities

## Divisions
A, B, C, D, E, NA

## Core Features (Implemented)
- JWT authentication with role-based access
- Super Admin login hidden from home page (accessed via Principal tab)
- User Management module (Super Admin creates Principal/HOD accounts)
- Timetable management with lock/unlock
- Lecture adjustment workflow (3-step approval)
- Smart attendance marking
- Student, Lecturer, Subject bulk upload from Excel
- Comprehensive reporting (PDF/Word/Excel exports)
- HOD detailed attendance analysis dashboard
- Monthly attendance report (Excel)
- Marks management with dynamic test creation
- Infrastructure management (Classroom, Lab, Tutorial Room, Workshop, Drawing Hall)
- Mentor-mentee management
- Notice board with attachments
- Special events with photo upload
- Helpdesk contacts
- Voice notifications (MOCKED - Twilio/ElevenLabs)
- In-app notifications
- Mobile responsive

## Tech Stack
- **Backend**: FastAPI, MongoDB (motor), Pydantic
- **Frontend**: React, Tailwind CSS, Shadcn UI, recharts
- **Auth**: JWT with role-based access
- **Reports**: openpyxl (Excel), python-docx (Word), fpdf2 (PDF)

## Credentials
- **Super Admin**: admin@sginstitute.in / Sgi@6811#@! (via Principal tab)

## What's Implemented (Feb-Mar 2026)
- [x] Login page - no super admin tab, no demo buttons
- [x] Super admin login via principal tab
- [x] User Management module for Super Admin
- [x] Bulk upload for lecturers (template + upload)
- [x] Bulk upload for subjects (template + upload)
- [x] Basic Sci. & Humanities department added everywhere
- [x] Divisions A, B, C, D, E, NA
- [x] Drawing Hall in infrastructure
- [x] All demo data cleared, fresh super admin created
- [x] Password reset facility for managed users
- [x] Complete attendance system
- [x] Practical attendance as 2-hour merged blocks (slots 1+2, 3+4, 5+6)
- [x] 2-hour practical slots + batch filtering finalized & verified E2E (Jul 2026): manual mode shows merged slot pairs, batch dropdown (A/B/C) with tolerant DB mapping (A↔b1, B↔BATCH 2), batch-warning toast fallback to all students, bulk submit writes both slot records with normalized batch
- [x] Staff Accountability dept & class wise (Jul 2026): new GET /api/staff-accountability (super_admin, institute_admin, principal = whole college; HOD = own dept). Dept-wise accordion showing (a) staff not logged in today and (b) staff who didn't fill attendance per timetable with exact missed class detail (Y2-A, subject, slot(s), time, batch; practical pairs merged). Rendered via shared StaffAccountability.jsx on SuperAdmin Staff tab, Principal, HOD, and InstituteAdmin dashboards. Uses IST day boundary; slot counts as missed only after its end time passes; substitute-marked attendance counts as filled.
- [x] Simplified present counts (Jul 2026): all "today" attendance stats are now STUDENT-based instead of record additions (was 336/404 records). A student counts present if present in ≥1 slot today. Denominator = total students. Updated: /api/executive/vertical-stats (today + dept table), /api/executive/class-attendance (per-class Present/Absent vs total students, '--' when unmarked), /api/dashboard/stats (Principal/HOD % now student-based & scoped to their students).
- [x] Department Overview drill-down + Grand Total (Jul 2026): dept rows in Super Admin Overview expand to class-wise (Year · Division) sub-rows with students & present/students; Grand Total row sums students/staff/subjects/present across all departments.
- [x] Internal Academic Monitoring (IAM) module (Jul 2026): committee = 1 Institute Academic Coordinator + 1 Dept Coordinator per department (assigned by Super Admin/Principal/Institute Admin from existing staff). 35-item Course File Index checklist auto-seeded per vertical, admin-editable. Coordinators review each staff per allotted subject (from timetable) across 3 IAM rounds: per-item status Completed/Not Completed/Pending + remark, overall remark, draft/submit with completion %. Hierarchy visibility: lecturer sees own submitted, HOD own dept, IAC/Principal/InstAdmin/Director all. New /academic-monitoring page (tabs: Conduct Review, Reports, Checklist, Committee) + nav for 5 roles. Backend /app/backend/routes/iam.py. Tested: iteration_49 (15/15 backend, all frontend flows; 2 minor UI issues fixed & verified).
- [x] IAM Cross-Department Round Assignments (Jul 2026): admins set per-round assignments (coordinator → department to monitor + start/end date window) via Committee tab "Round Assignments" card. Coordinator's Conduct Review auto-switches to assigned dept for that round with a banner showing the window; backend enforces: assigned dept only for that round, saves blocked outside date window, own dept remains default for rounds without assignment. Endpoints: GET/POST/DELETE /api/iam/assignments. Verified via curl (7 permission scenarios) + UI screenshots.
- [x] Staff "My Register" tab (Jul 2026): 4th tab on Attendance page for lecturers — day-wise list of filled attendance (theory & practical, merged practical slot blocks, date/slots/time/class/batch, present/total). Past entries have Edit → sends edit request to HOD (existing approval flow); today's entries point to Manual tab. GET /api/attendance/my-register. Component: MyAttendanceRegister.jsx.
- [x] Class attendance detail popup (Jul 2026): clicking class rows in Super Admin Overview drill-down or Attendance tab class-wise table opens dialog with present/absent/unmarked STUDENT NAME lists + slot-wise staff fill table for today (slot, time, subject, staff, batch, Filled/Not Filled/Upcoming). GET /api/executive/class-attendance-detail (super_admin/principal/inst_admin/HOD-own-dept). Component: ClassAttendanceDetail.jsx.
- [x] Fixed false "missed attendance" in Staff Accountability (Jul 2026): a slot counts as filled if attendance exists for subject+slot OR the scheduled lecturer marked anything at that slot (tolerant marked_by matching). Tested iteration_50 (8/8 backend, all frontend flows).
- [x] Date-wise Department Overview + register fixes (Jul 2026): (a) date picker on Super Admin Overview & Attendance tabs — vertical-stats/class-attendance/class-attendance-detail accept ?date=, dept table & class drill-down + detail dialog reflect selected date (past dates: slots show filled/missed, no upcoming); (b) detail dialog division matching now strict per-division (case/space-insensitive regex); (c) FIXED "Failed to load register" — root cause: reports.py daywise-register called _roll_sort_key(string) → 500 + frontend sent 'all' as literal filter values (parseInt('all')=NaN → 422). Register now defaults to subject's own branch/year, shows roll/name/P-A per date columns, Excel export verified working; institute_admin added to allowed roles.
- [x] Date/Time clearly visible in ALL reports (Student, Parent, HOD, Lecturer)
- [x] Lecture adjustment: slot shifts to substitute faculty after approval (main timetable unchanged)
- [x] Cross-department faculty load sharing (single account, multi-department timetable slots)
- [x] Duplicate email handling: adds additional department to existing lecturer instead of rejecting
- [x] Lecturers table shows all departments (primary + additional in purple badges)
- [x] Duplicate subject codes allowed across departments
- [x] Lecturer dropdown shows all faculty with department label
- [x] Personal timetable shows cumulative schedule across all departments
- [x] Student & Parent Account Management (Excel upload, credential download, edit/reset/delete/bulk)
- [x] Forgot Password: works for all roles without role selector, 2-step flow (email → reset)
- [x] HOD Staff Management: Reset password + Edit details (name, email, phone, dept) for lecturers
- [x] Complete marks module
- [x] Monthly Excel attendance reports
- [x] HOD detailed analysis dashboard
- [x] Personalized lecturer timetable
- [x] Granular drill-down reports with marked_at timestamps
- [x] Roll number numerical sorting fix across all endpoints and frontend (Apr 2026)
- [x] HOD can login via Lecturer tab (HODs are also lecturers) — gets Lecturer dashboard with personal timetable & attendance (Apr 2026)
- [x] HOD-as-Lecturer sees linked timetable slots (auto-detects linked lecturer account by name matching) (Apr 2026)
- [x] HOD now appears in lecturer dropdown for future timetable assignments (Apr 2026)
- [x] Custom student selection for mentor-mentee allocation — individual student picking alongside batch-based mode (Apr 2026)
- [x] Staff Attendance Compliance Dashboard — defaulters and top performers on HOD/Principal/Super Admin dashboards with day/week/month/custom filters (Apr 2026)
- [x] Roll number sorting on ALL frontend pages: ManageStudents, MarksPage, LecturerReportsPage, ReportsPage, StudentAccountsPage (Apr 2026)
- [x] PWA Conversion — manifest.json, service worker, app icons (512/192), apple-touch-icon, theme-color #A81818, installable on mobile (Apr 2026)
- [x] Persistent Login — JWT expiry extended from 24h to 30 days, session persists across app restarts (Apr 2026)
- [x] Grid View for Attendance Marking — List/Grid toggle, roll numbers as colored buttons (green=P, red=A), tap-to-cycle, Mark All Present/Absent, Submit count display (Apr 2026)
- [x] Official SGI Logo as PWA app icon (512x512, 192x192, favicon) (Apr 2026)
- [x] Practical Slot Auto-Merge — 2-hour practical blocks (1+2, 3+4, 5+6) merged into single attendance marking, slot dropdown shows pairs for practicals, amber badge indicator (Apr 2026)
- [x] Dashboard Schedule Merge — Today's Schedule on Lecturer Dashboard now merges consecutive practical slots into single "2-Hour Block" entries with combined time range (Apr 2026)
- [x] Student Account Generation — HOD generates accounts using PRN as username and Sgi@123 as default password; same creds work for Student & Parent login (Apr 2026)
- [x] First-Login Profile Completion — Students/Parents forced to fill name, contact(s), address, email before accessing dashboard (Apr 2026)
- [x] Profile Status Tracking — HOD can see which students completed their profile (Active vs Pending) with stats dashboard (Apr 2026)
- [x] PRN-based Login — Login page accepts PRN number for Student/Parent tabs (text input instead of email) (Apr 2026)
- [x] Syllabus Completion Tracking Module (Apr 2026):
  - Lecturers create plans with term dates, weekly theory/practical hours
  - Auto-calculates total weeks, lectures, and practical sessions
  - Download/upload Excel template for lesson plan and practical plan
  - Post-attendance dialog prompts topic coverage selection
  - Analytics dashboard with progress bars, On Track/Behind status
  - HOD view with all subjects, lecturer-wise analytics, date filters
  - HOD Excel report download matching sample format
- [x] Anonymous Student Feedback System (Apr 2026):
  - Super Admin: Configure 10 questions, lock/unlock, start/stop feedback cycles, set min attendance %
  - Students: Rate lecturers per subject (1-10 scale), anonymous comments, attendance gate (default 75%)
  - Lecturers: Printable feedback report (logo, department, table with Q1-Q10 averages, signatures)
  - Super Admin only: View anonymous comments class-wise (grouped by branch/year/division)
  - Completely anonymous: No student identity stored with ratings/comments
  - One-time submission, no editing allowed
  - Release mechanism: Super Admin "Release All" button makes results visible to HODs & Lecturers
  - HOD view: Faculty-wise feedback cards with subject tables, overall ratings, Print All button
  - Lecturer gated: Cannot see report until Super Admin releases results
  - Analytics: Class-wise, staff-wise, department-wise (Super Admin + HOD)
  - Theory/Practical badges shown next to every subject in all reports
  - HOD Signature + Director Signature lines on all printable reports
  - Comments show only anonymous text (no staff/subject names), grouped class-wise
  - Delete All Feedback Data button (Super Admin only, with confirmation dialog)
- [x] Principal Feedback Analytics Dashboard (Apr 2026):
  - Overview tab: Department cards with color-coded ratings, progress bars, bar chart comparison
  - Lecturers tab: Horizontal bar chart of lecturer ratings, subject-wise breakdown table with Q-by-Q scores
  - Heatmap tab: Color-coded Lecturer x Question performance grid (red-to-green scale), question legend
  - Highlights tab: Top 5 performers, areas for improvement (6+ lecturers needed), summary stat cards
  - Department filter dropdown, Print button
  - Backend: GET /api/feedback/principal-analytics (Principal & Super Admin access)
- [x] Date-wise Subject Attendance Report (Apr 2026):
  - New section in Reports page: "Date-wise Subject Attendance"
  - Filters: Branch, Year, Division, From/To date range
  - Summary cards: Total Days, Total Records, Present, Absent, Overall %
  - Scrollable table: Date rows x Subject columns (theory=Th badge, practical=Prac badge) + Day %
  - Each cell shows present/total with color-coded percentage
  - Backend: GET /api/reports/datewise-subject-attendance (HOD/Super Admin/Principal/Lecturer access)
- [x] Professional Principal & HOD Dashboards with Syllabus Monitoring (Apr 2026):
  - Fixed branch-wise attendance calculation (was hardcoded to 0%, now calculates from real attendance data)
  - Principal Dashboard: Welcome banner, 4 stat cards, branch-wise students vertical bar chart, branch-wise attendance horizontal bar chart (color-coded green/amber/red), 6 branch detail cards, Syllabus Completion Overview widget with Branch/Year/Division filters + Full View button, Staff Compliance
  - HOD Dashboard: Amber welcome banner with department name, 4 stat cards, Students by Year chart, Classes Overview (real data), Syllabus Completion widget (auto-filtered by department, Year/Division filters), Staff Compliance, Department Lecturers list
  - Backend: New GET /api/syllabus/dashboard-overview endpoint (division-wise aggregation with theory/practical completion %)

## Bug Fixes
- [x] P0: Student Feedback Subject Fetching — Fixed query in `feedback.py` that was filtering `timetable` collection by `is_locked: True` (field doesn't exist on slots, lock status is in `timetable_locks` collection). Also fixed `subject_type` reading from subjects collection instead of timetable slot, and batch-based practical filtering using `slot.get('batch')`. (Apr 2026)

## Executive Dashboard & Backup/Reset (Jul 2026)
- [x] P0: Merged Super Admin Dashboard (replaces separate Executive Dashboard):
  - Unified /dashboard for Super Admin with vertical-wise data separation
  - Grand total stat cards (Students, Staff, Departments, Institutes)
  - Student Distribution pie chart across verticals
  - Clickable vertical cards with auto-selection and drill-down
  - 6 Tabs per vertical:
    1. Overview: 9 stat widgets, Department Overview table (HOD/students/staff/present/att%), Year Distribution chart
    2. Staff: Login tracking (logged in/not today), attendance filling status (filled/not-filled/scheduled), not-logged-in badge list, 7-day defaulter staff table with compliance %
    3. Attendance: Present/Absent/Rate cards, department-wise attendance chart, class-wise attendance table (dept/year/div/present/absent/%)
    4. Syllabus: Total plans/on-track/behind summary, department-wise completion progress bars, class-wise completion table
    5. Trends: 7-day attendance area chart, department avg attendance bar chart, quick stats
    6. AI Insights: Gemini-powered analysis with daily summary, key alerts (Critical/Warning/Info), recommendations
  - `last_login_at` tracking added to auth login endpoint
  - Backend: 10 endpoints in executive.py (all-verticals-summary, vertical-stats, staff-tracking, class-attendance, syllabus-overview, attendance-trends, defaulter-staff, ai-insights, backup JSON, backup-csv, reset)
- [x] P0: Institute Backup & Reset:
  - JSON Full Backup: All collections for a vertical
  - CSV Users Export: User data (name, email, mobile, role, department, year, division, roll_number, prn)
  - Reset Institute: Type-to-confirm safety guard, preserves departments and institute admin accounts
  - Dropdown backup menu with JSON and CSV options
- [x] P0: Day-wise Attendance Register (Jul 2026):
  - Tabular grid: Roll No, Name as rows; dates as columns; P/A cells; Total P/A/% columns
  - Filters: Branch, Year, Division, Subject, From/To date range
  - Available to all roles (Lecturer, HOD, Super Admin, Principal)
  - Lecturers see only their assigned subjects; HODs see department; Admins see all
  - Excel export (.xlsx) with color-coded P/A cells, header with subject/class info
  - Print support with formatted layout
  - Backend: GET /api/reports/daywise-register + GET /api/reports/daywise-register/export
  - Added to both /reports and /lecturer-reports pages via shared DaywiseRegister component
- [x] P0: Vertical Data Scoping for Super Admin (Jul 2026):
  - Fixed critical bug: Super Admin modules (Students, Lecturers, Classes, Timetable, Infrastructure, Reports) were showing data from ALL verticals mixed together
  - Added X-Vertical-ID header mechanism: Frontend sends selected vertical via axios interceptor, backend injects into current_user
  - Vertical selector dropdown in DashboardLayout header bar for Super Admin (persists in localStorage)
  - All major endpoints now scope by vertical_id: /users, /classes, /subjects, /timetable, /infrastructure, /dashboard/stats, /institute/departments/my
  - Dashboard vertical card selection syncs with global context — changing vertical re-scopes all modules
  - last_login_at tracking on login for staff activity monitoring
- [x] P0: Extended Vertical Scoping + Bug Fixes (Jul 2026):
  - Fixed mentor batches, notices, events, marks, invites, syllabus plans, adjustments, student accounts — ALL now scoped by vertical_id for Super Admin via X-Vertical-ID header
  - Department rename cascade: Changing a department name propagates to users, subjects, classes, timetable, infrastructure, mentor_batches, syllabus_plans, lecture_adjustments, special_events, notices
  - Password change: New POST /api/auth/change-password endpoint for logged-in users (verifies current password, min 6 chars)
  - Fixed profileAPI.changePassword to point to correct /auth/change-password endpoint
  - Adjustment slot availability issue resolved by timetable vertical scoping fix
- [x] P0: Vertical Cascade Delete & Data Cleanup (Jul 2026):
  - DELETE /api/verticals/{id} now cascade-deletes ALL associated data across 16 collections (users, departments, subjects, classes, infrastructure, timetable, timetable_locks, syllabus_plans/tracking/coverage, mentor_batches/meetings, lecture_adjustments, special_events, notices, marks, invites, feedback_ratings/comments, attendance)
  - Removed legacy $or fallback ($exists: False) — Super Admin queries now use STRICT vertical_id matching, preventing orphaned data from appearing
  - Database Cleanup module on Institute Settings: Scan for orphaned data + one-click purge with confirmation
  - GET /api/executive/orphaned-data scans all collections for records without vertical_id or with deleted vertical's id
  - POST /api/executive/cleanup-orphaned deletes all orphaned data with 'DELETE_ORPHANED' confirmation
  - HOD/Lecturer queries still skip vertical_id filtering (use dept/lecturer_id scoping for backward compat)

## Production Bug Fixes (Jul 2026)
- Duplicate students on re-upload after delete:
  - POST /api/students/purge (HOD/Institute Admin/Super Admin) — permanently deletes ALL students by dept/year/division filters, including linked parent accounts, attendance records and hidden legacy records without vertical_id
  - DELETE /api/users/{id} now cascades: deletes linked parents + attendance for students
  - Bulk upload duplicate errors now show WHERE the conflicting record exists (name, dept, year, div) with hint to use Delete All
  - Manage Students page: red "Delete All" button (requires typing DELETE, respects branch/year/division filters)
  - Purge also removes records with STALE vertical_id from previously deleted verticals ($nin valid vertical ids) — fixes Electrical dept case where Delete All missed old-vertical records
  - Bulk upload "Replace existing records" checkbox: overwrite=true form field permanently deletes conflicting old student (by enrollment/email/roll) + parents + attendance, then re-creates from sheet — guarantees upload succeeds regardless of where old data hides
- Submitted attendance appearing again:
  - /api/lecturer/today-schedule and /api/lecturer/current-class return attendance_marked per slot (subject+date+slot+batch match)
  - AttendancePage schedule slots show green "✓ Submitted" badge; refreshes after submit
  - LecturerDashboard Today's Schedule shows "✓ Submitted" indicator instead of Mark Attendance button
- Lecturer cannot open/mark syllabus coverage:
  - Root cause: plans owned by old/deleted lecturer account id were invisible (strict lecturer_id match)
  - get_syllabus_plans + get_syllabus_analytics now match plans by lecturer_id OR subjects the lecturer teaches in the timetable
  - Verified: post-attendance coverage dialog + Mark Coverage on Syllabus page work for plans owned by old ids
- Tested: iteration_47.json — 100% frontend pass; backend verified via curl. USER MUST REDEPLOY to see fixes in production.

## Shared Staff Across Departments (Jul 2026)
- POST /api/hod/shared-staff {email} — HOD links an existing lecturer from another department (adds HOD dept to lecturer's additional_departments)
- DELETE /api/hod/shared-staff/{lecturer_id} — HOD unlinks a shared lecturer
- Manage Lecturers page: purple "Add Shared Staff" button (HOD only) → email dialog; shared lecturers show "Shared" badge + unlink (UserMinus) action instead of delete
- Shared lecturers automatically appear in timetable Add Slot dropdown, adjustments, mentor assignment (existing $or additional_departments queries)
- Saturday slots investigation: grid + Add Slot dialog show all 6 slots (Slot 5 3:15PM, Slot 6 4:15PM, practical block 5-6 = 3:15-5:15) — user's issue likely locked timetable or stale production build

## Attendance Workflow & Login Overhaul (Jul 2026)
- ROOT CAUSE Saturday missing slots: GET /api/timetable was capped at to_list(100) — depts with many batch slots got truncated. Fixed → to_list(1000)
- Date badge (dd MMM yyyy + weekday) on marking screen; 'Editing Submitted Attendance' badge in edit mode
- Submitted slots: card click blocked with toast; 'Edit Attendance' button opens edit mode with PREFILLED statuses (GET /attendance/students accepts date+slot_number, returns per-student status + already_marked)
- Edit approval workflow: lecturer editing PAST-day attendance → 403 EDIT_APPROVAL_REQUIRED → reason dialog → attendance_edit_requests → HOD notified → Approve/Reject card on /attendance → approved request valid for ONE edit (used flag). HODs edit anytime; same-day free
- Endpoints: POST/GET /api/attendance/edit-requests, POST /api/attendance/edit-requests/{id}/decision
- MOBILE login: students by phone (PRN legacy works), parents by parent mobile with AUTO-PROVISIONED account (Sgi@123, ward-linked)
- Default bulk-upload student password: Sgi@123; 'Last Login' column in Manage Lecturers; SubjectResponse.credits Optional (legacy 500 fix)
- Tested: iteration_48.json + main-agent playwright E2E

## Diploma Timetable Collapse Fix (Jul 2026) — TRUE Saturday root cause
- User screenshot showed Diploma Electrical: same practical subject repeats across consecutive blocks (batch rotation: slots 1-2, 3-4, 5-6 all same lab subject)
- OLD isPracticalSlot/shouldHideSlot in TimetablePage.jsx compared only FIRST doc of prev/current slot by subject → consecutive same-subject blocks got chained-merged, collapsing the row (hiding added records AND the + add cells for slots 5/6)
- FIX: 2h practical blocks only start at ODD slots (1,3,5); only EVEN slots (2,4,6) can merge into previous; matching now checks ANY doc pair (robust for mixed-subject batches)
- Backend today-schedule merge also guarded to odd-slot starts (reports.py)
- Verified via seeded reproduction: same practical at Sat slots 1-2 + 3-4 → renders as 2 separate 2h blocks + visible add cells at slots 5,6

## Database Cleanup Safety Overhaul (Jul 2026)
- CRITICAL BUG FOUND: scan/delete used duplicate-key dict {"vertical_id": {...}, "vertical_id": {"$exists": True}} — Python kept only last key → Delete Orphaned would have deleted ALL records WITH a vertical_id (entire current data!). Fixed to single {"vertical_id": {"$nin": active_vids}} (matches missing + stale)
- Super Admin/Principal (global, no vertical_id) now EXCLUDED from orphan scan/details/delete — previously cleanup would delete the super admin account
- NEW GET /api/executive/orphaned-data/details — department-wise breakdown per collection with sample names so user can identify whether orphans are current Diploma data
- NEW POST /api/executive/orphaned-data/relink {department, vertical_id} — SAFE repair: tags all orphaned records of a department to a chosen vertical (creates dept in vertical if missing); nothing deleted
- UI (InstituteSettingsPage): View Details button, Safe Repair re-link panel (dept + institute dropdown + Re-link), detailed view list, delete now requires typing DELETE_ORPHANED in a prompt
- Verified E2E: relink rescued seeded diploma data; cleanup deleted only true orphans; super admin + tagged + relinked data intact

## Shared Staff Adjustments + Student CRUD + Roll No (Jul 2026)
- /api/lecturers/department now matches staff across ALL user's departments (home + additional_departments, both directions) — shared staff visible in adjustment substitute lists and dept staff see shared members
- Student EDIT: pencil button in Manage Students (desktop + mobile) → dialog editing name, roll, PRN, year, division, batch, mobile, parent mobile, email (PUT /api/users/{id}; matched_count fix for no-op saves)
- Roll No column added: Manage Students table (sorted by roll), Reports class report table, At-Risk students table; backend class-report + at-risk responses include roll_number; class report sorted by roll
- Manage Batches: indigo button in Manage Students (needs branch filter) → dialog listing students by roll with A/B/C toggle pills → POST /api/students/batches/bulk-update (only updates users.batch; attendance records untouched — verified counts unchanged)

## Practical Batch Matching + 2-Hour Blocks Everywhere (Jul 2026)
- ROOT CAUSE (Electronics/Mechanical practical students missing): batch matching was EXACT — students uploaded with 'b1'/'BATCH 2'/'BA'/lowercase never matched timetable batch 'A'/'B'/'C'
- helpers._norm_batch/_batch_matches: normalizes b1/B1/BATCH 1/1→A, BA→A, case/space tolerant; applied in /attendance/students + /attendance/bulk
- If no student matches the batch → returns ALL class students + batch_warning (frontend shows amber toast telling user to assign batches)
- Practicals ALWAYS 2 hours: /attendance/bulk auto-marks both block slots (odd start + next) even without merged_slots (covers manual + adjustment marking)
- Adjustments: _create_overrides_for_adjustment creates overrides for BOTH block slots of practicals; ALSO FIXED: HOD/SuperAdmin direct-approved adjustments previously created NO override at all (substitute never saw the slot)
- Attendance records store the slot batch (normalized) for practicals; attendance_marked checks use tolerant batch comparison
- Manual mode: Batch select (All/A/B/C) appears for practical subjects (both lecturer tab + HOD variant blocks)

## Backlog / Future Tasks
- [x] P1: Backend refactoring — split 8,583-line server.py into 15 route modules + 4 foundation modules + models (Apr 2026)
- [x] P2: Student/Parent view of Mentor Meetings — new /my-mentor endpoint + Mentor tab on dashboards (Apr 2026)
- [x] P0: Multi-Vertical Architecture (Jun 2026):
  - Home page with SGI logo, banner, academic year display, vertical selector cards
  - Super Admin creates/manages verticals (Engineering College, Diploma College, ITI College, etc.)
  - Academic year configuration (start/end dates) — system-wide setting
  - Login scoped by vertical_id (each vertical has its own users, departments, etc.)
  - Single Super Admin sees all verticals' data (not scoped)
  - New "Institute Admin" role — created by Super Admin, assigned to a vertical
  - Institute Admin dashboard: Create departments + HODs for their vertical
  - HOD manages full department setup (lecturers, students, classes, timetable — existing features)
  - Role hierarchy: Super Admin → Institute Admin → HOD → Lecturer/Student/Parent
  - Backend: verticals.py with CRUD + institute admin + department + HOD endpoints
  - Frontend: HomePage, InstituteSettingsPage (3 sections), InstituteAdminDashboard
  - Full CRUD: Edit/Delete buttons on all entities (verticals, admins, departments, HODs)
  - Vertical data scoping: Institute Admin only sees their vertical's departments and HODs
  - Access control: HOD cannot access Institute Admin endpoints
- [x] Email optional for students/parents, mobile-first (Jun 2026):
  - Student bulk upload: Email optional, Phone required, PRN as login username
  - All 3 templates (student, lecturer, subject) have detailed Instructions sheet
  - Templates show dynamic department names from departments collection (not hardcoded)
  - Profile completion: Email optional (name, mobile, address required)
  - Department validation in all bulk uploads uses dynamic departments collection
- P1: Email Notifications for Notices (send automated emails when a notice is published)
- P2: Migrate existing data collections to include vertical_id field (Phase 2 data scoping)
- P2: Enable live voice notifications (Twilio + ElevenLabs)
- P2: Email credentials to newly created users
- P2: Weekly attendance summary reports/notifications for parents
- P2: Scheduled automatic voice calls at end-of-day
- P3: Email notifications for new invites
