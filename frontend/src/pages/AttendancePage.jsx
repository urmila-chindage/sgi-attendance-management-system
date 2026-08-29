import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { attendanceAPI, subjectAPI, lecturerAPI, syllabusAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Label } from '../components/ui/label';
import { Badge } from '../components/ui/badge';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import { Calendar } from '../components/ui/calendar';
import { Popover, PopoverContent, PopoverTrigger } from '../components/ui/popover';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import MyAttendanceRegister from '../components/MyAttendanceRegister';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '../components/ui/dialog';
import { Checkbox } from '../components/ui/checkbox';
import { BRANCHES, YEARS, DIVISIONS, LECTURE_TIMINGS, formatTime } from '../lib/utils';
import { useDepartments } from '../hooks/useDepartments';
import { 
  ClipboardCheck, CalendarIcon, Loader2, CheckCircle2, XCircle, 
  Clock, Zap, List, Settings, BookOpen, Beaker, Users, ChevronDown, ChevronUp,
  AlertCircle, Lock, Grid3X3, LayoutList
} from 'lucide-react';
import { format } from 'date-fns';

export default function AttendancePage() {
  const { user } = useAuth();
  const [loading, setLoading] = useState(false);
  const [students, setStudents] = useState([]);
  const [subjects, setSubjects] = useState([]);
  const [isSubmitting, setIsSubmitting] = useState(false);
  
  // Smart mode states
  const [viewMode, setViewMode] = useState('smart'); // 'smart', 'day', 'manual'
  const [todaySchedule, setTodaySchedule] = useState([]);
  const [currentClass, setCurrentClass] = useState(null);
  const [scheduleLoading, setScheduleLoading] = useState(true);
  const [isTimetableLocked, setIsTimetableLocked] = useState(false);
  const [dayName, setDayName] = useState('');
  const [currentSlotNumber, setCurrentSlotNumber] = useState(null);
  const [nextSlotNumber, setNextSlotNumber] = useState(null);
  
  // Selected class for attendance marking
  const [activeSlot, setActiveSlot] = useState(null);

  // Manual mode states
  const [selectedDate, setSelectedDate] = useState(new Date());
  const [filterBranch, setFilterBranch] = useState(user?.department || '');
  const [filterYear, setFilterYear] = useState('');
  const [filterDivision, setFilterDivision] = useState('');
  const [selectedSubject, setSelectedSubject] = useState('');
  const [selectedSlot, setSelectedSlot] = useState('');
  const [selectedBatch, setSelectedBatch] = useState('all');

  const [attendance, setAttendance] = useState({});
  const [attendanceView, setAttendanceView] = useState('list'); // 'list' or 'grid'
  const [showCoverageDialog, setShowCoverageDialog] = useState(false);
  const [coveragePlan, setCoveragePlan] = useState(null);
  const [selectedTopics, setSelectedTopics] = useState([]);
  const [isEditMode, setIsEditMode] = useState(false);
  const [editRequests, setEditRequests] = useState([]);
  const [showEditRequestDialog, setShowEditRequestDialog] = useState(false);
  const [editRequestReason, setEditRequestReason] = useState('');
  const [pendingEditSlot, setPendingEditSlot] = useState(null);

  // Fetch today's schedule for lecturers
  useEffect(() => {
    if (user?.role === 'lecturer' || user?.role === 'hod') {
      fetchTodaySchedule();
      fetchEditRequests();
    } else {
      setScheduleLoading(false);
    }
  }, [user]);

  const fetchEditRequests = async () => {
    try {
      const res = await attendanceAPI.getEditRequests();
      setEditRequests(res.data || []);
    } catch { /* silent */ }
  };

  const fetchTodaySchedule = async () => {
    setScheduleLoading(true);
    try {
      const [scheduleRes, currentRes] = await Promise.all([
        lecturerAPI.getTodaySchedule(),
        lecturerAPI.getCurrentClass()
      ]);
      
      setTodaySchedule(scheduleRes.data.today_schedule || []);
      setIsTimetableLocked(scheduleRes.data.is_timetable_locked);
      setDayName(scheduleRes.data.day_name);
      setCurrentSlotNumber(scheduleRes.data.current_slot_number);
      setNextSlotNumber(scheduleRes.data.next_slot_number);
      
      // Auto-select current/next class
      if (currentRes.data.current_class) {
        setCurrentClass(currentRes.data.current_class);
        setActiveSlot(currentRes.data.current_class);
      }
    } catch (error) {
      console.error('Failed to fetch schedule:', error);
      toast.error('Failed to load today\'s schedule');
    } finally {
      setScheduleLoading(false);
    }
  };

  // When active slot changes, fetch students
  useEffect(() => {
    if (activeSlot) {
      fetchStudentsForSlot(activeSlot);
    }
  }, [activeSlot]);

  // For manual mode: fetch subjects when filters change
  useEffect(() => {
    if (filterBranch && filterYear && (viewMode === 'manual' || !isLecturer)) {
      fetchSubjects();
    }
  }, [filterBranch, filterYear, viewMode]);

  const fetchSubjects = async () => {
    try {
      const response = await subjectAPI.getSubjects({
        branch: filterBranch,
        year: parseInt(filterYear),
      });
      setSubjects(response.data);
    } catch (error) {
      console.error('Failed to fetch subjects:', error);
    }
  };

  const fetchStudentsForSlot = async (slot) => {
    setLoading(true);
    setStudents([]);
    try {
      const response = await attendanceAPI.getStudentsForAttendance({
        branch: slot.branch,
        year: parseInt(slot.year),
        division: slot.division,
        subject_id: slot.subject_id,
        date: slot.date || format(selectedDate, 'yyyy-MM-dd'),
        slot_number: parseInt(slot.slot_number),
        batch: slot.batch || undefined
      });

      // Backend returns { students: [], count: N, subject_type: '...' }
      const studentList = response.data.students || response.data || [];
      if (response.data.batch_warning) {
        toast.warning(response.data.batch_warning, { duration: 6000 });
      }
      // Sort numerically by roll_number
      studentList.sort((a, b) => {
        const ra = parseInt(a.roll_number) || 0;
        const rb = parseInt(b.roll_number) || 0;
        return ra - rb;
      });
      setStudents(studentList);
      
      // Initialize attendance state
      const attState = {};
      studentList.forEach((student) => {
        attState[student.id] = student.status || null;
      });
      setAttendance(attState);
    } catch (error) {
      console.error('Failed to fetch students:', error);
      toast.error('Failed to fetch students');
    } finally {
      setLoading(false);
    }
  };

  const fetchStudentsManual = async () => {
    if (!filterBranch || !filterYear || !filterDivision || !selectedSubject || !selectedSlot) {
      return;
    }
    
    const subject = subjects.find(s => s.id === selectedSubject);
    const isPractical = subject?.subject_type === 'practical';
    const slotNum = parseInt(selectedSlot);
    
    // Auto-merge practical slots (1+2, 3+4, 5+6)
    let mergedSlots = [slotNum];
    let isMerged = false;
    let displaySlot = slotNum;
    if (isPractical) {
      if (slotNum % 2 === 1 && slotNum + 1 <= 6) {
        mergedSlots = [slotNum, slotNum + 1];
        isMerged = true;
      } else if (slotNum % 2 === 0 && slotNum - 1 >= 1) {
        mergedSlots = [slotNum - 1, slotNum];
        isMerged = true;
        displaySlot = slotNum - 1;
      }
    }

    const manualSlot = {
      branch: filterBranch,
      year: filterYear,
      division: filterDivision,
      subject_id: selectedSubject,
      slot_number: displaySlot.toString(),
      date: format(selectedDate, 'yyyy-MM-dd'),
      subject_name: subject?.name || 'Unknown',
      subject_type: subject?.subject_type || 'theory',
      batch: isPractical && selectedBatch && selectedBatch !== 'all' ? selectedBatch : undefined,
      merged_slots: mergedSlots,
      is_merged: isMerged
    };
    setActiveSlot(manualSlot);
  };

  const selectSlotFromSchedule = (slot, forceEdit = false) => {
    if (slot.attendance_marked && !forceEdit) {
      toast.info('Attendance already submitted for this slot. Use the Edit button to modify it.');
      return;
    }
    setIsEditMode(!!slot.attendance_marked);
    const slotWithDate = {
      ...slot,
      date: format(new Date(), 'yyyy-MM-dd')
    };
    setActiveSlot(slotWithDate);
  };

  const toggleAttendance = (studentId, status) => {
    setAttendance((prev) => ({
      ...prev,
      [studentId]: prev[studentId] === status ? null : status,
    }));
  };

  const markAllPresent = () => {
    const newAttendance = {};
    students.forEach((student) => {
      newAttendance[student.id] = 'present';
    });
    setAttendance(newAttendance);
  };

  const markAllAbsent = () => {
    const newAttendance = {};
    students.forEach((student) => {
      newAttendance[student.id] = 'absent';
    });
    setAttendance(newAttendance);
  };

  const handleSubmit = async () => {
    if (!activeSlot) {
      toast.error('Please select a class first');
      return;
    }
    
    const attendanceData = Object.entries(attendance)
      .filter(([_, status]) => status !== null)
      .map(([student_id, status]) => ({ student_id, status }));

    if (attendanceData.length === 0) {
      toast.error('Please mark attendance for at least one student');
      return;
    }

    setIsSubmitting(true);
    try {
      await attendanceAPI.markBulkAttendance({
        subject_id: activeSlot.subject_id,
        date: activeSlot.date || format(selectedDate, 'yyyy-MM-dd'),
        slot_number: parseInt(activeSlot.slot_number),
        branch: activeSlot.branch,
        year: parseInt(activeSlot.year),
        division: activeSlot.division,
        attendance: attendanceData,
        batch: activeSlot.batch || undefined,
        merged_slots: activeSlot.merged_slots || undefined
      });

      const slotsMsg = activeSlot.is_merged 
        ? ` (Slots ${activeSlot.merged_slots?.join(' & ')})` 
        : '';
      toast.success(`Attendance marked successfully${slotsMsg}`);
      
      // Check for syllabus plan and prompt coverage selection
      try {
        const plansRes = await syllabusAPI.getPlans({ subject_id: activeSlot.subject_id });
        const activePlan = plansRes.data?.find(p => p.status === 'active');
        if (activePlan) {
          const subjectType = activeSlot.subject_type || 'theory';
          const topics = subjectType === 'practical' ? activePlan.practical_topics : activePlan.theory_topics;
          const pending = topics?.filter(t => !t.completed) || [];
          if (pending.length > 0) {
            setCoveragePlan({ ...activePlan, _type: subjectType });
            setSelectedTopics([]);
            setShowCoverageDialog(true);
          }
        }
      } catch { /* no syllabus plan, skip */ }
      
      fetchStudentsForSlot(activeSlot);
      fetchTodaySchedule();
      setIsEditMode(true);
    } catch (error) {
      const detail = error.response?.data?.detail || '';
      if (detail.startsWith('EDIT_APPROVAL_REQUIRED')) {
        setPendingEditSlot(activeSlot);
        setEditRequestReason('');
        setShowEditRequestDialog(true);
      } else {
        toast.error(detail || 'Failed to mark attendance');
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const { departments: dynamicBranches } = useDepartments();

  const availableBranches = user?.role === 'hod' 
    ? dynamicBranches.filter(b => b.value === user.department)
    : dynamicBranches;

  const selectedSubjectData = subjects.find(s => s.id === selectedSubject);
  const selectedSubjectIsPractical = selectedSubjectData?.subject_type === 'practical';

  // For practical subjects, show merged slot pairs
  const PRACTICAL_SLOT_PAIRS = [
    { value: '1', label: 'Slots 1 & 2 (10:15 - 12:15)', slots: [1, 2] },
    { value: '3', label: 'Slots 3 & 4 (13:00 - 15:00)', slots: [3, 4] },
    { value: '5', label: 'Slots 5 & 6 (15:15 - 17:15)', slots: [5, 6] },
  ];

  const presentCount = Object.values(attendance).filter(s => s === 'present').length;
  const absentCount = Object.values(attendance).filter(s => s === 'absent').length;

  const isLecturer = user?.role === 'lecturer' || user?.role === 'hod';

  // Render schedule slot card
  const renderScheduleSlot = (slot, isActive, isCurrent, isNext) => {
    const timing = LECTURE_TIMINGS.find(t => t.slot === slot.slot_number);
    const isPractical = slot.subject_type === 'practical';
    const isMerged = slot.is_merged;
    
    return (
      <div
        key={`${slot.slot_number}-${slot.batch || 'main'}`}
        onClick={() => selectSlotFromSchedule(slot)}
        className={`p-3 sm:p-4 rounded-lg border-2 cursor-pointer transition-all ${
          isActive 
            ? 'border-[#A81818] bg-red-50 ring-2 ring-[#A81818]/20' 
            : isCurrent 
              ? 'border-emerald-500 bg-emerald-50'
              : isNext
                ? 'border-blue-400 bg-blue-50'
                : 'border-stone-200 hover:border-stone-300 hover:bg-stone-50'
        }`}
        data-testid={`schedule-slot-${slot.slot_number}`}
      >
        <div className="flex items-start justify-between gap-2">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <span className={`px-2 py-0.5 rounded text-xs font-medium ${
                isPractical ? 'bg-amber-100 text-amber-700' : 'bg-red-100 text-red-700'
              }`}>
                {isMerged 
                  ? `Slots ${slot.merged_slots?.join(' & ')}` 
                  : `Slot ${slot.slot_number}`}
              </span>
              {isMerged && (
                <Badge className="bg-amber-500 text-white text-xs">2-Hour Block</Badge>
              )}
              {isCurrent && (
                <Badge className="bg-emerald-500 text-white text-xs">Current</Badge>
              )}
              {isNext && !isCurrent && (
                <Badge variant="outline" className="border-blue-400 text-blue-600 text-xs">Next</Badge>
              )}
              {slot.batch && (
                <Badge variant="outline" className="border-amber-400 text-amber-600 text-xs">
                  Batch {slot.batch}
                </Badge>
              )}
              {slot.is_override && (
                <Badge variant="outline" className="border-purple-400 text-purple-600 text-xs">
                  Substitution
                </Badge>
              )}
              {slot.attendance_marked && (
                <Badge className="bg-emerald-600 text-white text-xs" data-testid={`submitted-badge-${slot.slot_number}`}>
                  ✓ Submitted
                </Badge>
              )}
            </div>
            <h4 className="font-semibold text-stone-800 mt-1.5 truncate">{slot.subject_name}</h4>
            <p className="text-xs text-stone-500 mt-0.5">
              {slot.branch} - Year {slot.year} - Div {slot.division}
            </p>
            {slot.attendance_marked && (
              <button
                onClick={(e) => { e.stopPropagation(); selectSlotFromSchedule(slot, true); }}
                className="mt-2 inline-flex items-center gap-1 px-2.5 py-1 rounded-md border border-amber-400 bg-amber-50 text-amber-700 text-xs font-medium hover:bg-amber-100 transition-colors"
                data-testid={`edit-attendance-btn-${slot.slot_number}`}
              >
                <Settings className="h-3 w-3" /> Edit Attendance
              </button>
            )}
          </div>
          <div className="text-right shrink-0">
            <p className="text-sm font-medium text-stone-700">
              {formatTime(slot.start_time || timing?.start || '')}
            </p>
            <p className="text-xs text-stone-500">
              {formatTime(slot.end_time || timing?.end || '')}
            </p>
            {isPractical && (
              <Beaker className="h-4 w-4 text-amber-500 mt-1 ml-auto" />
            )}
          </div>
        </div>
        {isActive && (
          <div className="mt-2 pt-2 border-t border-stone-200">
            <p className="text-xs text-[#A81818] font-medium flex items-center gap-1">
              <CheckCircle2 className="h-3 w-3" />
              Selected for attendance{isMerged ? ' (2-hour block)' : ''}
            </p>
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="space-y-4 sm:space-y-6 animate-fade-in" data-testid="attendance-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="font-heading text-xl sm:text-2xl font-bold text-stone-800">Mark Attendance</h1>
          <p className="text-sm sm:text-base text-stone-500">
            {isLecturer ? 'Quick attendance for your scheduled classes' : 'Record student attendance'}
          </p>
        </div>
        {isLecturer && isTimetableLocked && (
          <Badge className="bg-emerald-100 text-emerald-700 border-emerald-300 w-fit">
            <Lock className="h-3 w-3 mr-1" />
            Timetable Active
          </Badge>
        )}
      </div>

      {/* Attendance Edit Requests (HOD approvals / lecturer status) */}
      {editRequests.length > 0 && (user?.role === 'hod' || user?.role === 'lecturer') && (
        <Card className="border-amber-200" data-testid="edit-requests-card">
          <CardHeader className="p-3 sm:p-4">
            <CardTitle className="text-sm sm:text-base flex items-center gap-2">
              <AlertCircle className="h-4 w-4 text-amber-600" />
              Attendance Edit Requests
            </CardTitle>
          </CardHeader>
          <CardContent className="p-3 sm:p-4 pt-0 space-y-2">
            {editRequests.slice(0, 6).map((req) => (
              <div key={req.id} className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 p-2.5 rounded-lg border bg-stone-50" data-testid={`edit-request-${req.id}`}>
                <div className="text-xs sm:text-sm">
                  <span className="font-medium">{user?.role === 'hod' ? req.requester_name : 'You'}</span>
                  {' — '}{req.subject_name} • {req.date} • Slot {req.slot_number} • Y{req.year} {req.division}
                  {req.reason && <span className="text-stone-500"> • "{req.reason}"</span>}
                </div>
                <div className="flex items-center gap-2">
                  {req.status === 'pending' && user?.role === 'hod' ? (
                    <>
                      <Button size="sm" className="h-7 bg-emerald-600 hover:bg-emerald-700 text-xs" data-testid={`approve-edit-${req.id}`}
                        onClick={async () => {
                          try {
                            await attendanceAPI.decideEditRequest(req.id, true);
                            toast.success('Edit request approved');
                            fetchEditRequests();
                          } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
                        }}>
                        Approve
                      </Button>
                      <Button size="sm" variant="outline" className="h-7 border-red-300 text-red-600 text-xs" data-testid={`reject-edit-${req.id}`}
                        onClick={async () => {
                          try {
                            await attendanceAPI.decideEditRequest(req.id, false);
                            toast.success('Edit request rejected');
                            fetchEditRequests();
                          } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
                        }}>
                        Reject
                      </Button>
                    </>
                  ) : (
                    <Badge className={
                      req.status === 'approved' ? (req.used ? 'bg-stone-400 text-white' : 'bg-emerald-600 text-white')
                        : req.status === 'rejected' ? 'bg-red-500 text-white' : 'bg-amber-500 text-white'
                    }>
                      {req.status === 'approved' && req.used ? 'Used' : req.status}
                    </Badge>
                  )}
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      {/* View Mode Tabs - Only for lecturers */}
      {isLecturer && (
        <Tabs value={viewMode} onValueChange={setViewMode} className="w-full">
          <TabsList className="grid w-full grid-cols-4 max-w-lg">
            <TabsTrigger value="smart" className="flex items-center gap-1.5" data-testid="tab-smart">
              <Zap className="h-4 w-4" />
              <span className="hidden sm:inline">Smart</span>
            </TabsTrigger>
            <TabsTrigger value="day" className="flex items-center gap-1.5" data-testid="tab-day">
              <List className="h-4 w-4" />
              <span className="hidden sm:inline">Today</span>
            </TabsTrigger>
            <TabsTrigger value="manual" className="flex items-center gap-1.5" data-testid="tab-manual">
              <Settings className="h-4 w-4" />
              <span className="hidden sm:inline">Manual</span>
            </TabsTrigger>
            <TabsTrigger value="register" className="flex items-center gap-1.5" data-testid="tab-register">
              <List className="h-4 w-4" />
              <span className="hidden sm:inline">My Register</span>
            </TabsTrigger>
          </TabsList>

          {/* My Register - filled attendance history */}
          <TabsContent value="register" className="mt-4">
            {viewMode === 'register' && <MyAttendanceRegister />}
          </TabsContent>

          {/* Smart Mode - Current/Next class */}
          <TabsContent value="smart" className="mt-4">
            {scheduleLoading ? (
              <Card>
                <CardContent className="py-12">
                  <div className="flex flex-col items-center justify-center">
                    <Loader2 className="h-8 w-8 animate-spin text-[#A81818]" />
                    <p className="mt-2 text-stone-500">Loading your schedule...</p>
                  </div>
                </CardContent>
              </Card>
            ) : !isTimetableLocked ? (
              <Card className="border-amber-200 bg-amber-50">
                <CardContent className="py-8">
                  <div className="text-center">
                    <AlertCircle className="h-12 w-12 mx-auto mb-3 text-amber-500" />
                    <h3 className="font-semibold text-amber-800 mb-2">Timetable Not Locked</h3>
                    <p className="text-sm text-amber-700">
                      Please ask your HOD to lock the timetable to enable quick attendance.
                    </p>
                    <Button 
                      variant="outline" 
                      className="mt-4"
                      onClick={() => setViewMode('manual')}
                    >
                      Use Manual Mode
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ) : currentClass ? (
              <div className="space-y-4">
                <Card className="border-t-4 border-t-emerald-500">
                  <CardHeader className="pb-2">
                    <CardTitle className="flex items-center gap-2 text-base">
                      <Clock className="h-5 w-5 text-emerald-600" />
                      {currentSlotNumber === currentClass.slot_number ? 'Current Class' : 'Next Class'}
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    {renderScheduleSlot(
                      currentClass, 
                      activeSlot?.slot_number === currentClass.slot_number,
                      currentSlotNumber === currentClass.slot_number,
                      nextSlotNumber === currentClass.slot_number
                    )}
                  </CardContent>
                </Card>
              </div>
            ) : (
              <Card>
                <CardContent className="py-12">
                  <div className="text-center text-stone-500">
                    <Clock className="h-12 w-12 mx-auto mb-3 opacity-50" />
                    <p className="font-medium">No classes scheduled right now</p>
                    <p className="text-sm mt-1">Check the "Today" tab to see your full schedule</p>
                  </div>
                </CardContent>
              </Card>
            )}
          </TabsContent>

          {/* Day View - All today's classes */}
          <TabsContent value="day" className="mt-4">
            {scheduleLoading ? (
              <Card>
                <CardContent className="py-12">
                  <div className="flex flex-col items-center justify-center">
                    <Loader2 className="h-8 w-8 animate-spin text-[#A81818]" />
                    <p className="mt-2 text-stone-500">Loading schedule...</p>
                  </div>
                </CardContent>
              </Card>
            ) : todaySchedule.length > 0 ? (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base sm:text-lg">
                    <CalendarIcon className="h-5 w-5 text-[#A81818]" />
                    {dayName}'s Schedule ({todaySchedule.length} classes)
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid gap-3">
                    {todaySchedule.map((slot) => 
                      renderScheduleSlot(
                        slot,
                        activeSlot?.slot_number === slot.slot_number && activeSlot?.batch === slot.batch,
                        currentSlotNumber === slot.slot_number,
                        nextSlotNumber === slot.slot_number
                      )
                    )}
                  </div>
                </CardContent>
              </Card>
            ) : (
              <Card>
                <CardContent className="py-12">
                  <div className="text-center text-stone-500">
                    <CalendarIcon className="h-12 w-12 mx-auto mb-3 opacity-50" />
                    <p>No classes scheduled for {dayName}</p>
                  </div>
                </CardContent>
              </Card>
            )}
          </TabsContent>

          {/* Manual Mode - Full filters */}
          <TabsContent value="manual" className="mt-4">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Manual Selection</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
                  <div>
                    <Label className="text-xs mb-1.5 block">Date</Label>
                    <Popover>
                      <PopoverTrigger asChild>
                        <Button variant="outline" className="w-full justify-start text-left font-normal text-sm">
                          <CalendarIcon className="mr-2 h-4 w-4" />
                          {format(selectedDate, 'dd MMM')}
                        </Button>
                      </PopoverTrigger>
                      <PopoverContent className="w-auto p-0">
                        <Calendar
                          mode="single"
                          selected={selectedDate}
                          onSelect={(date) => date && setSelectedDate(date)}
                          initialFocus
                        />
                      </PopoverContent>
                    </Popover>
                  </div>
                  <div>
                    <Label className="text-xs mb-1.5 block">Branch</Label>
                    <Select value={filterBranch} onValueChange={setFilterBranch}>
                      <SelectTrigger className="text-sm"><SelectValue placeholder="Select" /></SelectTrigger>
                      <SelectContent>
                        {availableBranches.map((b) => (
                          <SelectItem key={b.value} value={b.value}>{b.value}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div>
                    <Label className="text-xs mb-1.5 block">Year</Label>
                    <Select value={filterYear} onValueChange={setFilterYear}>
                      <SelectTrigger className="text-sm"><SelectValue placeholder="Select" /></SelectTrigger>
                      <SelectContent>
                        {YEARS.map((y) => (
                          <SelectItem key={y.value} value={y.value.toString()}>{y.label}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div>
                    <Label className="text-xs mb-1.5 block">Division</Label>
                    <Select value={filterDivision} onValueChange={setFilterDivision}>
                      <SelectTrigger className="text-sm"><SelectValue placeholder="Select" /></SelectTrigger>
                      <SelectContent>
                        {DIVISIONS.map((d) => (
                          <SelectItem key={d} value={d}>Div {d}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div>
                    <Label className="text-xs mb-1.5 block">Subject</Label>
                    <Select value={selectedSubject} onValueChange={(v) => { setSelectedSubject(v); setSelectedSlot(''); }} disabled={!filterBranch || !filterYear}>
                      <SelectTrigger className="text-sm"><SelectValue placeholder="Select" /></SelectTrigger>
                      <SelectContent>
                        {subjects.map((s) => (
                          <SelectItem key={s.id} value={s.id}>
                            {s.name} {s.subject_type === 'practical' ? '(P)' : '(T)'}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div>
                    <Label className="text-xs mb-1.5 block">Slot</Label>
                    <Select value={selectedSlot} onValueChange={setSelectedSlot}>
                      <SelectTrigger className="text-sm"><SelectValue placeholder="Select" /></SelectTrigger>
                      <SelectContent>
                        {selectedSubjectIsPractical ? (
                          PRACTICAL_SLOT_PAIRS.map((p) => (
                            <SelectItem key={p.value} value={p.value}>{p.label}</SelectItem>
                          ))
                        ) : (
                          LECTURE_TIMINGS.map((t) => (
                            <SelectItem key={t.slot} value={t.slot.toString()}>
                              {t.slot} ({formatTime(t.start)})
                            </SelectItem>
                          ))
                        )}
                      </SelectContent>
                    </Select>
                  </div>
                  {selectedSubjectIsPractical && (
                    <div>
                      <Label className="text-xs mb-1.5 block">Batch</Label>
                      <Select value={selectedBatch} onValueChange={setSelectedBatch}>
                        <SelectTrigger className="text-sm" data-testid="manual-batch-select"><SelectValue placeholder="All batches" /></SelectTrigger>
                        <SelectContent>
                          <SelectItem value="all">All batches</SelectItem>
                          {['A', 'B', 'C'].map((b) => (
                            <SelectItem key={b} value={b}>Batch {b}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                  )}
                </div>
                {selectedSubjectIsPractical && (
                  <div className="mt-2">
                    <Badge className="bg-amber-100 text-amber-700 border-amber-200">
                      <Beaker className="h-3 w-3 mr-1" />
                      Practical — attendance marked for 2-hour block automatically
                    </Badge>
                  </div>
                )}
                <Button 
                  className="mt-4 bg-[#A81818] hover:bg-[#8B1414]"
                  onClick={fetchStudentsManual}
                  disabled={!filterBranch || !filterYear || !filterDivision || !selectedSubject || !selectedSlot}
                >
                  Load Students
                </Button>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      )}

      {/* For non-lecturers, show manual mode directly */}
      {!isLecturer && (
        <Card>
          <CardContent className="p-3 sm:p-4">
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
              <div>
                <Label className="text-xs mb-1.5 block">Date</Label>
                <Popover>
                  <PopoverTrigger asChild>
                    <Button variant="outline" className="w-full justify-start text-left font-normal text-sm">
                      <CalendarIcon className="mr-2 h-4 w-4" />
                      {format(selectedDate, 'dd MMM yyyy')}
                    </Button>
                  </PopoverTrigger>
                  <PopoverContent className="w-auto p-0">
                    <Calendar
                      mode="single"
                      selected={selectedDate}
                      onSelect={(date) => date && setSelectedDate(date)}
                      initialFocus
                    />
                  </PopoverContent>
                </Popover>
              </div>
              <div>
                <Label className="text-xs mb-1.5 block">Branch</Label>
                <Select value={filterBranch} onValueChange={setFilterBranch}>
                  <SelectTrigger className="text-sm"><SelectValue placeholder="Select" /></SelectTrigger>
                  <SelectContent>
                    {availableBranches.map((b) => (
                      <SelectItem key={b.value} value={b.value}>{b.value}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label className="text-xs mb-1.5 block">Year</Label>
                <Select value={filterYear} onValueChange={setFilterYear}>
                  <SelectTrigger className="text-sm"><SelectValue placeholder="Select" /></SelectTrigger>
                  <SelectContent>
                    {YEARS.map((y) => (
                      <SelectItem key={y.value} value={y.value.toString()}>{y.label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label className="text-xs mb-1.5 block">Division</Label>
                <Select value={filterDivision} onValueChange={setFilterDivision}>
                  <SelectTrigger className="text-sm"><SelectValue placeholder="Select" /></SelectTrigger>
                  <SelectContent>
                    {DIVISIONS.map((d) => (
                      <SelectItem key={d} value={d}>Div {d}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label className="text-xs mb-1.5 block">Subject</Label>
                <Select value={selectedSubject} onValueChange={(v) => { setSelectedSubject(v); setSelectedSlot(''); }} disabled={!filterBranch || !filterYear}>
                  <SelectTrigger className="text-sm"><SelectValue placeholder="Select" /></SelectTrigger>
                  <SelectContent>
                    {subjects.map((s) => (
                      <SelectItem key={s.id} value={s.id}>
                        {s.name} {s.subject_type === 'practical' ? '(P)' : '(T)'}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label className="text-xs mb-1.5 block">Slot</Label>
                <Select value={selectedSlot} onValueChange={setSelectedSlot}>
                  <SelectTrigger className="text-sm"><SelectValue placeholder="Select" /></SelectTrigger>
                  <SelectContent>
                    {selectedSubjectIsPractical ? (
                      PRACTICAL_SLOT_PAIRS.map((p) => (
                        <SelectItem key={p.value} value={p.value}>{p.label}</SelectItem>
                      ))
                    ) : (
                      LECTURE_TIMINGS.map((t) => (
                        <SelectItem key={t.slot} value={t.slot.toString()}>
                          {t.slot} ({formatTime(t.start)})
                        </SelectItem>
                      ))
                    )}
                  </SelectContent>
                </Select>
              </div>
              {selectedSubjectIsPractical && (
                <div>
                  <Label className="text-xs mb-1.5 block">Batch</Label>
                  <Select value={selectedBatch} onValueChange={setSelectedBatch}>
                    <SelectTrigger className="text-sm" data-testid="manual-batch-select"><SelectValue placeholder="All batches" /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">All batches</SelectItem>
                      {['A', 'B', 'C'].map((b) => (
                        <SelectItem key={b} value={b}>Batch {b}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              )}
            </div>
            {selectedSubjectIsPractical && (
              <div className="mt-2">
                <Badge className="bg-amber-100 text-amber-700 border-amber-200">
                  <Beaker className="h-3 w-3 mr-1" />
                  Practical — attendance marked for 2-hour block automatically
                </Badge>
              </div>
            )}
            <Button 
              className="mt-4 bg-[#A81818] hover:bg-[#8B1414]"
              onClick={fetchStudentsManual}
              disabled={!filterBranch || !filterYear || !filterDivision || !selectedSubject || !selectedSlot}
            >
              Load Students
            </Button>
          </CardContent>
        </Card>
      )}

      {/* Student Attendance List */}
      {students.length > 0 && activeSlot && (
        <Card data-testid="attendance-list">
          <CardHeader className="p-3 sm:p-4 lg:p-6">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
              <div>
                <CardTitle className="flex items-center gap-2 text-base sm:text-lg flex-wrap">
                  <Users className="h-4 w-4 sm:h-5 sm:w-5 text-[#A81818]" />
                  {activeSlot.subject_name} - {students.length} Students
                  <Badge variant="outline" className="border-[#A81818] text-[#A81818] text-xs" data-testid="attendance-date-badge">
                    <CalendarIcon className="h-3 w-3 mr-1" />
                    {format(new Date(activeSlot.date || selectedDate), 'dd MMM yyyy (EEEE)')}
                  </Badge>
                  {isEditMode && (
                    <Badge className="bg-amber-500 text-white text-xs" data-testid="edit-mode-badge">Editing Submitted Attendance</Badge>
                  )}
                </CardTitle>
                <p className="text-sm text-stone-500 mt-1">
                  {activeSlot.branch} Year {activeSlot.year} Div {activeSlot.division}
                  {activeSlot.batch && ` • Batch ${activeSlot.batch}`}
                  {activeSlot.is_merged 
                    ? ` • Slots ${activeSlot.merged_slots?.join(' & ')} (2-Hour Block)` 
                    : ` • Slot ${activeSlot.slot_number}`}
                </p>
              </div>
              <div className="flex items-center gap-2 flex-wrap">
                <div className="flex items-center border rounded-lg overflow-hidden" data-testid="view-toggle">
                  <button
                    onClick={() => setAttendanceView('list')}
                    className={`flex items-center gap-1 px-2.5 py-1.5 text-xs font-medium transition-colors ${attendanceView === 'list' ? 'bg-[#A81818] text-white' : 'bg-white text-stone-600 hover:bg-stone-50'}`}
                    data-testid="view-list-btn"
                  >
                    <LayoutList className="h-3.5 w-3.5" />
                    <span className="hidden sm:inline">List</span>
                  </button>
                  <button
                    onClick={() => setAttendanceView('grid')}
                    className={`flex items-center gap-1 px-2.5 py-1.5 text-xs font-medium transition-colors ${attendanceView === 'grid' ? 'bg-[#A81818] text-white' : 'bg-white text-stone-600 hover:bg-stone-50'}`}
                    data-testid="view-grid-btn"
                  >
                    <Grid3X3 className="h-3.5 w-3.5" />
                    <span className="hidden sm:inline">Grid</span>
                  </button>
                </div>
                <Button variant="outline" size="sm" onClick={markAllPresent} data-testid="mark-all-present" className="flex-1 sm:flex-none text-xs sm:text-sm">
                  <CheckCircle2 className="h-3 w-3 sm:h-4 sm:w-4 mr-1 text-emerald-600" />
                  <span className="hidden sm:inline">All Present</span>
                  <span className="sm:hidden">Present</span>
                </Button>
                <Button variant="outline" size="sm" onClick={markAllAbsent} data-testid="mark-all-absent" className="flex-1 sm:flex-none text-xs sm:text-sm">
                  <XCircle className="h-3 w-3 sm:h-4 sm:w-4 mr-1 text-red-600" />
                  <span className="hidden sm:inline">All Absent</span>
                  <span className="sm:hidden">Absent</span>
                </Button>
              </div>
            </div>
            <div className="flex gap-3 sm:gap-4 mt-2 text-xs sm:text-sm">
              <span className="text-emerald-600 font-medium">Present: {presentCount}</span>
              <span className="text-red-600 font-medium">Absent: {absentCount}</span>
              <span className="text-stone-500">Unmarked: {students.length - presentCount - absentCount}</span>
            </div>
            {attendanceView === 'grid' && (
              <div className="flex items-center gap-3 mt-2 text-xs text-stone-500">
                <span className="flex items-center gap-1"><span className="inline-block w-3 h-3 rounded bg-emerald-500"></span> Present</span>
                <span className="flex items-center gap-1"><span className="inline-block w-3 h-3 rounded bg-red-500"></span> Absent</span>
                <span className="flex items-center gap-1"><span className="inline-block w-3 h-3 rounded bg-stone-200 border border-stone-300"></span> Unmarked</span>
                <span className="ml-auto text-stone-400">Tap to toggle P → A → clear</span>
              </div>
            )}
          </CardHeader>
          <CardContent className="p-3 sm:p-4 lg:p-6 pt-0">
            {loading ? (
              <div className="flex items-center justify-center py-12">
                <Loader2 className="h-8 w-8 animate-spin text-[#A81818]" />
              </div>
            ) : attendanceView === 'grid' ? (
              /* Grid View */
              <div className="grid grid-cols-5 sm:grid-cols-8 md:grid-cols-10 lg:grid-cols-12 gap-2" data-testid="attendance-grid">
                {students.map((student) => {
                  const status = attendance[student.id];
                  return (
                    <button
                      key={student.id}
                      onClick={() => {
                        setAttendance(prev => ({
                          ...prev,
                          [student.id]: prev[student.id] === null || !prev[student.id]
                            ? 'present'
                            : prev[student.id] === 'present'
                            ? 'absent'
                            : null
                        }));
                      }}
                      className={`relative aspect-square rounded-lg font-bold text-sm sm:text-base flex items-center justify-center transition-all border-2 ${
                        status === 'present'
                          ? 'bg-emerald-500 border-emerald-600 text-white shadow-md shadow-emerald-200'
                          : status === 'absent'
                          ? 'bg-red-500 border-red-600 text-white shadow-md shadow-red-200'
                          : 'bg-stone-100 border-stone-300 text-stone-700 hover:border-stone-400 hover:bg-stone-200'
                      }`}
                      title={`${student.name} (Roll: ${student.roll_number || 'N/A'}) - ${status || 'Unmarked'}`}
                      data-testid={`grid-roll-${student.id}`}
                    >
                      {student.roll_number || '?'}
                      {status && (
                        <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-white flex items-center justify-center text-[10px] font-bold shadow">
                          {status === 'present' ? <span className="text-emerald-600">P</span> : <span className="text-red-600">A</span>}
                        </span>
                      )}
                    </button>
                  );
                })}
              </div>
            ) : (
              /* List View */
              <div className="space-y-2">
                {students.map((student, index) => (
                  <div
                    key={student.id}
                    className={`flex flex-col sm:flex-row sm:items-center justify-between gap-2 sm:gap-3 p-2.5 sm:p-3 rounded-lg border ${
                      attendance[student.id] === 'present'
                        ? 'bg-emerald-50 border-emerald-200'
                        : attendance[student.id] === 'absent'
                        ? 'bg-red-50 border-red-200'
                        : 'bg-stone-50 border-stone-200'
                    }`}
                    data-testid={`student-row-${student.id}`}
                  >
                    <div className="flex items-center gap-2 sm:gap-3">
                      <span className="text-xs sm:text-sm text-stone-500 w-6 sm:w-8">{index + 1}.</span>
                      <div className="min-w-0">
                        <p className="font-medium text-sm sm:text-base text-stone-800 truncate">{student.name}</p>
                        <p className="text-xs sm:text-sm text-stone-500">
                          {student.enrollment_no}
                          {student.roll_number && ` • Roll: ${student.roll_number}`}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2 ml-8 sm:ml-0">
                      <Button
                        variant={attendance[student.id] === 'present' ? 'default' : 'outline'}
                        size="sm"
                        onClick={() => toggleAttendance(student.id, 'present')}
                        className={`flex-1 sm:flex-none ${attendance[student.id] === 'present' ? 'bg-emerald-600 hover:bg-emerald-700' : ''}`}
                        data-testid={`present-${student.id}`}
                      >
                        <CheckCircle2 className="h-4 w-4 mr-1" />
                        P
                      </Button>
                      <Button
                        variant={attendance[student.id] === 'absent' ? 'default' : 'outline'}
                        size="sm"
                        onClick={() => toggleAttendance(student.id, 'absent')}
                        className={`flex-1 sm:flex-none ${attendance[student.id] === 'absent' ? 'bg-red-600 hover:bg-red-700' : ''}`}
                        data-testid={`absent-${student.id}`}
                      >
                        <XCircle className="h-4 w-4 mr-1" />
                        A
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}

            <div className="mt-4 sm:mt-6 flex justify-end">
              <Button
                onClick={handleSubmit}
                className="bg-[#A81818] hover:bg-[#8B1414] w-full sm:w-auto"
                disabled={isSubmitting}
                data-testid="submit-attendance-btn"
              >
                {isSubmitting ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Saving...
                  </>
                ) : (
                  <>
                    <ClipboardCheck className="mr-2 h-4 w-4" />
                    Submit Attendance ({presentCount + absentCount}/{students.length})
                  </>
                )}
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Empty state when no students */}
      {!loading && students.length === 0 && activeSlot && (
        <Card>
          <CardContent className="py-12">
            <div className="text-center text-stone-500">
              <Users className="h-12 w-12 mx-auto mb-3 opacity-50" />
              <p>No students found for this class</p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Initial state - no slot selected */}
      {!activeSlot && !scheduleLoading && isLecturer && viewMode !== 'manual' && todaySchedule.length > 0 && (
        <Card>
          <CardContent className="py-12">
            <div className="text-center text-stone-500">
              <ClipboardCheck className="h-12 w-12 mx-auto mb-3 opacity-50" />
              <p>Select a class from your schedule to mark attendance</p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Edit Approval Request Dialog */}
      <Dialog open={showEditRequestDialog} onOpenChange={setShowEditRequestDialog}>
        <DialogContent className="max-w-md" data-testid="edit-request-dialog">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Lock className="h-5 w-5 text-amber-600" />
              HOD Approval Required
            </DialogTitle>
          </DialogHeader>
          <p className="text-sm text-stone-600">
            This attendance was submitted on a previous day. To edit it, send a request to your HOD with a reason. Once approved, you can edit it once.
          </p>
          <div>
            <Label>Reason for editing</Label>
            <textarea
              className="w-full mt-1 p-2 border rounded-md text-sm min-h-[80px] focus:outline-none focus:ring-2 focus:ring-[#A81818]/30"
              value={editRequestReason}
              onChange={(e) => setEditRequestReason(e.target.value)}
              placeholder="e.g., Marked wrong student absent by mistake"
              data-testid="edit-request-reason-input"
            />
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowEditRequestDialog(false)}>Cancel</Button>
            <Button
              className="bg-[#A81818] hover:bg-[#8B1414]"
              disabled={!editRequestReason.trim()}
              data-testid="send-edit-request-btn"
              onClick={async () => {
                try {
                  await attendanceAPI.createEditRequest({
                    subject_id: pendingEditSlot.subject_id,
                    date: pendingEditSlot.date || format(selectedDate, 'yyyy-MM-dd'),
                    slot_number: parseInt(pendingEditSlot.slot_number),
                    branch: pendingEditSlot.branch,
                    year: parseInt(pendingEditSlot.year),
                    division: pendingEditSlot.division,
                    batch: pendingEditSlot.batch || null,
                    reason: editRequestReason.trim()
                  });
                  toast.success('Edit request sent to HOD for approval');
                  setShowEditRequestDialog(false);
                  fetchEditRequests();
                } catch (e) {
                  toast.error(e.response?.data?.detail || 'Failed to send request');
                }
              }}
            >
              Send Request
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Post-Attendance Syllabus Coverage Dialog */}
      <Dialog open={showCoverageDialog} onOpenChange={setShowCoverageDialog}>
        <DialogContent className="max-w-lg max-h-[80vh] overflow-y-auto" data-testid="post-attendance-coverage-dialog">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <CheckCircle2 className="h-5 w-5 text-[#A81818]" />
              What did you cover today?
            </DialogTitle>
          </DialogHeader>
          {coveragePlan && (() => {
            const isP = coveragePlan._type === 'practical';
            const topics = isP ? coveragePlan.practical_topics : coveragePlan.theory_topics;
            const pending = topics?.filter(t => !t.completed) || [];
            return (
              <div>
                <p className="text-sm text-stone-500 mb-3">
                  Select the {isP ? 'practicals' : 'topics'} covered in this {isP ? 'practical session' : 'lecture'}:
                </p>
                <div className="space-y-2 max-h-60 overflow-y-auto">
                  {pending.map((t) => {
                    const no = isP ? t.practical_no : t.topic_no;
                    return (
                      <label key={no} className={`flex items-center gap-3 p-2.5 rounded-lg border cursor-pointer transition-colors ${selectedTopics.includes(no) ? 'bg-emerald-50 border-emerald-300' : 'hover:bg-stone-50'}`}>
                        <Checkbox
                          checked={selectedTopics.includes(no)}
                          onCheckedChange={() =>
                            setSelectedTopics(prev => prev.includes(no) ? prev.filter(n => n !== no) : [...prev, no])
                          }
                        />
                        <span className="text-sm flex-1">
                          <strong>{no}.</strong> {t.title}
                          {!isP && t.unit && <span className="text-xs text-stone-400 ml-2">({t.unit})</span>}
                        </span>
                      </label>
                    );
                  })}
                </div>
                {pending.length === 0 && (
                  <p className="text-center py-6 text-emerald-600 text-sm">All topics completed!</p>
                )}
              </div>
            );
          })()}
          <DialogFooter className="gap-2">
            <Button variant="outline" onClick={() => setShowCoverageDialog(false)}>Skip</Button>
            <Button
              className="bg-[#A81818] hover:bg-[#8B1414]"
              disabled={selectedTopics.length === 0}
              onClick={async () => {
                const isP = coveragePlan._type === 'practical';
                try {
                  await syllabusAPI.markCoverage({
                    plan_id: coveragePlan.id,
                    topics_covered: isP ? [] : selectedTopics,
                    practicals_covered: isP ? selectedTopics : [],
                    type: isP ? 'practical' : 'theory',
                    date: format(selectedDate, 'yyyy-MM-dd'),
                    slot_number: activeSlot?.slot_number ? parseInt(activeSlot.slot_number) : undefined,
                  });
                  toast.success(`${selectedTopics.length} ${isP ? 'practicals' : 'topics'} marked as covered!`);
                } catch { toast.error('Failed to save coverage'); }
                setShowCoverageDialog(false);
              }}
              data-testid="save-coverage-btn"
            >
              Save ({selectedTopics.length} selected)
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
