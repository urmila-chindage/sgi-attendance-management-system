import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { timetableAPI, lecturerAPI, mentorMeetingAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Checkbox } from '../components/ui/checkbox';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '../components/ui/dialog';
import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from '../components/ui/tabs';
import { DAYS, LECTURE_TIMINGS, formatTime } from '../lib/utils';
import { 
  Calendar,
  Clock,
  BookOpen,
  Users,
  UserCheck,
  GraduationCap,
  Plus,
  Loader2,
  CalendarDays,
  ClipboardList,
  ClipboardCheck,
  Trash2,
  Crown,
  Layers
} from 'lucide-react';

export default function LecturerDashboard() {
  const { user } = useAuth();
  const [timetable, setTimetable] = useState([]);
  const [dashboardInfo, setDashboardInfo] = useState(null);
  const [meetings, setMeetings] = useState([]);
  const [markedMap, setMarkedMap] = useState({});
  const [loading, setLoading] = useState(true);
  const [meetingDialogOpen, setMeetingDialogOpen] = useState(false);
  const [selectedBatch, setSelectedBatch] = useState(null);
  const [submittingMeeting, setSubmittingMeeting] = useState(false);
  const [meetingForm, setMeetingForm] = useState({
    title: '',
    description: '',
    meeting_date: new Date().toISOString().split('T')[0],
    duration_minutes: 30,
    attendee_ids: [],
    notes: '',
  });

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [timetableRes, dashboardRes, meetingsRes, todayRes] = await Promise.all([
        timetableAPI.getTimetable(),
        lecturerAPI.getDashboardInfo(),
        mentorMeetingAPI.getAll(),
        lecturerAPI.getTodaySchedule().catch(() => ({ data: { today_schedule: [] } })),
      ]);
      setTimetable(timetableRes.data);
      setDashboardInfo(dashboardRes.data);
      setMeetings(meetingsRes.data);
      const mm = {};
      (todayRes.data.today_schedule || []).forEach((s) => {
        (s.merged_slots || [s.slot_number]).forEach((n) => {
          mm[`${n}-${s.subject_id}-${s.batch || ''}`] = !!s.attendance_marked;
        });
      });
      setMarkedMap(mm);
    } catch (error) {
      console.error('Failed to fetch data:', error);
    } finally {
      setLoading(false);
    }
  };

  const openMeetingDialog = (batch) => {
    setSelectedBatch(batch);
    setMeetingForm({
      title: '',
      description: '',
      meeting_date: new Date().toISOString().split('T')[0],
      duration_minutes: 30,
      attendee_ids: [],
      notes: '',
    });
    setMeetingDialogOpen(true);
  };

  const handleCreateMeeting = async () => {
    if (!meetingForm.title) {
      toast.error('Please enter a meeting title');
      return;
    }

    setSubmittingMeeting(true);
    try {
      await mentorMeetingAPI.create({
        batch_id: selectedBatch.id,
        ...meetingForm,
      });
      toast.success('Meeting recorded successfully');
      setMeetingDialogOpen(false);
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to record meeting');
    } finally {
      setSubmittingMeeting(false);
    }
  };

  const handleDeleteMeeting = async (meetingId) => {
    if (!window.confirm('Are you sure you want to delete this meeting record?')) return;
    
    try {
      await mentorMeetingAPI.delete(meetingId);
      toast.success('Meeting deleted');
      setMeetings(meetings.filter(m => m.id !== meetingId));
    } catch (error) {
      toast.error('Failed to delete meeting');
    }
  };

  const toggleAttendee = (studentId) => {
    setMeetingForm(prev => ({
      ...prev,
      attendee_ids: prev.attendee_ids.includes(studentId)
        ? prev.attendee_ids.filter(id => id !== studentId)
        : [...prev.attendee_ids, studentId]
    }));
  };

  const selectAllAttendees = () => {
    if (selectedBatch) {
      setMeetingForm(prev => ({
        ...prev,
        attendee_ids: selectedBatch.students.map(s => s.id)
      }));
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="spinner"></div>
      </div>
    );
  }

  // Get today's day
  const today = new Date().getDay();
  const todayIndex = today === 0 ? 6 : today - 1;

  // Today's classes - merge consecutive practical slots (1+2, 3+4, 5+6)
  const todayRaw = timetable
    .filter(slot => slot.day_of_week === todayIndex)
    .sort((a, b) => a.slot_number - b.slot_number);
  
  const todayClasses = [];
  const skipSlots = new Set();
  for (let i = 0; i < todayRaw.length; i++) {
    const slot = todayRaw[i];
    if (skipSlots.has(`${slot.slot_number}-${slot.batch || ''}`)) continue;
    
    if (slot.subject_type === 'practical') {
      const pairSlotNum = slot.slot_number + 1;
      const pair = todayRaw.find(
        s => s.slot_number === pairSlotNum &&
             s.subject_id === slot.subject_id &&
             (s.batch || '') === (slot.batch || '') &&
             s.branch === slot.branch &&
             s.year === slot.year &&
             s.division === slot.division
      );
      if (pair) {
        todayClasses.push({
          ...slot,
          merged_slots: [slot.slot_number, pair.slot_number],
          is_merged: true,
          end_slot_number: pair.slot_number
        });
        skipSlots.add(`${pair.slot_number}-${pair.batch || ''}`);
        continue;
      }
    }
    todayClasses.push({ ...slot, merged_slots: [slot.slot_number], is_merged: false });
  }

  // All unique classes taught
  const uniqueClasses = [...new Set(timetable.map(t => `${t.branch} Y${t.year} ${t.division}`))];

  const { mentor_batches = [], coordinator_classes = [], is_mentor, is_coordinator } = dashboardInfo || {};

  return (
    <div className="space-y-5 sm:space-y-8 animate-fade-in" data-testid="lecturer-dashboard">
      {/* Welcome Section */}
      <div className="bg-gradient-to-r from-blue-500 to-blue-600 rounded-xl sm:rounded-2xl p-4 sm:p-6 lg:p-8 text-white">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3 sm:gap-4">
          <div>
            <h1 className="font-heading text-xl sm:text-2xl lg:text-3xl font-bold mb-1 sm:mb-2">
              Welcome, {user?.name}
            </h1>
            <p className="text-white/80 text-sm sm:text-base">
              {user?.department} Department | {todayClasses.length} classes today
            </p>
            <div className="flex flex-wrap gap-1.5 sm:gap-2 mt-2 sm:mt-3">
              {is_coordinator && (
                <span className="inline-flex items-center gap-1 px-2 sm:px-3 py-0.5 sm:py-1 bg-amber-500/90 rounded-full text-xs sm:text-sm font-medium">
                  <Crown className="h-3 w-3 sm:h-4 sm:w-4" />
                  Coordinator
                </span>
              )}
              {is_mentor && (
                <span className="inline-flex items-center gap-1 px-2 sm:px-3 py-0.5 sm:py-1 bg-emerald-500/90 rounded-full text-xs sm:text-sm font-medium">
                  <UserCheck className="h-3 w-3 sm:h-4 sm:w-4" />
                  Mentor
                </span>
              )}
            </div>
          </div>
          <div className="flex items-center gap-2 bg-white/10 rounded-lg px-3 py-1.5 sm:px-4 sm:py-2 text-xs sm:text-sm w-fit">
            <Calendar className="h-4 w-4 sm:h-5 sm:w-5" />
            <span className="hidden sm:inline">{new Date().toLocaleDateString('en-IN', { 
              weekday: 'long', 
              year: 'numeric', 
              month: 'long', 
              day: 'numeric' 
            })}</span>
            <span className="sm:hidden">{new Date().toLocaleDateString('en-IN', { 
              month: 'short', 
              day: 'numeric' 
            })}</span>
          </div>
        </div>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 sm:gap-4">
        <Card className="stat-card">
          <CardContent className="p-3 sm:p-4 lg:p-6">
            <div className="flex items-center justify-between gap-2">
              <div className="min-w-0">
                <p className="text-xs sm:text-sm text-stone-500 mb-0.5 sm:mb-1 truncate">Today's Classes</p>
                <p className="text-xl sm:text-2xl lg:text-3xl font-bold text-stone-800">{todayClasses.length}</p>
              </div>
              <div className="p-2 sm:p-3 rounded-lg sm:rounded-xl bg-blue-50 flex-shrink-0">
                <Clock className="h-4 w-4 sm:h-5 sm:w-5 lg:h-6 lg:w-6 text-blue-600" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="stat-card">
          <CardContent className="p-3 sm:p-4 lg:p-6">
            <div className="flex items-center justify-between gap-2">
              <div className="min-w-0">
                <p className="text-xs sm:text-sm text-stone-500 mb-0.5 sm:mb-1 truncate">Total Classes</p>
                <p className="text-xl sm:text-2xl lg:text-3xl font-bold text-stone-800">{uniqueClasses.length}</p>
              </div>
              <div className="p-2 sm:p-3 rounded-lg sm:rounded-xl bg-emerald-50 flex-shrink-0">
                <BookOpen className="h-4 w-4 sm:h-5 sm:w-5 lg:h-6 lg:w-6 text-emerald-600" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="stat-card">
          <CardContent className="p-3 sm:p-4 lg:p-6">
            <div className="flex items-center justify-between gap-2">
              <div className="min-w-0">
                <p className="text-xs sm:text-sm text-stone-500 mb-0.5 sm:mb-1 truncate">Mentor Batches</p>
                <p className="text-xl sm:text-2xl lg:text-3xl font-bold text-stone-800">{mentor_batches.length}</p>
              </div>
              <div className="p-2 sm:p-3 rounded-lg sm:rounded-xl bg-purple-50 flex-shrink-0">
                <UserCheck className="h-4 w-4 sm:h-5 sm:w-5 lg:h-6 lg:w-6 text-purple-600" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="stat-card">
          <CardContent className="p-3 sm:p-4 lg:p-6">
            <div className="flex items-center justify-between gap-2">
              <div className="min-w-0">
                <p className="text-xs sm:text-sm text-stone-500 mb-0.5 sm:mb-1 truncate">Coordinator Of</p>
                <p className="text-xl sm:text-2xl lg:text-3xl font-bold text-stone-800">{coordinator_classes.length}</p>
              </div>
              <div className="p-2 sm:p-3 rounded-lg sm:rounded-xl bg-amber-50 flex-shrink-0">
                <Crown className="h-4 w-4 sm:h-5 sm:w-5 lg:h-6 lg:w-6 text-amber-600" />
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Coordinator Classes Section */}
      {is_coordinator && coordinator_classes.length > 0 && (
        <Card className="border-t-4 border-t-amber-500">
          <CardHeader>
            <CardTitle className="font-heading text-lg flex items-center gap-2 text-amber-700">
              <Crown className="h-5 w-5" />
              Class Coordinator Responsibilities
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {coordinator_classes.map((cls) => (
                <div key={cls.id} className="p-4 bg-amber-50 rounded-lg border border-amber-200">
                  <h4 className="font-semibold text-amber-800">
                    {cls.branch} - Year {cls.year} - Division {cls.division}
                  </h4>
                  <div className="flex items-center gap-4 mt-2 text-sm text-amber-700">
                    <span className="flex items-center gap-1">
                      <Users className="h-4 w-4" />
                      {cls.student_count} students
                    </span>
                    <span className="flex items-center gap-1">
                      <BookOpen className="h-4 w-4" />
                      {cls.subject_count} subjects
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Mentor Batches Section */}
      {is_mentor && mentor_batches.length > 0 && (
        <Card className="border-t-4 border-t-emerald-500">
          <CardHeader>
            <CardTitle className="font-heading text-lg flex items-center gap-2 text-emerald-700">
              <UserCheck className="h-5 w-5" />
              Mentor Batches
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {mentor_batches.map((batch) => (
                <div key={batch.id} className="p-4 bg-emerald-50 rounded-lg border border-emerald-200">
                  <div className="flex items-start justify-between">
                    <div>
                      <h4 className="font-semibold text-emerald-800">{batch.name}</h4>
                      <p className="text-sm text-emerald-600">
                        {batch.branch} - Year {batch.year} - Division {batch.division}
                      </p>
                    </div>
                    <Dialog>
                      <DialogTrigger asChild>
                        <Button 
                          size="sm" 
                          className="bg-emerald-600 hover:bg-emerald-700"
                          onClick={() => openMeetingDialog(batch)}
                        >
                          <Plus className="h-4 w-4 mr-1" />
                          Meeting
                        </Button>
                      </DialogTrigger>
                    </Dialog>
                  </div>
                  <div className="flex items-center gap-4 mt-3 text-sm">
                    <span className="flex items-center gap-1 text-emerald-700">
                      <GraduationCap className="h-4 w-4" />
                      {batch.student_count} mentees
                    </span>
                    <span className="flex items-center gap-1 text-emerald-700">
                      <CalendarDays className="h-4 w-4" />
                      {batch.meetings_count} meetings
                    </span>
                  </div>
                  {batch.students?.slice(0, 3).map((student) => (
                    <div key={student.id} className="text-xs text-emerald-600 mt-1">
                      • {student.name} ({student.enrollment_no})
                    </div>
                  ))}
                  {batch.students?.length > 3 && (
                    <p className="text-xs text-emerald-500 mt-1">
                      +{batch.students.length - 3} more students
                    </p>
                  )}
                </div>
              ))}
            </div>

            {/* Meeting Recording Dialog */}
            <Dialog open={meetingDialogOpen} onOpenChange={setMeetingDialogOpen}>
              <DialogContent className="max-w-lg max-h-[90vh] overflow-y-auto">
                <DialogHeader>
                  <DialogTitle className="font-heading">
                    Record Meeting - {selectedBatch?.name}
                  </DialogTitle>
                </DialogHeader>
                <div className="space-y-4">
                  <div>
                    <Label>Meeting Title *</Label>
                    <Input
                      placeholder="e.g., Weekly Progress Review"
                      value={meetingForm.title}
                      onChange={(e) => setMeetingForm({ ...meetingForm, title: e.target.value })}
                    />
                  </div>
                  <div>
                    <Label>Description</Label>
                    <Textarea
                      placeholder="Brief description of the meeting"
                      value={meetingForm.description}
                      onChange={(e) => setMeetingForm({ ...meetingForm, description: e.target.value })}
                      rows={2}
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <Label>Meeting Date</Label>
                      <Input
                        type="date"
                        value={meetingForm.meeting_date}
                        onChange={(e) => setMeetingForm({ ...meetingForm, meeting_date: e.target.value })}
                      />
                    </div>
                    <div>
                      <Label>Duration (minutes)</Label>
                      <Input
                        type="number"
                        min="5"
                        max="180"
                        value={meetingForm.duration_minutes}
                        onChange={(e) => setMeetingForm({ ...meetingForm, duration_minutes: parseInt(e.target.value) || 30 })}
                      />
                    </div>
                  </div>
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <Label>Attendees ({meetingForm.attendee_ids.length}/{selectedBatch?.students?.length || 0})</Label>
                      <Button type="button" variant="outline" size="sm" onClick={selectAllAttendees}>
                        Select All
                      </Button>
                    </div>
                    <div className="max-h-40 overflow-y-auto border border-stone-200 rounded-lg p-2 space-y-1">
                      {selectedBatch?.students?.map((student) => (
                        <div
                          key={student.id}
                          className={`flex items-center gap-3 p-2 rounded-lg cursor-pointer transition-colors ${
                            meetingForm.attendee_ids.includes(student.id)
                              ? 'bg-emerald-100 border border-emerald-300'
                              : 'hover:bg-stone-50 border border-transparent'
                          }`}
                          onClick={() => toggleAttendee(student.id)}
                        >
                          <Checkbox checked={meetingForm.attendee_ids.includes(student.id)} />
                          <span className="text-sm">{student.name}</span>
                          <span className="text-xs text-stone-500">({student.enrollment_no})</span>
                        </div>
                      ))}
                    </div>
                  </div>
                  <div>
                    <Label>Meeting Notes</Label>
                    <Textarea
                      placeholder="Key points discussed, action items, etc."
                      value={meetingForm.notes}
                      onChange={(e) => setMeetingForm({ ...meetingForm, notes: e.target.value })}
                      rows={3}
                    />
                  </div>
                  <Button
                    onClick={handleCreateMeeting}
                    className="w-full bg-emerald-600 hover:bg-emerald-700"
                    disabled={submittingMeeting || !meetingForm.title}
                  >
                    {submittingMeeting ? (
                      <>
                        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                        Recording...
                      </>
                    ) : (
                      <>
                        <ClipboardList className="mr-2 h-4 w-4" />
                        Record Meeting
                      </>
                    )}
                  </Button>
                </div>
              </DialogContent>
            </Dialog>
          </CardContent>
        </Card>
      )}

      {/* Recent Mentor Meetings */}
      {meetings.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="font-heading text-lg flex items-center gap-2">
              <CalendarDays className="h-5 w-5 text-emerald-600" />
              Recent Mentor Meetings
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {meetings.slice(0, 5).map((meeting) => (
                <div key={meeting.id} className="flex items-start justify-between p-4 bg-stone-50 rounded-lg border border-stone-200">
                  <div className="flex-1">
                    <div className="flex items-center gap-2">
                      <h4 className="font-medium text-stone-800">{meeting.title}</h4>
                      <span className="text-xs bg-emerald-100 text-emerald-700 px-2 py-0.5 rounded-full">
                        {meeting.batch_name}
                      </span>
                    </div>
                    <p className="text-sm text-stone-500 mt-1">
                      {new Date(meeting.meeting_date).toLocaleDateString('en-IN', { 
                        weekday: 'short', 
                        day: '2-digit', 
                        month: 'short', 
                        year: 'numeric' 
                      })} • {meeting.duration_minutes} mins • {meeting.attendee_count}/{meeting.total_students} attended
                    </p>
                    {meeting.notes && (
                      <p className="text-sm text-stone-600 mt-2 line-clamp-2">{meeting.notes}</p>
                    )}
                  </div>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleDeleteMeeting(meeting.id)}
                    className="text-red-600 hover:bg-red-50"
                  >
                    <Trash2 className="h-4 w-4" />
                  </Button>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Today's Schedule */}
      <Card>
        <CardHeader>
          <CardTitle className="font-heading text-lg flex items-center gap-2">
            <Clock className="h-5 w-5 text-[#A81818]" />
            Today's Schedule - {DAYS[todayIndex]?.label}
          </CardTitle>
        </CardHeader>
        <CardContent>
          {todayClasses.length > 0 ? (
            <div className="space-y-3">
              {todayClasses.map((slot, index) => {
                const timing = LECTURE_TIMINGS.find(t => t.slot === slot.slot_number);
                const endTiming = slot.is_merged 
                  ? LECTURE_TIMINGS.find(t => t.slot === slot.end_slot_number) 
                  : timing;
                // Check if this is the current slot
                const now = new Date();
                const currentTime = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
                const slotEnd = endTiming?.end || timing?.end || '';
                const isCurrent = timing && currentTime >= timing.start && currentTime <= slotEnd;
                const isSubmitted = markedMap[`${slot.slot_number}-${slot.subject_id}-${slot.batch || ''}`];
                
                return (
                  <div 
                    key={index}
                    className={`flex items-center gap-4 p-4 rounded-lg border transition-all ${
                      isCurrent 
                        ? 'border-2 border-emerald-500 bg-emerald-50 shadow-md'
                        : slot.subject_type === 'practical' 
                          ? 'border-l-4 border-l-amber-500 bg-amber-50/50' 
                          : 'border-l-4 border-l-[#A81818] bg-red-50/30'
                    }`}
                  >
                    <div className="text-center min-w-[80px]">
                      <p className="text-sm font-medium text-stone-800">
                        {formatTime(timing?.start || '')}
                      </p>
                      <p className="text-xs text-stone-500">
                        to {formatTime(endTiming?.end || timing?.end || '')}
                      </p>
                      {isCurrent && (
                        <span className="inline-block mt-1 px-2 py-0.5 bg-emerald-500 text-white text-xs rounded-full">
                          NOW
                        </span>
                      )}
                    </div>
                    <div className="flex-1">
                      <div className="flex items-center gap-2 flex-wrap">
                        <p className="font-semibold text-stone-800">{slot.subject_name}</p>
                        {slot.is_merged && (
                          <span className="px-1.5 py-0.5 bg-amber-500 text-white text-[10px] font-medium rounded">
                            2-Hour Block
                          </span>
                        )}
                      </div>
                      <p className="text-sm text-stone-500">
                        {slot.branch} - Year {slot.year} - Division {slot.division}
                        {slot.batch && ` • Batch ${slot.batch}`}
                      </p>
                    </div>
                    <div className="text-right flex flex-col items-end gap-2">
                      <span className={`px-2.5 py-1 rounded-full text-xs font-medium ${
                        slot.subject_type === 'practical'
                          ? 'bg-amber-100 text-amber-700'
                          : 'bg-red-100 text-red-700'
                      }`}>
                        {slot.subject_type}
                      </span>
                      {slot.room && (
                        <p className="text-xs text-stone-500">Room: {slot.room}</p>
                      )}
                      {isSubmitted ? (
                        <span
                          className="inline-flex items-center gap-1 px-3 py-1.5 bg-emerald-100 text-emerald-700 text-xs font-medium rounded-md"
                          data-testid={`submitted-indicator-${slot.slot_number}`}
                        >
                          <ClipboardCheck className="h-3 w-3" />
                          ✓ Submitted
                        </span>
                      ) : (
                      <a 
                        href="/attendance"
                        className="inline-flex items-center gap-1 px-3 py-1.5 bg-[#A81818] hover:bg-[#8B1414] text-white text-xs font-medium rounded-md transition-colors"
                        data-testid={`mark-attendance-btn-${slot.slot_number}`}
                      >
                        <ClipboardCheck className="h-3 w-3" />
                        Mark Attendance
                      </a>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="text-center py-12 text-stone-500">
              <Calendar className="h-12 w-12 mx-auto mb-3 opacity-50" />
              <p>No classes scheduled for today</p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Classes Overview */}
      <Card>
        <CardHeader>
          <CardTitle className="font-heading text-lg">Your Classes</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {uniqueClasses.map((cls, index) => (
              <div key={index} className="p-4 bg-stone-50 rounded-lg">
                <p className="font-medium text-stone-800">{cls}</p>
                <p className="text-sm text-stone-500 mt-1">
                  {timetable.filter(t => `${t.branch} Y${t.year} ${t.division}` === cls).length} lectures/week
                </p>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
