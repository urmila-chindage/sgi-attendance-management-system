import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { timetableAPI, subjectAPI, userAPI, classAPI, infrastructureAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Label } from '../components/ui/label';
import { Input } from '../components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '../components/ui/dialog';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Badge } from '../components/ui/badge';
import { BRANCHES, YEARS, DIVISIONS, DAYS, LECTURE_TIMINGS, formatTime } from '../lib/utils';
import { useDepartments } from '../hooks/useDepartments';
import { Calendar, Plus, Loader2, Clock, BookOpen, Beaker, Lock, Unlock, Pencil, Trash2, RefreshCw, ArrowRightLeft, User, Eye, Check, X } from 'lucide-react';
import {
  Popover, PopoverContent, PopoverTrigger,
} from '../components/ui/popover';

// Practical slot combinations (2 hours each)
const PRACTICAL_SLOTS = [
  { id: '1-2', slots: [1, 2], label: 'Slot 1-2', start: '10:15', end: '12:15' },
  { id: '3-4', slots: [3, 4], label: 'Slot 3-4', start: '13:00', end: '15:00' },
  { id: '5-6', slots: [5, 6], label: 'Slot 5-6', start: '15:15', end: '17:15' },
];

// Theory slots (1 hour each)
const THEORY_SLOTS = LECTURE_TIMINGS.map(t => ({
  id: t.slot.toString(),
  slots: [t.slot],
  label: `Slot ${t.slot}`,
  start: t.start,
  end: t.end,
}));

