import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { voiceAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Label } from '../components/ui/label';
import { Input } from '../components/ui/input';
import { Switch } from '../components/ui/switch';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '../components/ui/table';
import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from '../components/ui/tabs';
import { 
  Phone, 
  PhoneCall,
  PhoneOff,
  Settings,
  History,
  AlertTriangle,
  Clock,
  Users,
  Loader2,
  Play,
  Trash2,
  CheckCircle2,
  XCircle,
  Info,
  GraduationCap,
  UserCog
} from 'lucide-react';

export default function VoiceNotificationsPage() {
  const { user } = useAuth();
  const [loading, setLoading] = useState(true);
  const [settings, setSettings] = useState({
    absence_calls_enabled: true,
    reminder_calls_enabled: true,
    end_of_day_time: '17:30',
    reminder_delay_minutes: 15,
    call_language: 'both',
  });
  const [calls, setCalls] = useState([]);
  const [pendingReminders, setPendingReminders] = useState([]);
  const [absentStudents, setAbsentStudents] = useState([]);
  const [savingSettings, setSavingSettings] = useState(false);
  const [triggeringCalls, setTriggeringCalls] = useState(false);
  const [triggeringFacultyCalls, setTriggeringFacultyCalls] = useState({});

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [settingsRes, callsRes, remindersRes, absentRes] = await Promise.all([
        voiceAPI.getSettings(),
        voiceAPI.getCalls({ limit: 50 }),
        voiceAPI.getPendingReminders(),
        voiceAPI.getAbsentToday(),
      ]);
      setSettings(settingsRes.data);
      setCalls(callsRes.data);
      setPendingReminders(remindersRes.data);
      setAbsentStudents(absentRes.data);
    } catch (error) {
      console.error('Failed to fetch data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSaveSettings = async () => {
    setSavingSettings(true);
    try {
      await voiceAPI.updateSettings(settings);
      toast.success('Settings saved successfully');
    } catch (error) {
      toast.error('Failed to save settings');
    } finally {
      setSavingSettings(false);
    }
  };

  const handleTriggerAbsenceCalls = async () => {
    setTriggeringCalls(true);
    try {
      const response = await voiceAPI.triggerAbsenceCalls();
      toast.success(`Absence calls triggered: ${response.data.calls_made} calls made (MOCKED)`);
      fetchData();
    } catch (error) {
      toast.error('Failed to trigger absence calls');
    } finally {
      setTriggeringCalls(false);
    }
  };

  const handleTriggerReminder = async (slotId, lecturerName) => {
    setTriggeringFacultyCalls(prev => ({ ...prev, [slotId]: true }));
    try {
      await voiceAPI.triggerAttendanceReminder(slotId);
      toast.success(`Reminder call triggered for ${lecturerName} (MOCKED)`);
      fetchData();
    } catch (error) {
      toast.error('Failed to trigger reminder');
    } finally {
      setTriggeringFacultyCalls(prev => ({ ...prev, [slotId]: false }));
    }
  };

  const handleTriggerAllFacultyReminders = async () => {
    if (!pendingReminders.pending_reminders?.length) return;
    
    const remindersWithPhone = pendingReminders.pending_reminders.filter(r => r.lecturer_phone);
    if (!remindersWithPhone.length) {
      toast.error('No faculty members with phone numbers to call');
      return;
    }

    setTriggeringFacultyCalls({ all: true });
    try {
      for (const reminder of remindersWithPhone) {
        await voiceAPI.triggerAttendanceReminder(reminder.slot_id);
      }
      toast.success(`All faculty reminder calls triggered: ${remindersWithPhone.length} calls made (MOCKED)`);
      fetchData();
    } catch (error) {
      toast.error('Failed to trigger some reminder calls');
    } finally {
      setTriggeringFacultyCalls({});
    }
  };

  const handleDeleteCall = async (callId) => {
    if (!window.confirm('Are you sure you want to delete this call record?')) return;
    try {
      await voiceAPI.deleteCall(callId);
      toast.success('Call record deleted');
      setCalls(calls.filter(c => c.id !== callId));
    } catch (error) {
      toast.error('Failed to delete call record');
    }
  };

  const getCallTypeLabel = (type) => {
    switch (type) {
      case 'absence_notification':
        return { label: 'Student Absence', color: 'bg-red-100 text-red-700' };
      case 'attendance_reminder':
        return { label: 'Faculty Reminder', color: 'bg-amber-100 text-amber-700' };
      default:
        return { label: type, color: 'bg-gray-100 text-gray-700' };
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'completed':
        return <CheckCircle2 className="h-4 w-4 text-emerald-600" />;
      case 'mocked':
        return <Info className="h-4 w-4 text-blue-600" />;
      case 'failed':
        return <XCircle className="h-4 w-4 text-red-600" />;
      default:
        return <Clock className="h-4 w-4 text-amber-600" />;
    }
  };

  // Filter calls by type
  const facultyCalls = calls.filter(c => c.call_type === 'attendance_reminder');
  const studentCalls = calls.filter(c => c.call_type === 'absence_notification');

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12">
        <div className="spinner"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fade-in" data-testid="voice-notifications-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-heading text-2xl font-bold text-stone-800">Voice Notifications</h1>
          <p className="text-stone-500">Automated voice calls for attendance alerts and reminders</p>
        </div>
        <div className="flex items-center gap-2 px-3 py-2 bg-blue-50 rounded-lg border border-blue-200">
          <Info className="h-4 w-4 text-blue-600" />
          <span className="text-sm text-blue-700 font-medium">MOCKED MODE</span>
        </div>
      </div>

      {/* Main Category Tabs */}
      <Tabs defaultValue="faculty" className="space-y-4">
        <TabsList className="grid w-full grid-cols-3 lg:w-auto lg:inline-grid">
          <TabsTrigger value="faculty" className="flex items-center gap-2" data-testid="faculty-tab">
            <UserCog className="h-4 w-4" />
            <span className="hidden sm:inline">Faculty Reminders</span>
            <span className="sm:hidden">Faculty</span>
          </TabsTrigger>
          <TabsTrigger value="students" className="flex items-center gap-2" data-testid="students-tab">
            <GraduationCap className="h-4 w-4" />
            <span className="hidden sm:inline">Student Absence</span>
            <span className="sm:hidden">Students</span>
          </TabsTrigger>
          <TabsTrigger value="settings" className="flex items-center gap-2" data-testid="settings-tab">
            <Settings className="h-4 w-4" />
            Settings
          </TabsTrigger>
        </TabsList>

        {/* ==================== FACULTY REMINDERS TAB ==================== */}
        <TabsContent value="faculty" className="space-y-6">
          {/* Faculty Stats */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <Card className="stat-card border-l-4 border-l-amber-500">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-stone-500 mb-1">Pending Reminders</p>
                    <p className="text-3xl font-bold text-amber-600">
                      {pendingReminders.total_pending || 0}
                    </p>
                  </div>
                  <div className="p-3 rounded-xl bg-amber-50">
                    <Clock className="h-6 w-6 text-amber-600" />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="stat-card border-l-4 border-l-blue-500">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-stone-500 mb-1">Faculty Calls Today</p>
                    <p className="text-3xl font-bold text-blue-600">
                      {facultyCalls.filter(c => c.created_at?.startsWith(new Date().toISOString().split('T')[0])).length}
                    </p>
                  </div>
                  <div className="p-3 rounded-xl bg-blue-50">
                    <PhoneCall className="h-6 w-6 text-blue-600" />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="stat-card border-l-4 border-l-emerald-500">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-stone-500 mb-1">Total Faculty Calls</p>
                    <p className="text-3xl font-bold text-emerald-600">
                      {facultyCalls.length}
                    </p>
                  </div>
                  <div className="p-3 rounded-xl bg-emerald-50">
                    <History className="h-6 w-6 text-emerald-600" />
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Pending Faculty Reminders */}
          <Card className="border-t-4 border-t-amber-500">
            <CardHeader>
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                <CardTitle className="flex items-center gap-2 text-amber-700">
                  <UserCog className="h-5 w-5" />
                  Faculty Missing Attendance ({pendingReminders.total_pending || 0})
                </CardTitle>
                <Button
                  onClick={handleTriggerAllFacultyReminders}
                  disabled={triggeringFacultyCalls.all || !pendingReminders.total_pending}
                  className="bg-amber-600 hover:bg-amber-700"
                  data-testid="trigger-all-faculty-reminders-btn"
                >
                  {triggeringFacultyCalls.all ? (
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  ) : (
                    <PhoneCall className="mr-2 h-4 w-4" />
                  )}
                  Call All Faculty
                </Button>
              </div>
              <p className="text-sm text-stone-500 mt-2">
                Lecturers who haven't marked attendance after their scheduled lecture
              </p>
            </CardHeader>
            <CardContent>
              {pendingReminders.pending_reminders?.length > 0 ? (
                <div className="overflow-x-auto">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Slot</TableHead>
                        <TableHead>Subject</TableHead>
                        <TableHead>Lecturer</TableHead>
                        <TableHead>Phone</TableHead>
                        <TableHead>Class</TableHead>
                        <TableHead>Reminder Due</TableHead>
                        <TableHead className="text-right">Action</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {pendingReminders.pending_reminders.map((reminder) => (
                        <TableRow key={reminder.slot_id} className="bg-amber-50/50">
                          <TableCell>Slot {reminder.slot_number}</TableCell>
                          <TableCell className="font-medium">{reminder.subject_name}</TableCell>
                          <TableCell>{reminder.lecturer_name}</TableCell>
                          <TableCell>
                            {reminder.lecturer_phone || <span className="text-stone-400">No phone</span>}
                          </TableCell>
                          <TableCell>{reminder.branch} Y{reminder.year} D{reminder.division}</TableCell>
                          <TableCell>{reminder.reminder_due_time}</TableCell>
                          <TableCell className="text-right">
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => handleTriggerReminder(reminder.slot_id, reminder.lecturer_name)}
                              disabled={!reminder.lecturer_phone || triggeringFacultyCalls[reminder.slot_id]}
                              className="border-amber-500 text-amber-600 hover:bg-amber-50"
                              data-testid={`call-faculty-${reminder.slot_id}`}
                            >
                              {triggeringFacultyCalls[reminder.slot_id] ? (
                                <Loader2 className="h-4 w-4 animate-spin" />
                              ) : (
                                <>
                                  <Play className="h-4 w-4 mr-1" />
                                  Call
                                </>
                              )}
                            </Button>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              ) : (
                <div className="text-center py-8">
                  <CheckCircle2 className="h-12 w-12 mx-auto mb-3 text-emerald-500 opacity-50" />
                  <p className="text-emerald-600 font-medium">All faculty have marked attendance</p>
                  <p className="text-sm text-stone-500 mt-1">No pending reminders at this time</p>
                </div>
              )}
              <p className="text-xs text-stone-500 mt-4 border-t pt-4">
                Note: Reminders are triggered {settings.reminder_delay_minutes || 15} minutes after lecture ends
              </p>
            </CardContent>
          </Card>

          {/* Faculty Call History */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <History className="h-5 w-5 text-amber-600" />
                Faculty Call History
              </CardTitle>
            </CardHeader>
            <CardContent>
              {facultyCalls.length > 0 ? (
                <div className="overflow-x-auto">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Status</TableHead>
                        <TableHead>Lecturer</TableHead>
                        <TableHead>Phone</TableHead>
                        <TableHead>Date</TableHead>
                        <TableHead>Duration</TableHead>
                        <TableHead className="text-right">Actions</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {facultyCalls.slice(0, 10).map((call) => (
                        <TableRow key={call.id}>
                          <TableCell>
                            <div className="flex items-center gap-2">
                              {getStatusIcon(call.status)}
                              <span className="text-xs capitalize">{call.status}</span>
                            </div>
                          </TableCell>
                          <TableCell className="font-medium">{call.recipient_name}</TableCell>
                          <TableCell>{call.phone_number}</TableCell>
                          <TableCell>
                            <div>
                              <p className="text-sm">{call.related_date || call.created_at?.split('T')[0]}</p>
                              <p className="text-xs text-stone-500">{call.created_at?.split('T')[1]?.substring(0, 5)}</p>
                            </div>
                          </TableCell>
                          <TableCell>{call.call_duration ? `${call.call_duration}s` : '-'}</TableCell>
                          <TableCell className="text-right">
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => handleDeleteCall(call.id)}
                              className="text-red-600 hover:bg-red-50"
                            >
                              <Trash2 className="h-4 w-4" />
                            </Button>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              ) : (
                <div className="text-center py-8 text-stone-500">
                  <PhoneOff className="h-12 w-12 mx-auto mb-3 opacity-50" />
                  <p>No faculty call history yet</p>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* ==================== STUDENT ABSENCE TAB ==================== */}
        <TabsContent value="students" className="space-y-6">
          {/* Student Stats */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <Card className="stat-card border-l-4 border-l-red-500">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-stone-500 mb-1">Students Absent Today</p>
                    <p className="text-3xl font-bold text-red-600">
                      {absentStudents.total_absent || 0}
                    </p>
                  </div>
                  <div className="p-3 rounded-xl bg-red-50">
                    <Users className="h-6 w-6 text-red-600" />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="stat-card border-l-4 border-l-blue-500">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-stone-500 mb-1">Student Calls Today</p>
                    <p className="text-3xl font-bold text-blue-600">
                      {studentCalls.filter(c => c.created_at?.startsWith(new Date().toISOString().split('T')[0])).length}
                    </p>
                  </div>
                  <div className="p-3 rounded-xl bg-blue-50">
                    <PhoneCall className="h-6 w-6 text-blue-600" />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="stat-card border-l-4 border-l-emerald-500">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-stone-500 mb-1">Total Student Calls</p>
                    <p className="text-3xl font-bold text-emerald-600">
                      {studentCalls.length}
                    </p>
                  </div>
                  <div className="p-3 rounded-xl bg-emerald-50">
                    <History className="h-6 w-6 text-emerald-600" />
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Absent Students Section */}
          <Card className="border-t-4 border-t-red-500">
            <CardHeader>
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                <CardTitle className="flex items-center gap-2 text-red-700">
                  <AlertTriangle className="h-5 w-5" />
                  Students Absent All Day ({absentStudents.total_absent || 0})
                </CardTitle>
                <Button
                  onClick={handleTriggerAbsenceCalls}
                  disabled={triggeringCalls || !absentStudents.total_absent}
                  className="bg-red-600 hover:bg-red-700"
                  data-testid="trigger-absence-calls-btn"
                >
                  {triggeringCalls ? (
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  ) : (
                    <PhoneCall className="mr-2 h-4 w-4" />
                  )}
                  Call Students & Parents
                </Button>
              </div>
              <p className="text-sm text-stone-500 mt-2">
                Students who have been absent for all classes today - calls will be made to students and their parents
              </p>
            </CardHeader>
            <CardContent>
              {absentStudents.students_absent_all_day?.length > 0 ? (
                <div className="overflow-x-auto">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Student</TableHead>
                        <TableHead>Department</TableHead>
                        <TableHead>Year/Div</TableHead>
                        <TableHead>Student Phone</TableHead>
                        <TableHead>Parent</TableHead>
                        <TableHead>Parent Phone</TableHead>
                        <TableHead className="text-center">Classes Missed</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {absentStudents.students_absent_all_day.map((student) => (
                        <TableRow key={student.student_id} className="bg-red-50/50">
                          <TableCell className="font-medium">{student.student_name}</TableCell>
                          <TableCell>{student.department}</TableCell>
                          <TableCell>Y{student.year} D{student.division}</TableCell>
                          <TableCell>
                            {student.student_phone || <span className="text-stone-400">No phone</span>}
                          </TableCell>
                          <TableCell>{student.parent_name || '-'}</TableCell>
                          <TableCell>
                            {student.parent_phone || <span className="text-stone-400">No phone</span>}
                          </TableCell>
                          <TableCell className="text-center">
                            <span className="font-bold text-red-600">{student.classes_missed}</span>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              ) : (
                <div className="text-center py-8">
                  <CheckCircle2 className="h-12 w-12 mx-auto mb-3 text-emerald-500 opacity-50" />
                  <p className="text-emerald-600 font-medium">No students absent for the entire day</p>
                  <p className="text-sm text-stone-500 mt-1">All students have attended at least one class</p>
                </div>
              )}
              <p className="text-xs text-stone-500 mt-4 border-t pt-4">
                Note: Absence calls will be triggered automatically at {settings.end_of_day_time || '17:30'} IST
              </p>
            </CardContent>
          </Card>

          {/* Student Call History */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <History className="h-5 w-5 text-red-600" />
                Student Absence Call History
              </CardTitle>
            </CardHeader>
            <CardContent>
              {studentCalls.length > 0 ? (
                <div className="overflow-x-auto">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Status</TableHead>
                        <TableHead>Recipient</TableHead>
                        <TableHead>Type</TableHead>
                        <TableHead>Phone</TableHead>
                        <TableHead>Date</TableHead>
                        <TableHead>Duration</TableHead>
                        <TableHead className="text-right">Actions</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {studentCalls.slice(0, 10).map((call) => (
                        <TableRow key={call.id}>
                          <TableCell>
                            <div className="flex items-center gap-2">
                              {getStatusIcon(call.status)}
                              <span className="text-xs capitalize">{call.status}</span>
                            </div>
                          </TableCell>
                          <TableCell className="font-medium">{call.recipient_name}</TableCell>
                          <TableCell>
                            <span className="text-xs px-2 py-1 rounded bg-red-100 text-red-700 capitalize">
                              {call.recipient_type}
                            </span>
                          </TableCell>
                          <TableCell>{call.phone_number}</TableCell>
                          <TableCell>
                            <div>
                              <p className="text-sm">{call.related_date || call.created_at?.split('T')[0]}</p>
                              <p className="text-xs text-stone-500">{call.created_at?.split('T')[1]?.substring(0, 5)}</p>
                            </div>
                          </TableCell>
                          <TableCell>{call.call_duration ? `${call.call_duration}s` : '-'}</TableCell>
                          <TableCell className="text-right">
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => handleDeleteCall(call.id)}
                              className="text-red-600 hover:bg-red-50"
                            >
                              <Trash2 className="h-4 w-4" />
                            </Button>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              ) : (
                <div className="text-center py-8 text-stone-500">
                  <PhoneOff className="h-12 w-12 mx-auto mb-3 opacity-50" />
                  <p>No student absence call history yet</p>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* ==================== SETTINGS TAB ==================== */}
        <TabsContent value="settings">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Faculty Reminder Settings */}
            <Card className="border-t-4 border-t-amber-500">
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-amber-700">
                  <UserCog className="h-5 w-5" />
                  Faculty Reminder Settings
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center justify-between p-4 bg-amber-50 rounded-lg">
                  <div>
                    <Label className="text-base font-medium">Enable Faculty Reminders</Label>
                    <p className="text-sm text-stone-500">
                      Auto-call lecturers who haven't marked attendance
                    </p>
                  </div>
                  <Switch
                    checked={settings.reminder_calls_enabled}
                    onCheckedChange={(checked) => setSettings({ ...settings, reminder_calls_enabled: checked })}
                    data-testid="reminder-calls-switch"
                  />
                </div>

                <div>
                  <Label>Reminder Delay (minutes)</Label>
                  <Input
                    type="number"
                    min="5"
                    max="60"
                    value={settings.reminder_delay_minutes}
                    onChange={(e) => setSettings({ ...settings, reminder_delay_minutes: parseInt(e.target.value) })}
                    data-testid="reminder-delay-input"
                    className="mt-2"
                  />
                  <p className="text-xs text-stone-500 mt-1">
                    Wait time after lecture ends before calling faculty
                  </p>
                </div>
              </CardContent>
            </Card>

            {/* Student Absence Settings */}
            <Card className="border-t-4 border-t-red-500">
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-red-700">
                  <GraduationCap className="h-5 w-5" />
                  Student Absence Settings
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center justify-between p-4 bg-red-50 rounded-lg">
                  <div>
                    <Label className="text-base font-medium">Enable Absence Calls</Label>
                    <p className="text-sm text-stone-500">
                      Auto-call students/parents for full-day absence
                    </p>
                  </div>
                  <Switch
                    checked={settings.absence_calls_enabled}
                    onCheckedChange={(checked) => setSettings({ ...settings, absence_calls_enabled: checked })}
                    data-testid="absence-calls-switch"
                  />
                </div>

                <div>
                  <Label>End of Day Call Time (IST)</Label>
                  <Input
                    type="time"
                    value={settings.end_of_day_time}
                    onChange={(e) => setSettings({ ...settings, end_of_day_time: e.target.value })}
                    data-testid="end-of-day-time-input"
                    className="mt-2"
                  />
                  <p className="text-xs text-stone-500 mt-1">
                    Absence calls will be auto-triggered at this time
                  </p>
                </div>
              </CardContent>
            </Card>

            {/* Common Settings */}
            <Card className="lg:col-span-2 border-t-4 border-t-blue-500">
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-blue-700">
                  <Phone className="h-5 w-5" />
                  Common Call Settings
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="max-w-md">
                  <Label>Call Language</Label>
                  <Select
                    value={settings.call_language}
                    onValueChange={(value) => setSettings({ ...settings, call_language: value })}
                  >
                    <SelectTrigger data-testid="call-language-select" className="mt-2">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="english">English Only</SelectItem>
                      <SelectItem value="hindi">Hindi Only</SelectItem>
                      <SelectItem value="both">Both (Hindi & English)</SelectItem>
                    </SelectContent>
                  </Select>
                  <p className="text-xs text-stone-500 mt-1">
                    Language used for voice messages
                  </p>
                </div>

                <div className="flex justify-between items-center pt-4 border-t">
                  <Button
                    onClick={handleSaveSettings}
                    disabled={savingSettings}
                    className="bg-[#A81818] hover:bg-[#8B1414]"
                    data-testid="save-settings-btn"
                  >
                    {savingSettings ? (
                      <>
                        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                        Saving...
                      </>
                    ) : (
                      'Save All Settings'
                    )}
                  </Button>
                </div>

                {/* Integration Note */}
                <div className="p-4 bg-blue-50 rounded-lg border border-blue-200 mt-6">
                  <h4 className="font-medium text-blue-800 flex items-center gap-2">
                    <Info className="h-4 w-4" />
                    MOCKED MODE - Integration Ready
                  </h4>
                  <p className="text-sm text-blue-700 mt-2">
                    This voice notification system is running in mocked mode. All calls are logged but no actual phone calls are made. 
                    To enable real voice calls, provide:
                  </p>
                  <ul className="text-sm text-blue-700 mt-2 list-disc list-inside">
                    <li>Twilio credentials (Account SID, Auth Token, Phone Number)</li>
                    <li>ElevenLabs API key (for Hindi/English voice generation)</li>
                  </ul>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