export default function TimetablePage() {
  const { user } = useAuth();
  const [timetable, setTimetable] = useState([]);
  const [subjects, setSubjects] = useState([]);
  const [lecturers, setLecturers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isLocked, setIsLocked] = useState(false);
  const [editingSlot, setEditingSlot] = useState(null);
  const [rooms, setRooms] = useState([]);
  
  // Lecturer personal timetable state
  const [personalTimetable, setPersonalTimetable] = useState(null);
  const [viewMode, setViewMode] = useState(user?.role === 'lecturer' ? 'personal' : 'class'); // 'personal' or 'class'
  const [personalLoading, setPersonalLoading] = useState(false);

  const [filterBranch, setFilterBranch] = useState(user?.department || '');
  const [filterYear, setFilterYear] = useState('');
  const [filterDivision, setFilterDivision] = useState('');
  const [filterDate, setFilterDate] = useState(new Date().toISOString().split('T')[0]);

  const [formData, setFormData] = useState({
    branch: '',
    year: '',
    division: '',
    day_of_week: '',
    subject_id: '',
    slot_selection: '', // Will hold slot ID like '1' for theory or '1-2' for practical
    lecturer_id: '',
    room: '',
    batch: '', // For practical subjects: A, B, or C
  });

  // Dynamic batch count based on class
  const [practicalBatchCount, setPracticalBatchCount] = useState(3);
  
  // Get available batches based on class configuration
  const getAvailableBatches = () => {
    const allBatches = ['A', 'B', 'C'];
    return allBatches.slice(0, practicalBatchCount);
  };

  // Super Admin and HOD can manage timetable, Principal is view-only
  const canManage = ['super_admin', 'hod'].includes(user?.role);
  const canLock = ['super_admin', 'hod'].includes(user?.role);

  // Quick-fill state for clicking empty cells
  const [quickFill, setQuickFill] = useState({ open: false, day: null, slot: null, type: 'theory', subject_id: '', lecturer_id: '', room: '', batch: '' });
  // Practical quick-fill: batch-wise assignments
  const [practicalFill, setPracticalFill] = useState([]);

  const initPracticalFill = () => {
    const batches = getAvailableBatches();
    return batches.map(b => ({ batch: b, subject_id: '', lecturer_id: '', room: '' }));
  };

  const handleQuickFill = async () => {
    if (quickFill.type === 'practical') {
      // Practical: submit batch-wise
      const filled = practicalFill.filter(p => p.subject_id && p.lecturer_id);
      if (filled.length === 0) {
        toast.error('Assign at least one batch');
        return;
      }
      try {
        const slot1 = quickFill.slot;
        const slot2 = slot1 + 1;
        if (slot2 > 6) {
          toast.error('Practical needs 2 consecutive slots. Pick slot 1, 3, or 5.');
          return;
        }
        for (const pf of filled) {
          const slotData = {
            branch: filterBranch, year: parseInt(filterYear), division: filterDivision,
            day_of_week: quickFill.day, subject_id: pf.subject_id, lecturer_id: pf.lecturer_id,
            room: pf.room || '', batch: pf.batch,
          };
          await timetableAPI.createSlot({ ...slotData, slot_number: slot1 });
          await timetableAPI.createSlot({ ...slotData, slot_number: slot2 });
        }
        toast.success(`Practical slots assigned for ${filled.length} batch(es)`);
        setQuickFill({ open: false, day: null, slot: null, type: 'theory', subject_id: '', lecturer_id: '', room: '', batch: '' });
        fetchData();
      } catch (e) {
        toast.error(e.response?.data?.detail || 'Failed to assign practical slot');
      }
    } else {
      // Theory: single assignment
      if (!quickFill.subject_id || !quickFill.lecturer_id) {
        toast.error('Select subject and lecturer');
        return;
      }
      try {
        await timetableAPI.createSlot({
          branch: filterBranch, year: parseInt(filterYear), division: filterDivision,
          day_of_week: quickFill.day, subject_id: quickFill.subject_id, lecturer_id: quickFill.lecturer_id,
          room: quickFill.room || '', batch: null, slot_number: quickFill.slot,
        });
        toast.success(`Assigned to ${DAYS.find(d => d.value === quickFill.day)?.label} Slot ${quickFill.slot}`);
        setQuickFill({ open: false, day: null, slot: null, type: 'theory', subject_id: '', lecturer_id: '', room: '', batch: '' });
        fetchData();
      } catch (e) {
        toast.error(e.response?.data?.detail || 'Failed to assign slot');
      }
    }
  };

  const practicalSubjects = subjects.filter(s => s.subject_type === 'practical');
  const theorySubjects = subjects.filter(s => s.subject_type === 'theory');

  // Get selected subject details
  const selectedSubject = subjects.find(s => s.id === formData.subject_id);
  const isTheory = selectedSubject?.subject_type === 'theory';
  const isPractical = selectedSubject?.subject_type === 'practical';

  // Get available slots based on subject type
  const availableSlots = isPractical ? PRACTICAL_SLOTS : THEORY_SLOTS;

  useEffect(() => {
    fetchData();
  }, [filterBranch, filterYear, filterDivision, filterDate]);

  // Fetch personal timetable for lecturer
  useEffect(() => {
    if (user?.role === 'lecturer' && viewMode === 'personal') {
      fetchPersonalTimetable();
    }
  }, [user, viewMode]);

  const fetchPersonalTimetable = async () => {
    setPersonalLoading(true);
    try {
      const response = await timetableAPI.getLecturerPersonal();
      setPersonalTimetable(response.data);
    } catch (error) {
      console.error('Failed to fetch personal timetable:', error);
      toast.error('Failed to fetch your schedule');
    } finally {
      setPersonalLoading(false);
    }
  };

  // Fetch batch count when class changes
  useEffect(() => {
    const fetchBatchCount = async () => {
      if (filterBranch && filterYear && filterDivision) {
        try {
          const response = await classAPI.getBatchCount({
            branch: filterBranch,
            year: parseInt(filterYear),
            division: filterDivision
          });
          setPracticalBatchCount(response.data.practical_batch_count || 3);
        } catch (error) {
          console.error('Failed to fetch batch count, using default');
          setPracticalBatchCount(3);
        }
      }
    };
    fetchBatchCount();
  }, [filterBranch, filterYear, filterDivision]);

  // Fetch subjects when branch and year change in form
  useEffect(() => {
    if (formData.branch && formData.year) {
      fetchSubjectsForForm();
    }
  }, [formData.branch, formData.year]);

  const fetchData = async () => {
    try {
      const params = {};
      if (filterBranch) params.branch = filterBranch;
      if (filterYear) params.year = parseInt(filterYear);
      if (filterDivision) params.division = filterDivision;
      if (filterDate) params.date = filterDate;

      const [ttRes, subRes, lecRes, roomRes] = await Promise.all([
        timetableAPI.getTimetable(params),
        subjectAPI.getSubjects({ branch: filterBranch, year: filterYear ? parseInt(filterYear) : undefined }),
        userAPI.getUsers({ role: 'lecturer' }),
        infrastructureAPI.getAll({ department: filterBranch || undefined }),
      ]);

      setTimetable(ttRes.data);
      setSubjects(subRes.data);
      setLecturers(lecRes.data);
      setRooms(roomRes.data || []);
    } catch (error) {
      console.error('Failed to fetch data:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchSubjectsForForm = async () => {
    try {
      const response = await subjectAPI.getSubjects({
        branch: formData.branch,
        year: parseInt(formData.year),
      });
      setSubjects(response.data);
    } catch (error) {
      console.error('Failed to fetch subjects:', error);
    }
  };

  const handleSubjectChange = (subjectId) => {
    // Reset slot selection when subject changes
    setFormData({ ...formData, subject_id: subjectId, slot_selection: '' });
  };

  const handleDeleteSlot = async (slotId, subjectId, dayOfWeek, slotNumber, subjectType) => {
    if (!confirm('Are you sure you want to delete this slot?')) return;
    
    try {
      // For practicals, delete both slots
      if (subjectType === 'practical') {
        // Find the paired slot
        const daySlots = timetable.filter(s => s.day_of_week === dayOfWeek && s.subject_id === subjectId);
        for (const slot of daySlots) {
          await timetableAPI.deleteSlot(slot.id);
        }
      } else {
        await timetableAPI.deleteSlot(slotId);
      }
      toast.success('Slot deleted successfully');
      fetchData();
    } catch (error) {
      toast.error('Failed to delete slot');
    }
  };

  const handleLockToggle = async () => {
    try {
      const newLockStatus = !isLocked;
      await timetableAPI.setLockStatus({
        branch: filterBranch,
        year: parseInt(filterYear),
        division: filterDivision,
        is_locked: newLockStatus
      });
      setIsLocked(newLockStatus);
      toast.success(newLockStatus ? 'Timetable locked successfully' : 'Timetable unlocked successfully');
    } catch (error) {
      toast.error('Failed to update lock status');
    }
  };

  const fetchLockStatus = async () => {
    if (filterBranch && filterYear && filterDivision) {
      try {
        const response = await timetableAPI.getLockStatus({
          branch: filterBranch,
          year: parseInt(filterYear),
          division: filterDivision
        });
        setIsLocked(response.data?.is_locked || false);
      } catch (error) {
        setIsLocked(false);
      }
    }
  };

  useEffect(() => {
    fetchLockStatus();
  }, [filterBranch, filterYear, filterDivision]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);

    try {
      const selectedSlotConfig = availableSlots.find(s => s.id === formData.slot_selection);
      
      if (!selectedSlotConfig) {
        toast.error('Please select a valid slot');
        return;
      }

      // For practical subjects, batch is required
      if (isPractical && !formData.batch) {
        toast.error('Please select a batch for practical subject');
        setIsSubmitting(false);
        return;
      }

      // Create slot(s) - one for theory, two for practical
      for (const slotNum of selectedSlotConfig.slots) {
        await timetableAPI.createSlot({
          branch: formData.branch,
          year: parseInt(formData.year),
          division: formData.division,
          day_of_week: parseInt(formData.day_of_week),
          slot_number: slotNum,
          subject_id: formData.subject_id,
          lecturer_id: formData.lecturer_id,
          room_id: formData.room,
          batch: isPractical ? formData.batch : null,
        });
      }

      const batchInfo = isPractical ? ` (Batch ${formData.batch})` : '';
      const slotType = isPractical ? 'Practical (2 hours)' : 'Theory (1 hour)';
      toast.success(`${slotType}${batchInfo} slot added successfully`);
      setIsDialogOpen(false);
      setFormData({
        branch: '',
        year: '',
        division: '',
        day_of_week: '',
        subject_id: '',
        slot_selection: '',
        lecturer_id: '',
        room: '',
        batch: '',
      });
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to add slot');
    } finally {
      setIsSubmitting(false);
    }
  };

  const { departments: dynamicBranches } = useDepartments();

  const availableBranches = user?.role === 'hod' 
    ? dynamicBranches.filter(b => b.value === user.department)
    : dynamicBranches;

  // Group timetable by day
  const timetableByDay = DAYS.reduce((acc, day) => {
    acc[day.value] = timetable
      .filter(slot => slot.day_of_week === day.value)
      .sort((a, b) => a.slot_number - b.slot_number);
    return acc;
  }, {});

  // Check if a slot is part of a practical (spans 2 slots)
  const isPracticalSlot = (daySlots, slotNum) => {
    if (slotNum % 2 === 0) return false; // 2-hour practical blocks always start at odd slots (1, 3, 5)
    const currentSlots = daySlots.filter(s => s.slot_number === slotNum && s.subject_type === 'practical');
    if (currentSlots.length === 0) return false;
    const nextSlots = daySlots.filter(s => s.slot_number === slotNum + 1);
    return nextSlots.some(n => currentSlots.some(c => c.subject_id === n.subject_id));
  };

  // Check if slot should be hidden (second slot of practical)
  const shouldHideSlot = (daySlots, slotNum) => {
    if (slotNum % 2 === 1) return false; // only even slots (2, 4, 6) can be merged into the previous odd slot
    const prevSlots = daySlots.filter(s => s.slot_number === slotNum - 1 && s.subject_type === 'practical');
    if (prevSlots.length === 0) return false;
    const currentSlots = daySlots.filter(s => s.slot_number === slotNum);
    return currentSlots.length > 0 && currentSlots.some(c => prevSlots.some(p => p.subject_id === c.subject_id));
  };

  // Group personal timetable by day for lecturer view
  const personalTimetableByDay = personalTimetable?.slots ? DAYS.reduce((acc, day) => {
    acc[day.value] = personalTimetable.slots
      .filter(slot => slot.day_of_week === day.value)
      .sort((a, b) => a.slot_number - b.slot_number);
    return acc;
  }, {}) : {};

  return (
    <div className="space-y-4 sm:space-y-6 animate-fade-in" data-testid="timetable-page">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
        <div>
          <h1 className="font-heading text-xl sm:text-2xl font-bold text-stone-800">Timetable</h1>
          <p className="text-sm sm:text-base text-stone-500">
            {canManage ? 'View and manage class schedules' : 'View class schedules'}
          </p>
          <div className="flex flex-wrap gap-3 sm:gap-4 mt-2 text-xs sm:text-sm">
            <span className="flex items-center gap-1">
              <BookOpen className="h-3 w-3 sm:h-4 sm:w-4 text-[#A81818]" />
              Theory: 1 hour
            </span>
            <span className="flex items-center gap-1">
              <Beaker className="h-3 w-3 sm:h-4 sm:w-4 text-amber-500" />
              Practical: 2 hours
            </span>
            {(isLocked || personalTimetable?.is_all_locked) && viewMode === 'personal' && (
              <span className="flex items-center gap-1 text-emerald-600">
                <Lock className="h-3 w-3 sm:h-4 sm:w-4" />
                Timetable Locked
              </span>
            )}
          </div>
        </div>

        <div className="flex items-center gap-2">
          {canLock && filterBranch && filterYear && filterDivision && viewMode === 'class' && (
            <Button 
              variant="outline" 
              onClick={handleLockToggle}
              className={isLocked ? 'border-emerald-500 text-emerald-600' : 'border-orange-500 text-orange-600'}
            >
              {isLocked ? <><Unlock className="h-4 w-4 mr-2" />Unlock</> : <><Lock className="h-4 w-4 mr-2" />Lock</>}
            </Button>
          )}
          {canManage && !isLocked && viewMode === 'class' && (
            <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
              <DialogTrigger asChild>
                <Button className="bg-[#A81818] hover:bg-[#8B1414] w-full sm:w-auto" data-testid="add-slot-btn">
                  <Plus className="h-4 w-4 mr-2" />
                  Add Slot
                </Button>
              </DialogTrigger>
              <DialogContent className="max-w-lg">
                <DialogHeader>
                  <DialogTitle className="font-heading">Add Timetable Slot</DialogTitle>
                </DialogHeader>
                <form onSubmit={handleSubmit} className="space-y-4">
                  {/* Class Selection */}
                  <div className="grid grid-cols-3 gap-3">
                    <div>
                      <Label>Branch</Label>
                      <Select
                        value={formData.branch}
                        onValueChange={(value) => setFormData({ ...formData, branch: value, subject_id: '', slot_selection: '' })}
                      >
                        <SelectTrigger data-testid="tt-branch-select"><SelectValue placeholder="Select" /></SelectTrigger>
                        <SelectContent>
                          {availableBranches.map((b) => (
                            <SelectItem key={b.value} value={b.value}>{b.value}</SelectItem>
                          ))}
                        </SelectContent>
                    </Select>
                  </div>
                  <div>
                    <Label>Year</Label>
                    <Select
                      value={formData.year}
                      onValueChange={(value) => setFormData({ ...formData, year: value, subject_id: '', slot_selection: '' })}
                    >
                      <SelectTrigger data-testid="tt-year-select"><SelectValue placeholder="Select" /></SelectTrigger>
                      <SelectContent>
                        {YEARS.map((y) => (
                          <SelectItem key={y.value} value={y.value.toString()}>{y.label}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div>
                    <Label>Division</Label>
                    <Select
                      value={formData.division}
                      onValueChange={(value) => setFormData({ ...formData, division: value })}
                    >
                      <SelectTrigger data-testid="tt-division-select"><SelectValue placeholder="Select" /></SelectTrigger>
                      <SelectContent>
                        {DIVISIONS.map((d) => (
                          <SelectItem key={d} value={d}>Div {d}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                </div>

                {/* Day Selection */}
                <div>
                  <Label>Day</Label>
                  <Select
                    value={formData.day_of_week}
                    onValueChange={(value) => setFormData({ ...formData, day_of_week: value })}
                  >
                    <SelectTrigger data-testid="tt-day-select"><SelectValue placeholder="Select Day" /></SelectTrigger>
                    <SelectContent>
                      {DAYS.map((d) => (
                        <SelectItem key={d.value} value={d.value.toString()}>{d.label}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                {/* Subject Selection - IMPORTANT: Select before slot */}
                <div>
                  <Label>Subject (Select first to determine slot duration)</Label>
                  <Select
                    value={formData.subject_id}
                    onValueChange={handleSubjectChange}
                    disabled={!formData.branch || !formData.year}
                  >
                    <SelectTrigger data-testid="tt-subject-select"><SelectValue placeholder="Select Subject" /></SelectTrigger>
                    <SelectContent>
                      {subjects.map((s) => (
                        <SelectItem key={s.id} value={s.id}>
                          <div className="flex items-center gap-2">
                            {s.subject_type === 'practical' ? (
                              <Beaker className="h-4 w-4 text-amber-500" />
                            ) : (
                              <BookOpen className="h-4 w-4 text-[#A81818]" />
                            )}
                            {s.name}
                            <Badge variant="outline" className={`ml-1 text-xs ${
                              s.subject_type === 'practical' ? 'bg-amber-50 text-amber-700' : 'bg-red-50 text-red-700'
                            }`}>
                              {s.subject_type === 'practical' ? '2 hrs' : '1 hr'}
                            </Badge>
                          </div>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                {/* Slot Selection - Shows appropriate options based on subject type */}
                {formData.subject_id && (
                  <div className="p-3 rounded-lg border bg-stone-50">
                    <div className="flex items-center gap-2 mb-3">
                      <Clock className="h-4 w-4 text-stone-500" />
                      <span className="font-medium text-sm">
                        {isPractical ? 'Select 2-Hour Practical Slot' : 'Select 1-Hour Theory Slot'}
                      </span>
                      <Badge className={isPractical ? 'bg-amber-500' : 'bg-[#A81818]'}>
                        {isPractical ? 'Practical' : 'Theory'}
                      </Badge>
                    </div>
                    <Select
                      value={formData.slot_selection}
                      onValueChange={(value) => setFormData({ ...formData, slot_selection: value })}
                    >
                      <SelectTrigger data-testid="tt-slot-select">
                        <SelectValue placeholder={isPractical ? "Select 2-hour slot" : "Select 1-hour slot"} />
                      </SelectTrigger>
                      <SelectContent>
                        {availableSlots.map((slot) => (
                          <SelectItem key={slot.id} value={slot.id}>
                            <div className="flex items-center gap-2">
                              <span className="font-medium">{slot.label}</span>
                              <span className="text-stone-500">
                                ({formatTime(slot.start)} - {formatTime(slot.end)})
                              </span>
                            </div>
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                )}

                {/* Batch Selection - Only for Practical subjects */}
                {isPractical && (
                  <div className="p-3 bg-amber-50 rounded-lg border border-amber-200">
                    <Label className="text-amber-800 font-medium">Select Batch for Practical</Label>
                    <p className="text-xs text-amber-600 mb-2">
                      This class has {practicalBatchCount} batch{practicalBatchCount > 1 ? 'es' : ''} for practical sessions.
                    </p>
                    <Select
                      value={formData.batch}
                      onValueChange={(value) => setFormData({ ...formData, batch: value })}
                    >
                      <SelectTrigger data-testid="tt-batch-select">
                        <SelectValue placeholder="Select Batch" />
                      </SelectTrigger>
                      <SelectContent>
                        {getAvailableBatches().map((b) => (
                          <SelectItem key={b} value={b}>Batch {b}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                )}

                {/* Lecturer and Room */}
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <Label>Lecturer</Label>
                    <Select
                      value={formData.lecturer_id}
                      onValueChange={(value) => setFormData({ ...formData, lecturer_id: value })}
                    >
                      <SelectTrigger data-testid="tt-lecturer-select"><SelectValue placeholder="Select" /></SelectTrigger>
                      <SelectContent>
                        {lecturers.map((l) => {
                          const depts = [l.department, ...(l.additional_departments || [])].filter(Boolean);
                          return (
                            <SelectItem key={l.id} value={l.id}>
                              {l.name} <span className="text-stone-400 text-xs ml-1">({depts.join(', ')})</span>
                            </SelectItem>
                          );
                        })}
                      </SelectContent>
                    </Select>
                  </div>
                  <div>
                    <Label>Room / Lab</Label>
                    <Select value={formData.room} onValueChange={(v) => setFormData({ ...formData, room: v })}>
                      <SelectTrigger data-testid="tt-room-input">
                        <SelectValue placeholder="Select Room" />
                      </SelectTrigger>
                      <SelectContent>
                        {rooms.map(r => (
                          <SelectItem key={r.id} value={r.name}>{r.name} ({r.room_type})</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                </div>

                <Button
                  type="submit"
                  className="w-full bg-[#A81818] hover:bg-[#8B1414]"
                  disabled={isSubmitting || !formData.subject_id || !formData.slot_selection || !formData.lecturer_id || (isPractical && !formData.batch)}
                  data-testid="tt-submit-btn"
                >
                  {isSubmitting ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Adding...
                    </>
                  ) : (
                    <>Add {isPractical ? `Practical Batch ${formData.batch || '?'} (2 hrs)` : 'Theory (1 hr)'} Slot</>
                  )}
                </Button>
              </form>
            </DialogContent>
          </Dialog>
        )}
        </div>
      </div>

      {/* View Mode Tabs for Lecturers */}
      {user?.role === 'lecturer' && (
        <Tabs value={viewMode} onValueChange={setViewMode} className="w-full">
          <TabsList className="grid w-full grid-cols-2 max-w-md">
            <TabsTrigger value="personal" className="flex items-center gap-2" data-testid="tab-my-schedule">
              <User className="h-4 w-4" />
              My Schedule
            </TabsTrigger>
            <TabsTrigger value="class" className="flex items-center gap-2" data-testid="tab-class-view">
              <Eye className="h-4 w-4" />
              Class View
            </TabsTrigger>
          </TabsList>
        </Tabs>
      )}

      {/* Personal Timetable View for Lecturers */}
      {user?.role === 'lecturer' && viewMode === 'personal' && (
        <>
          {personalLoading ? (
            <div className="flex items-center justify-center py-12">
              <div className="spinner"></div>
            </div>
          ) : personalTimetable?.slots?.length > 0 ? (
            <>
              {/* Classes Taught Summary */}
              <Card className="border-l-4 border-l-[#A81818]">
                <CardContent className="p-4">
                  <div className="flex flex-wrap gap-2 items-center">
                    <span className="text-sm font-medium text-stone-600">Your classes:</span>
                    {personalTimetable.classes_taught?.map((cls, idx) => (
                      <Badge 
                        key={idx} 
                        variant="outline"
                        className={cls.is_locked 
                          ? 'border-emerald-500 bg-emerald-50 text-emerald-700' 
                          : 'border-stone-300'}
                      >
                        {cls.branch} Y{cls.year} {cls.division}
                        {cls.is_locked && <Lock className="h-3 w-3 ml-1" />}
                      </Badge>
                    ))}
                  </div>
                </CardContent>
              </Card>

              {/* Personal Timetable Grid */}
              <Card>
                <CardHeader className="p-3 sm:p-4 lg:p-6">
                  <CardTitle className="flex items-center gap-2 text-base sm:text-lg">
                    <User className="h-4 w-4 sm:h-5 sm:w-5 text-[#A81818]" />
                    <span>My Weekly Schedule</span>
                    {personalTimetable.is_all_locked && (
                      <Badge className="bg-emerald-500 ml-2">
                        <Lock className="h-3 w-3 mr-1" /> Official
                      </Badge>
                    )}
                  </CardTitle>
                </CardHeader>
                <CardContent className="p-0 sm:p-4 lg:p-6 sm:pt-0">
                  <p className="text-xs text-stone-400 text-center px-3 py-2 sm:hidden">
                    ← Swipe to view all slots →
                  </p>
                  <div className="overflow-x-auto">
                    <table className="w-full border-collapse min-w-[700px]">
                      <thead>
                        <tr className="bg-gradient-to-r from-[#A81818]/10 to-[#A81818]/5">
                          <th className="p-2 sm:p-3 text-left font-medium text-stone-600 border text-xs sm:text-sm sticky left-0 bg-stone-50 z-10">Day</th>
                          {LECTURE_TIMINGS.map((t) => (
                            <th key={t.slot} className="p-2 sm:p-3 text-center font-medium text-stone-600 border min-w-[90px] sm:min-w-[120px]">
                              <div className="text-xs sm:text-sm">Slot {t.slot}</div>
                              <div className="text-[10px] sm:text-xs font-normal">{formatTime(t.start)}</div>
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {DAYS.map((day) => {
                          const daySlots = personalTimetableByDay[day.value] || [];
                          return (
                            <tr key={day.value}>
                              <td className="p-2 sm:p-3 font-medium bg-stone-50 border text-xs sm:text-sm sticky left-0 z-10">
                                {day.label.slice(0, 3)}<span className="hidden sm:inline">{day.label.slice(3)}</span>
                              </td>
                              {LECTURE_TIMINGS.map((timing) => {
                                const slot = daySlots.find(s => s.slot_number === timing.slot);
                                const isPracticalType = slot?.subject_type === 'practical';
                                
                                // For practicals, check if this is the second slot
                                const prevSlot = daySlots.find(s => s.slot_number === timing.slot - 1);
                                const isSecondPracticalSlot = prevSlot?.subject_type === 'practical' && 
                                  prevSlot?.subject_id === slot?.subject_id;
                                
                                if (isSecondPracticalSlot) return null;
                                
                                // Check if this is the start of a practical (spans 2 slots)
                                const nextSlot = daySlots.find(s => s.slot_number === timing.slot + 1);
                                const isPracticalStart = isPracticalType && nextSlot?.subject_id === slot?.subject_id;
                                
                                return (
                                  <td 
                                    key={timing.slot}
                                    colSpan={isPracticalStart ? 2 : 1}
                                    className={`p-2 border relative ${
                                      slot 
                                        ? isPracticalType 
                                          ? 'bg-gradient-to-br from-amber-100 to-amber-50 border-l-4 border-l-amber-500'
                                          : 'bg-gradient-to-br from-[#A81818]/20 to-[#A81818]/5 border-l-4 border-l-[#A81818]'
                                        : ''
                                    }`}
                                  >
                                    {slot ? (
                                      <div className="text-center">
                                        <p className="font-semibold text-xs sm:text-sm text-stone-800">{slot.subject_name}</p>
                                        <p className="text-[10px] sm:text-xs text-stone-500">
                                          {slot.branch} Y{slot.year} {slot.division}
                                        </p>
                                        {slot.batch && (
                                          <Badge className="mt-1 text-[10px] bg-amber-500">Batch {slot.batch}</Badge>
                                        )}
                                        {slot.room && <p className="text-[10px] text-stone-400 mt-1">{slot.room}</p>}
                                        <Badge 
                                          variant="outline" 
                                          className={`mt-1 text-[10px] ${isPracticalType ? 'border-amber-400 text-amber-600' : 'border-red-400 text-red-600'}`}
                                        >
                                          {isPracticalType ? '2h' : '1h'}
                                        </Badge>
                                      </div>
                                    ) : (
                                      <div className="text-center text-stone-400 text-xs">-</div>
                                    )}
                                  </td>
                                );
                              })}
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                  
                  {/* Legend */}
                  <div className="flex flex-wrap items-center gap-4 sm:gap-6 mt-3 sm:mt-4 pt-3 sm:pt-4 border-t px-3 sm:px-0">
                    <div className="flex items-center gap-1.5 sm:gap-2">
                      <div className="w-3 h-3 sm:w-4 sm:h-4 rounded bg-gradient-to-br from-[#A81818]/20 to-[#A81818]/5 border-l-2 border-l-[#A81818]"></div>
                      <span className="text-xs sm:text-sm text-stone-600">Your Theory Class</span>
                    </div>
                    <div className="flex items-center gap-1.5 sm:gap-2">
                      <div className="w-3 h-3 sm:w-4 sm:h-4 rounded bg-gradient-to-br from-amber-100 to-amber-50 border-l-2 border-l-amber-500"></div>
                      <span className="text-xs sm:text-sm text-stone-600">Your Practical Class</span>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </>
          ) : (
            <Card>
              <CardContent className="py-12">
                <div className="text-center text-stone-500">
                  <User className="h-12 w-12 mx-auto mb-3 opacity-50" />
                  <p className="text-sm sm:text-base">No classes assigned to you yet</p>
                  <p className="text-xs text-stone-400 mt-2">Contact HOD to assign timetable slots</p>
                </div>
              </CardContent>
            </Card>
          )}
        </>
      )}

      {/* Class View (For Lecturers) or Default View (For Others) */}
      {(user?.role !== 'lecturer' || viewMode === 'class') && (
        <>
          {/* Filters */}
          <Card>
            <CardContent className="p-3 sm:p-4">
              <div className="flex flex-col gap-3 sm:grid sm:grid-cols-4 sm:gap-4">
                <Select value={filterBranch} onValueChange={setFilterBranch}>
                  <SelectTrigger data-testid="filter-branch" className="text-sm">
                    <SelectValue placeholder="Select Branch" />
                  </SelectTrigger>
                  <SelectContent>
                    {availableBranches.map((b) => (
                      <SelectItem key={b.value} value={b.value}>{b.label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <Select value={filterYear} onValueChange={setFilterYear}>
                  <SelectTrigger data-testid="filter-year" className="text-sm">
                    <SelectValue placeholder="Select Year" />
                  </SelectTrigger>
                  <SelectContent>
                    {YEARS.map((y) => (
                      <SelectItem key={y.value} value={y.value.toString()}>{y.label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <Select value={filterDivision} onValueChange={setFilterDivision}>
                  <SelectTrigger data-testid="filter-division" className="text-sm">
                    <SelectValue placeholder="Select Division" />
                  </SelectTrigger>
                  <SelectContent>
                    {DIVISIONS.map((d) => (
                      <SelectItem key={d} value={d}>Division {d}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <div>
                  <Input
                    type="date"
                    value={filterDate}
                    onChange={(e) => setFilterDate(e.target.value)}
                    className="text-sm"
                    data-testid="filter-date"
                  />
                  <p className="text-[10px] text-stone-400 mt-1">Check adjustments for date</p>
                </div>
              </div>
            </CardContent>
          </Card>

      {/* Timetable Grid */}
      {loading ? (
        <div className="flex items-center justify-center py-12">
          <div className="spinner"></div>
        </div>
      ) : filterBranch && filterYear && filterDivision ? (
        <Card>
          <CardHeader className="p-3 sm:p-4 lg:p-6">
            <CardTitle className="flex items-center gap-2 text-base sm:text-lg">
              <Calendar className="h-4 w-4 sm:h-5 sm:w-5 text-[#A81818]" />
              <span className="truncate">{filterBranch} - Year {filterYear} - Div {filterDivision}</span>
            </CardTitle>
          </CardHeader>
          <CardContent className="p-0 sm:p-4 lg:p-6 sm:pt-0">
            {/* Mobile: Swipe hint */}
            <p className="text-xs text-stone-400 text-center px-3 py-2 sm:hidden">
              ← Swipe to view all slots →
            </p>
            <div className="overflow-x-auto">
              <table className="w-full border-collapse min-w-[700px]">
                <thead>
                  <tr className="bg-stone-100">
                    <th className="p-2 sm:p-3 text-left font-medium text-stone-600 border text-xs sm:text-sm sticky left-0 bg-stone-100 z-10">Day</th>
                    {LECTURE_TIMINGS.map((t) => (
                      <th key={t.slot} className="p-2 sm:p-3 text-center font-medium text-stone-600 border min-w-[90px] sm:min-w-[120px]">
                        <div className="text-xs sm:text-sm">Slot {t.slot}</div>
                        <div className="text-[10px] sm:text-xs font-normal">{formatTime(t.start)}</div>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {DAYS.map((day) => {
                    const daySlots = timetableByDay[day.value] || [];
                    return (
                      <tr key={day.value}>
                        <td className="p-2 sm:p-3 font-medium bg-stone-50 border text-xs sm:text-sm sticky left-0 z-10">{day.label.slice(0, 3)}<span className="hidden sm:inline">{day.label.slice(3)}</span></td>
                        {LECTURE_TIMINGS.map((timing) => {
                          // Get all slots for this timing (for practical slots, there may be multiple batches)
                          const slotsForTiming = daySlots.filter(s => s.slot_number === timing.slot);
                          const slot = slotsForTiming[0]; // First slot (or theory slot)
                          const isPracticalStart = isPracticalSlot(daySlots, timing.slot);
                          const isHidden = shouldHideSlot(daySlots, timing.slot);
                          
                          // For practical slots, group by batch
                          const practicalBatches = slotsForTiming.filter(s => s.subject_type === 'practical' && s.batch);
                          const hasPracticalBatches = practicalBatches.length > 0;
                          
                          if (isHidden) {
                            return null;
                          }
                          
                          // Render practical slot with batch divisions
                          if (hasPracticalBatches || (slot && slot.subject_type === 'practical')) {
                            const availableBatches = getAvailableBatches();
                            const batchSlotMap = {};
                            practicalBatches.forEach(ps => {
                              batchSlotMap[ps.batch] = ps;
                            });
                            
                            return (
                              <td 
                                key={timing.slot} 
                                className="p-0 border relative"
                                colSpan={isPracticalStart ? 2 : 1}
                              >
                                <div className="flex flex-col divide-y divide-amber-200 bg-amber-50/50">
                                  {availableBatches.map((batch) => {
                                    const batchSlot = batchSlotMap[batch];
                                    const isAdjusted = batchSlot?.is_adjusted;
                                    
                                    return (
                                      <div 
                                        key={batch}
                                        className={`p-1 sm:p-1.5 group relative ${
                                          batchSlot 
                                            ? isAdjusted 
                                              ? 'bg-gradient-to-r from-orange-100 to-red-100 border-l-2 border-orange-500' 
                                              : 'bg-amber-50 border-l-2 border-amber-400'
                                            : 'bg-stone-50/50 border-l-2 border-stone-200'
                                        }`}
                                      >
                                        {batchSlot ? (
                                          <div className="flex items-start justify-between gap-1">
                                            <div className="flex-1 min-w-0">
                                              <div className="flex items-center gap-1">
                                                <span className={`shrink-0 px-1 py-0.5 text-[8px] font-bold rounded ${
                                                  isAdjusted ? 'bg-orange-500 text-white' : 'bg-amber-500 text-white'
                                                }`}>
                                                  B{batch}
                                                </span>
                                                {isAdjusted && (
                                                  <span className="text-[8px] text-orange-600 font-medium flex items-center gap-0.5">
                                                    <ArrowRightLeft className="h-2 w-2" />
                                                    Adj
                                                  </span>
                                                )}
                                              </div>
                                              <p className="text-[9px] sm:text-[10px] font-medium text-stone-800 truncate mt-0.5">
                                                {batchSlot.subject_name}
                                              </p>
                                              {isAdjusted ? (
                                                <div className="text-[8px]">
                                                  <p className="text-orange-700 font-medium truncate">→ {batchSlot.substitute_lecturer_name}</p>
                                                  <p className="text-stone-400 line-through truncate">{batchSlot.original_lecturer_name}</p>
                                                </div>
                                              ) : (
                                                <p className="text-[8px] sm:text-[9px] text-stone-500 truncate">
                                                  {batchSlot.lecturer_name}
                                                  {batchSlot.lecturer_department && batchSlot.lecturer_department !== batchSlot.branch && (
                                                    <span className="text-purple-500 ml-0.5">({batchSlot.lecturer_department})</span>
                                                  )}
                                                </p>
                                              )}
                                              {batchSlot.room && <p className="text-[8px] text-stone-400 truncate">{batchSlot.room}</p>}
                                            </div>
                                            {/* Delete button for this batch */}
                                            {canManage && !isLocked && !isAdjusted && (
                                              <Button
                                                variant="ghost"
                                                size="sm"
                                                onClick={() => handleDeleteSlot(batchSlot.id, batchSlot.subject_id, day.value, timing.slot, 'practical')}
                                                className="h-5 w-5 p-0 opacity-0 group-hover:opacity-100 hover:bg-red-100 text-red-600 shrink-0"
                                              >
                                                <Trash2 className="h-2.5 w-2.5" />
                                              </Button>
                                            )}
                                          </div>
                                        ) : (
                                          <div className="text-center py-1">
                                            <span className="px-1 py-0.5 bg-stone-200 text-stone-500 text-[8px] font-bold rounded">B{batch}</span>
                                            <p className="text-[8px] text-stone-400 mt-0.5">Not assigned</p>
                                          </div>
                                        )}
                                      </div>
                                    );
                                  })}
                                </div>
                                {/* 2h label */}
                                <div className="absolute bottom-0.5 right-0.5 sm:bottom-1 sm:right-1">
                                  <span className="bg-amber-100 text-amber-700 text-[8px] px-1 rounded">2h</span>
                                </div>
                              </td>
                            );
                          }
                          
                          // Render theory slot (existing logic)
                          const isAdjusted = slot?.is_adjusted;
                          let bgClass = '';
                          if (slot) {
                            if (isAdjusted) {
                              bgClass = 'bg-gradient-to-br from-orange-100 to-red-100 border-2 border-orange-400';
                            } else {
                              bgClass = 'bg-red-50/30';
                            }
                          }
                          
                          return (
                            <td 
                              key={timing.slot} 
                              className={`p-1.5 sm:p-2 border relative group ${bgClass}`}
                            >
                              {slot ? (
                                <div className="text-center">
                                  {/* Adjusted Badge */}
                                  {isAdjusted && (
                                    <div className="absolute top-0.5 left-0.5 sm:top-1 sm:left-1">
                                      <span className="inline-flex items-center gap-0.5 px-1 py-0.5 rounded bg-orange-500 text-white text-[8px] sm:text-[10px] font-medium">
                                        <ArrowRightLeft className="h-2 w-2 sm:h-2.5 sm:w-2.5" />
                                        Adjusted
                                      </span>
                                    </div>
                                  )}
                                  
                                  <p className={`font-medium text-[10px] sm:text-sm truncate ${isAdjusted ? 'text-orange-900 mt-4 sm:mt-5' : 'text-stone-800'}`}>
                                    {slot.subject_name}
                                  </p>
                                  
                                  {/* Show substitute lecturer info for adjusted slots */}
                                  {isAdjusted ? (
                                    <div className="space-y-0.5">
                                      <p className="text-[10px] sm:text-xs text-orange-700 font-medium truncate">
                                        → {slot.substitute_lecturer_name}
                                      </p>
                                      <p className="text-[8px] sm:text-[10px] text-stone-400 line-through truncate">
                                        {slot.original_lecturer_name}
                                      </p>
                                    </div>
                                  ) : (
                                    <p className="text-[10px] sm:text-xs text-stone-500 truncate">
                                      {slot.lecturer_name}
                                      {slot.lecturer_department && slot.lecturer_department !== slot.branch && (
                                        <span className="text-purple-500 ml-0.5">({slot.lecturer_department})</span>
                                      )}
                                    </p>
                                  )}
                                  
                                  <span className={`inline-block mt-0.5 sm:mt-1 px-1.5 sm:px-2 py-0.5 rounded text-[10px] sm:text-xs ${
                                    isAdjusted ? 'bg-orange-200 text-orange-800' : 'bg-red-100 text-red-700'
                                  }`}>
                                    1h
                                  </span>
                                  {slot.room && <p className="text-[10px] sm:text-xs text-stone-400 mt-0.5 sm:mt-1 truncate">{slot.room}</p>}
                                  
                                  {/* Delete button - shown on hover for Super Admin/HOD when not locked */}
                                  {canManage && !isLocked && !isAdjusted && (
                                    <div className="absolute top-1 right-1 opacity-0 group-hover:opacity-100 transition-opacity">
                                      <Button
                                        variant="ghost"
                                        size="sm"
                                        onClick={() => handleDeleteSlot(slot.id, slot.subject_id, day.value, timing.slot, slot.subject_type)}
                                        className="h-6 w-6 p-0 bg-white/80 hover:bg-red-100 text-red-600"
                                      >
                                        <Trash2 className="h-3 w-3" />
                                      </Button>
                                    </div>
                                  )}
                                </div>
                              ) : canManage && !isLocked && filterBranch && filterYear && filterDivision ? (
                                <Popover open={quickFill.open && quickFill.day === day.value && quickFill.slot === timing.slot} onOpenChange={(open) => {
                                  if (open) {
                                    const pf = initPracticalFill();
                                    setQuickFill({ open: true, day: day.value, slot: timing.slot, type: 'theory', subject_id: '', lecturer_id: '', room: '', batch: '' });
                                    setPracticalFill(pf);
                                  } else {
                                    setQuickFill(prev => ({ ...prev, open: false }));
                                  }
                                }}>
                                  <PopoverTrigger asChild>
                                    <button className="w-full h-full min-h-[40px] flex items-center justify-center text-stone-300 hover:bg-emerald-50 hover:text-emerald-500 transition-colors rounded cursor-pointer" data-testid={`empty-cell-${day.value}-${timing.slot}`}>
                                      <Plus className="h-4 w-4" />
                                    </button>
                                  </PopoverTrigger>
                                  <PopoverContent className={`p-3 ${quickFill.type === 'practical' ? 'w-80' : 'w-64'}`} side="bottom" align="start">
                                    <div className="space-y-2">
                                      <div className="flex items-center justify-between">
                                        <p className="text-xs font-semibold text-stone-600">{DAYS.find(d => d.value === day.value)?.label} - Slot {timing.slot}</p>
                                        {/* Theory / Practical toggle */}
                                        <div className="flex bg-stone-100 rounded p-0.5 text-[10px]">
                                          <button className={`px-2 py-0.5 rounded ${quickFill.type === 'theory' ? 'bg-white shadow text-stone-800 font-medium' : 'text-stone-500'}`}
                                            onClick={() => setQuickFill(prev => ({ ...prev, type: 'theory' }))} data-testid="qf-type-theory">Theory</button>
                                          <button className={`px-2 py-0.5 rounded ${quickFill.type === 'practical' ? 'bg-amber-100 shadow text-amber-800 font-medium' : 'text-stone-500'}`}
                                            onClick={() => setQuickFill(prev => ({ ...prev, type: 'practical' }))} data-testid="qf-type-practical">Practical</button>
                                        </div>
                                      </div>

                                      {quickFill.type === 'theory' ? (
                                        <>
                                          <select className="w-full border rounded px-2 py-1.5 text-xs" value={quickFill.subject_id} onChange={(e) => setQuickFill(prev => ({ ...prev, subject_id: e.target.value }))} data-testid="qf-subject">
                                            <option value="">Select Subject</option>
                                            {theorySubjects.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
                                          </select>
                                          <select className="w-full border rounded px-2 py-1.5 text-xs" value={quickFill.lecturer_id} onChange={(e) => setQuickFill(prev => ({ ...prev, lecturer_id: e.target.value }))} data-testid="qf-lecturer">
                                            <option value="">Select Lecturer</option>
                                            {lecturers.map(l => <option key={l.id} value={l.id}>{l.name}</option>)}
                                          </select>
                                          <select className="w-full border rounded px-2 py-1.5 text-xs" value={quickFill.room} onChange={(e) => setQuickFill(prev => ({ ...prev, room: e.target.value }))} data-testid="qf-room">
                                            <option value="">Room / Lab</option>
                                            {rooms.map(r => <option key={r.id} value={r.name}>{r.name} ({r.room_type})</option>)}
                                          </select>
                                        </>
                                      ) : (
                                        <>
                                          <p className="text-[10px] text-amber-600 font-medium">Assign each batch (spans 2 slots: {timing.slot}-{timing.slot + 1})</p>
                                          <div className="space-y-2 max-h-48 overflow-y-auto">
                                            {practicalFill.map((pf, idx) => (
                                              <div key={pf.batch} className="p-2 bg-amber-50 rounded border border-amber-200">
                                                <p className="text-[10px] font-bold text-amber-700 mb-1">Batch {pf.batch}</p>
                                                <select className="w-full border rounded px-2 py-1 text-xs mb-1" value={pf.subject_id}
                                                  onChange={(e) => setPracticalFill(prev => prev.map((p, i) => i === idx ? { ...p, subject_id: e.target.value } : p))}
                                                  data-testid={`qf-prac-subject-${pf.batch}`}>
                                                  <option value="">Subject</option>
                                                  {practicalSubjects.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
                                                </select>
                                                <select className="w-full border rounded px-2 py-1 text-xs mb-1" value={pf.lecturer_id}
                                                  onChange={(e) => setPracticalFill(prev => prev.map((p, i) => i === idx ? { ...p, lecturer_id: e.target.value } : p))}
                                                  data-testid={`qf-prac-lecturer-${pf.batch}`}>
                                                  <option value="">Lecturer</option>
                                                  {lecturers.map(l => <option key={l.id} value={l.id}>{l.name}</option>)}
                                                </select>
                                                <select className="w-full border rounded px-2 py-1 text-xs" value={pf.room}
                                                  onChange={(e) => setPracticalFill(prev => prev.map((p, i) => i === idx ? { ...p, room: e.target.value } : p))}
                                                  data-testid={`qf-prac-room-${pf.batch}`}>
                                                  <option value="">Lab / Room</option>
                                                  {rooms.filter(r => r.room_type === 'laboratory' || r.room_type === 'workshop').length > 0
                                                    ? rooms.filter(r => r.room_type === 'laboratory' || r.room_type === 'workshop').map(r => <option key={r.id} value={r.name}>{r.name}</option>)
                                                    : rooms.map(r => <option key={r.id} value={r.name}>{r.name} ({r.room_type})</option>)
                                                  }
                                                </select>
                                              </div>
                                            ))}
                                          </div>
                                        </>
                                      )}
                                      
                                      <div className="flex gap-2 pt-1">
                                        <Button size="sm" className="flex-1 bg-emerald-600 hover:bg-emerald-700 text-xs h-7" onClick={handleQuickFill} data-testid="qf-assign-btn">
                                          <Check className="h-3 w-3 mr-1" /> Assign
                                        </Button>
                                        <Button size="sm" variant="outline" className="text-xs h-7" onClick={() => setQuickFill(prev => ({ ...prev, open: false }))} data-testid="qf-cancel-btn">
                                          <X className="h-3 w-3" />
                                        </Button>
                                      </div>
                                    </div>
                                  </PopoverContent>
                                </Popover>
                              ) : (
                                <div className="text-center text-stone-400 text-xs sm:text-sm">-</div>
                              )}
                            </td>
                          );
                        })}
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            
            {/* Legend */}
            <div className="flex flex-wrap items-center gap-4 sm:gap-6 mt-3 sm:mt-4 pt-3 sm:pt-4 border-t px-3 sm:px-0">
              <div className="flex items-center gap-1.5 sm:gap-2">
                <div className="w-3 h-3 sm:w-4 sm:h-4 rounded bg-red-50 border border-red-200"></div>
                <span className="text-xs sm:text-sm text-stone-600">Theory</span>
              </div>
              <div className="flex items-center gap-1.5 sm:gap-2">
                <div className="w-3 h-3 sm:w-4 sm:h-4 rounded bg-amber-50 border border-amber-200"></div>
                <span className="text-xs sm:text-sm text-stone-600">Practical</span>
              </div>
              <div className="flex items-center gap-1.5 sm:gap-2">
                <div className="w-3 h-3 sm:w-4 sm:h-4 rounded bg-gradient-to-br from-orange-100 to-red-100 border-2 border-orange-400"></div>
                <span className="text-xs sm:text-sm text-orange-600 font-medium">Adjusted (Substitute)</span>
              </div>
            </div>
          </CardContent>
        </Card>
      ) : (
        <Card>
          <CardContent className="py-12">
            <div className="text-center text-stone-500">
              <Calendar className="h-12 w-12 mx-auto mb-3 opacity-50" />
              <p className="text-sm sm:text-base">Select branch, year and division to view timetable</p>
            </div>
          </CardContent>
        </Card>
      )}
        </>
      )}
    </div>
  );
}
