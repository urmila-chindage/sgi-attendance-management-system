import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { attendanceAPI, marksAPI, userAPI, mentorAPI, studentReportsAPI, helpdeskAPI, granularReportsAPI } from '../lib/api';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Progress } from '../components/ui/progress';
import { Badge } from '../components/ui/badge';
import { Calendar } from '../components/ui/calendar';
import { Popover, PopoverContent, PopoverTrigger } from '../components/ui/popover';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '../components/ui/table';
import { getAttendanceColor } from '../lib/utils';
import { 
  Users,
  CheckCircle2,
  XCircle,
  BookOpen,
  AlertTriangle,
  UserCheck,
  Mail,
  Phone,
  Calendar as CalendarIcon,
  BarChart3,
  FileText,
  FileSpreadsheet,
  Loader2,
  Building2,
  Bus,
  Home,
  Wallet,
  GraduationCap,
  ChevronDown,
  ChevronUp
} from 'lucide-react';
import { format, subDays } from 'date-fns';
import { toast } from 'sonner';
import MyMentorSection from '../components/MyMentorSection';

export default function ParentDashboard() {
  const { user } = useAuth();
  const [ward, setWard] = useState(null);
  const [attendanceSummary, setAttendanceSummary] = useState(null);
  const [marks, setMarks] = useState([]);
  const [mentorInfo, setMentorInfo] = useState(null);
  const [helpdeskContacts, setHelpdeskContacts] = useState(null);
  const [departmentContacts, setDepartmentContacts] = useState(null);
  const [loading, setLoading] = useState(true);
  
  // Reports state
  const [reportData, setReportData] = useState(null);
  const [reportLoading, setReportLoading] = useState(false);
  const [fromDate, setFromDate] = useState(subDays(new Date(), 30));
  const [toDate, setToDate] = useState(new Date());
  const [exporting, setExporting] = useState(false);
  const [detailedReport, setDetailedReport] = useState(null);
  const [expandedSubjects, setExpandedSubjects] = useState({});

  const toggleSubjectExpanded = (subjectId) => {
    setExpandedSubjects(prev => ({ ...prev, [subjectId]: !prev[subjectId] }));
  };

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      // Fetch ward details
      if (user?.ward_id) {
        const wardRes = await userAPI.getUser(user.ward_id);
        setWard(wardRes.data);
        
        // Fetch department contacts for ward's department
        if (wardRes.data?.department) {
          try {
            const deptRes = await helpdeskAPI.getDepartmentContacts(wardRes.data.department);
            setDepartmentContacts(deptRes.data);
          } catch (e) {
            console.error('Failed to fetch department contacts:', e);
          }
        }
      }
      
      const [attRes, marksRes, mentorRes, helpdeskRes] = await Promise.all([
        attendanceAPI.getStudentSummary(),
        marksAPI.getMarks(),
        mentorAPI.getMyMentor(),
        helpdeskAPI.getContacts(),
      ]);
      setAttendanceSummary(attRes.data);
      setMarks(marksRes.data);
      setMentorInfo(mentorRes.data);
      setHelpdeskContacts(helpdeskRes.data);
    } catch (error) {
      console.error('Failed to fetch data:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchReport = async () => {
    setReportLoading(true);
    try {
      const [response, detailedRes] = await Promise.all([
        studentReportsAPI.getComprehensiveReport({
          from_date: format(fromDate, 'yyyy-MM-dd'),
          to_date: format(toDate, 'yyyy-MM-dd'),
        }),
        granularReportsAPI.getStudentDetails(ward?.id || user?.ward_id, {
          from_date: format(fromDate, 'yyyy-MM-dd'),
          to_date: format(toDate, 'yyyy-MM-dd'),
        }).catch(() => ({ data: null })),
      ]);
      setReportData(response.data);
      setDetailedReport(detailedRes.data);
    } catch (error) {
      toast.error('Failed to fetch report');
    } finally {
      setReportLoading(false);
    }
  };

  const handleExport = async (exportFormat) => {
    setExporting(true);
    try {
      const blob = await studentReportsAPI.exportReport({
        from_date: format(fromDate, 'yyyy-MM-dd'),
        to_date: format(toDate, 'yyyy-MM-dd'),
        format: exportFormat,
      });
      
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `ward_attendance_${format(fromDate, 'yyyy-MM-dd')}_to_${format(toDate, 'yyyy-MM-dd')}.${exportFormat === 'excel' ? 'xlsx' : 'pdf'}`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
      
      toast.success(`Report exported as ${exportFormat.toUpperCase()}`);
    } catch (error) {
      toast.error('Failed to export report');
    } finally {
      setExporting(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="spinner"></div>
      </div>
    );
  }

  const overallPercentage = attendanceSummary?.overall_percentage || 0;
  const isLowAttendance = overallPercentage < 75;

  return (
    <div className="space-y-8 animate-fade-in" data-testid="parent-dashboard">
      {/* Welcome Section */}
      <div className="bg-gradient-to-r from-purple-500 to-purple-600 rounded-2xl p-6 lg:p-8 text-white">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
          <div>
            <h1 className="font-heading text-2xl lg:text-3xl font-bold mb-2">
              Welcome, {user?.name}
            </h1>
            <p className="text-white/80">
              Monitor your ward's academic progress
            </p>
          </div>
          {ward && (
            <div className="bg-white/10 rounded-xl p-4">
              <p className="text-sm text-white/80">Ward Details</p>
              <p className="font-semibold">{ward.name}</p>
              <p className="text-sm text-white/80">
                {ward.department} | Year {ward.year} | Div {ward.division}
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Low Attendance Alert */}
      {isLowAttendance && (
        <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 flex items-start gap-3">
          <AlertTriangle className="h-5 w-5 text-amber-600 flex-shrink-0 mt-0.5" />
          <div>
            <p className="font-medium text-amber-800">Low Attendance Alert</p>
            <p className="text-sm text-amber-700">
              Your ward's attendance is below 75%. Please ensure regular attendance to avoid academic issues.
            </p>
          </div>
        </div>
      )}

      {/* Main Tabs */}
      <Tabs defaultValue="overview" className="w-full">
        <TabsList className="grid w-full grid-cols-4 max-w-lg">
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="mentor" data-testid="mentor-tab">Mentor</TabsTrigger>
          <TabsTrigger value="reports" data-testid="reports-tab">Reports</TabsTrigger>
          <TabsTrigger value="contacts" data-testid="contacts-tab">Contacts</TabsTrigger>
        </TabsList>

        {/* Overview Tab */}
        <TabsContent value="overview" className="space-y-6 mt-6">
          {/* Quick Stats */}
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
            <Card className="stat-card">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-stone-500 mb-1">Overall Attendance</p>
                    <p className={`text-3xl font-bold ${getAttendanceColor(overallPercentage)}`}>
                      {overallPercentage}%
                    </p>
                  </div>
                  <div className={`p-3 rounded-xl ${overallPercentage >= 75 ? 'bg-emerald-50' : 'bg-amber-50'}`}>
                    <Users className={`h-6 w-6 ${overallPercentage >= 75 ? 'text-emerald-600' : 'text-amber-600'}`} />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="stat-card">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-stone-500 mb-1">Classes Attended</p>
                    <p className="text-3xl font-bold text-emerald-600">
                      {attendanceSummary?.total_present || 0}
                    </p>
                  </div>
                  <div className="p-3 rounded-xl bg-emerald-50">
                    <CheckCircle2 className="h-6 w-6 text-emerald-600" />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="stat-card">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-stone-500 mb-1">Classes Missed</p>
                    <p className="text-3xl font-bold text-red-600">
                      {(attendanceSummary?.total_classes || 0) - (attendanceSummary?.total_present || 0)}
                    </p>
                  </div>
                  <div className="p-3 rounded-xl bg-red-50">
                    <XCircle className="h-6 w-6 text-red-600" />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="stat-card">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-stone-500 mb-1">Total Classes</p>
                    <p className="text-3xl font-bold text-stone-800">
                      {attendanceSummary?.total_classes || 0}
                    </p>
                  </div>
                  <div className="p-3 rounded-xl bg-blue-50">
                    <BookOpen className="h-6 w-6 text-blue-600" />
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Subject-wise Attendance */}
            <Card>
              <CardHeader>
                <CardTitle className="font-heading text-lg">Subject-wise Attendance</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {attendanceSummary?.subjects?.map((subject, index) => (
                    <div key={index} className="space-y-2">
                      <div className="flex justify-between items-center">
                        <span className="text-sm font-medium text-stone-700">
                          {subject.subject_name}
                        </span>
                        <span className={`text-sm font-semibold ${getAttendanceColor(subject.percentage)}`}>
                          {subject.percentage}%
                        </span>
                      </div>
                      <Progress value={subject.percentage} className="h-2" />
                      <div className="flex justify-between text-xs text-stone-500">
                        <span>Present: {subject.present}</span>
                        <span>Absent: {subject.absent}</span>
                      </div>
                    </div>
                  ))}
                  {(!attendanceSummary?.subjects || attendanceSummary.subjects.length === 0) && (
                    <p className="text-center text-stone-500 py-8">No attendance data available</p>
                  )}
                </div>
              </CardContent>
            </Card>

            {/* Marks */}
            <Card>
              <CardHeader>
                <CardTitle className="font-heading text-lg">Class Test Marks</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {marks.map((mark, index) => (
                    <div key={index} className="p-4 bg-stone-50 rounded-lg">
                      <p className="font-medium text-stone-800 mb-2">{mark.subject_name}</p>
                      <div className="grid grid-cols-2 gap-4">
                        <div>
                          <p className="text-xs text-stone-500">Class Test 1</p>
                          <p className="text-lg font-semibold">
                            {mark.ct1_marks !== null ? `${mark.ct1_marks}/${mark.max_marks}` : 'Not Available'}
                          </p>
                        </div>
                        <div>
                          <p className="text-xs text-stone-500">Class Test 2</p>
                          <p className="text-lg font-semibold">
                            {mark.ct2_marks !== null ? `${mark.ct2_marks}/${mark.max_marks}` : 'Not Available'}
                          </p>
                        </div>
                      </div>
                    </div>
                  ))}
                  {marks.length === 0 && (
                    <p className="text-center text-stone-500 py-8">No marks data available</p>
                  )}
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Ward's Mentor */}
          {mentorInfo?.mentor && (
            <Card className="border-l-4 border-l-[#A81818]">
              <CardHeader>
                <CardTitle className="font-heading text-lg flex items-center gap-2">
                  <UserCheck className="h-5 w-5 text-[#A81818]" />
                  Ward's Mentor
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-start gap-4">
                  <div className="w-14 h-14 rounded-full bg-[#A81818] flex items-center justify-center text-white font-bold text-lg">
                    {mentorInfo.mentor.name?.split(' ').map(n => n[0]).join('').toUpperCase()}
                  </div>
                  <div className="flex-1">
                    <h3 className="font-semibold text-lg text-stone-800">{mentorInfo.mentor.name}</h3>
                    <p className="text-sm text-stone-500 mb-2">
                      {mentorInfo.mentor.department} Department
                      {mentorInfo.batch && ` | ${mentorInfo.batch.name}`}
                    </p>
                    <div className="space-y-1 text-sm text-stone-600">
                      <p className="flex items-center gap-2">
                        <Mail className="h-4 w-4 text-stone-400" />
                        {mentorInfo.mentor.email}
                      </p>
                      {mentorInfo.mentor.phone && (
                        <p className="flex items-center gap-2">
                          <Phone className="h-4 w-4 text-stone-400" />
                          {mentorInfo.mentor.phone}
                        </p>
                      )}
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Mentor Tab */}
        <TabsContent value="mentor" className="space-y-6 mt-6">
          <MyMentorSection />
        </TabsContent>

        {/* Reports Tab */}
        <TabsContent value="reports" className="space-y-6 mt-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <BarChart3 className="h-5 w-5 text-[#A81818]" />
                Ward's Attendance Report
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex flex-wrap items-end gap-4 mb-6">
                <div>
                  <p className="text-xs text-stone-500 mb-1">From Date</p>
                  <Popover>
                    <PopoverTrigger asChild>
                      <Button variant="outline" className="w-[150px]">
                        <CalendarIcon className="mr-2 h-4 w-4" />
                        {format(fromDate, 'dd MMM')}
                      </Button>
                    </PopoverTrigger>
                    <PopoverContent className="w-auto p-0">
                      <Calendar mode="single" selected={fromDate} onSelect={(d) => d && setFromDate(d)} />
                    </PopoverContent>
                  </Popover>
                </div>
                <div>
                  <p className="text-xs text-stone-500 mb-1">To Date</p>
                  <Popover>
                    <PopoverTrigger asChild>
                      <Button variant="outline" className="w-[150px]">
                        <CalendarIcon className="mr-2 h-4 w-4" />
                        {format(toDate, 'dd MMM')}
                      </Button>
                    </PopoverTrigger>
                    <PopoverContent className="w-auto p-0">
                      <Calendar mode="single" selected={toDate} onSelect={(d) => d && setToDate(d)} />
                    </PopoverContent>
                  </Popover>
                </div>
                <Button onClick={fetchReport} className="bg-[#A81818] hover:bg-[#8B1414]" disabled={reportLoading}>
                  {reportLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Generate Report'}
                </Button>
              </div>

              {reportData && (
                <div className="space-y-6">
                  {/* Summary */}
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                    <div className="p-4 bg-stone-50 rounded-lg text-center">
                      <p className="text-xs text-stone-500">Total Classes</p>
                      <p className="text-2xl font-bold text-stone-800">{reportData.summary.total_classes}</p>
                    </div>
                    <div className="p-4 bg-emerald-50 rounded-lg text-center">
                      <p className="text-xs text-stone-500">Present</p>
                      <p className="text-2xl font-bold text-emerald-600">{reportData.summary.present}</p>
                    </div>
                    <div className="p-4 bg-red-50 rounded-lg text-center">
                      <p className="text-xs text-stone-500">Absent</p>
                      <p className="text-2xl font-bold text-red-600">{reportData.summary.absent}</p>
                    </div>
                    <div className="p-4 bg-blue-50 rounded-lg text-center">
                      <p className="text-xs text-stone-500">Attendance</p>
                      <p className={`text-2xl font-bold ${getAttendanceColor(reportData.summary.percentage)}`}>
                        {reportData.summary.percentage}%
                      </p>
                    </div>
                  </div>

                  {/* Subject-wise with Expandable Date Records */}
                  <div>
                    <h3 className="font-semibold text-stone-800 mb-3">Subject-wise Breakdown (Click to see date details)</h3>
                    <div className="space-y-3">
                      {(detailedReport?.subject_records || reportData.subject_wise)?.map((subj) => (
                        <div key={subj.subject_id} className="border rounded-lg overflow-hidden">
                          <div 
                            className={`p-3 cursor-pointer flex items-center justify-between hover:bg-stone-50 ${
                              expandedSubjects[subj.subject_id] ? 'bg-stone-50' : ''
                            }`}
                            onClick={() => toggleSubjectExpanded(subj.subject_id)}
                          >
                            <div className="flex items-center gap-2">
                              {expandedSubjects[subj.subject_id] ? (
                                <ChevronUp className="h-4 w-4 text-stone-400" />
                              ) : (
                                <ChevronDown className="h-4 w-4 text-stone-400" />
                              )}
                              <span className="font-medium">{subj.subject_name}</span>
                              <Badge variant="outline" className="text-xs">
                                {subj.subject_type}
                              </Badge>
                            </div>
                            <div className="flex items-center gap-3">
                              <span className="text-sm text-stone-500">
                                <span className="text-emerald-600">{subj.present}P</span>{' / '}
                                <span className="text-red-600">{subj.absent}A</span>
                              </span>
                              <span className={`font-bold ${getAttendanceColor(subj.percentage)}`}>
                                {subj.percentage}%
                              </span>
                            </div>
                          </div>
                          <Progress value={subj.percentage} className="h-1 mx-3" />
                          
                          {/* Expanded Date Records */}
                          {expandedSubjects[subj.subject_id] && subj.records && (
                            <div className="border-t bg-stone-50/50 p-3">
                              <div className="max-h-48 overflow-y-auto">
                                <Table>
                                  <TableHeader>
                                    <TableRow>
                                      <TableHead className="text-xs">Date</TableHead>
                                      <TableHead className="text-xs text-center">Slot</TableHead>
                                      <TableHead className="text-xs">Time</TableHead>
                                      <TableHead className="text-xs text-center">Status</TableHead>
                                      <TableHead className="text-xs">Marked At</TableHead>
                                    </TableRow>
                                  </TableHeader>
                                  <TableBody>
                                    {subj.records?.map((record, idx) => {
                                      const slotTime = record.slot_number ? {
                                        1: '10:15 - 11:15 AM', 2: '11:15 AM - 12:15 PM',
                                        3: '1:00 - 2:00 PM', 4: '2:00 - 3:00 PM',
                                        5: '3:15 - 4:15 PM', 6: '4:15 - 5:15 PM'
                                      }[record.slot_number] : '-';
                                      const markedAt = record.marked_at 
                                        ? new Date(record.marked_at).toLocaleString('en-IN', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit', hour12: true })
                                        : '-';
                                      return (
                                        <TableRow key={idx} className="text-xs">
                                          <TableCell className="font-medium">
                                            {new Date(record.date + 'T00:00:00').toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric', weekday: 'short' })}
                                          </TableCell>
                                          <TableCell className="text-center">{record.slot_number || '-'}</TableCell>
                                          <TableCell className="text-stone-600">{slotTime}</TableCell>
                                          <TableCell className="text-center">
                                            <Badge variant="outline" className={record.status === 'present' ? 'bg-emerald-50 text-emerald-600 border-emerald-200' : 'bg-red-50 text-red-600 border-red-200'}>
                                              {record.status === 'present' ? 'Present' : 'Absent'}
                                            </Badge>
                                          </TableCell>
                                          <TableCell className="text-stone-400">{markedAt}</TableCell>
                                        </TableRow>
                                      );
                                    })}
                                  </TableBody>
                                </Table>
                              </div>
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Export Buttons */}
                  <div className="flex gap-3 pt-4 border-t">
                    <Button
                      variant="outline"
                      onClick={() => handleExport('pdf')}
                      disabled={exporting}
                      className="border-red-500 text-red-600"
                    >
                      <FileText className="mr-2 h-4 w-4" />
                      Export PDF
                    </Button>
                    <Button
                      variant="outline"
                      onClick={() => handleExport('excel')}
                      disabled={exporting}
                      className="border-green-600 text-green-600"
                    >
                      <FileSpreadsheet className="mr-2 h-4 w-4" />
                      Export Excel
                    </Button>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Contacts Tab */}
        <TabsContent value="contacts" className="space-y-6 mt-6">
          {/* Department Contacts */}
          {departmentContacts && (
            <Card className="border-l-4 border-l-[#A81818]">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Building2 className="h-5 w-5 text-[#A81818]" />
                  {ward?.department || ''} Department
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {departmentContacts.hod && (
                    <div className="p-4 bg-red-50 rounded-lg">
                      <p className="text-xs text-[#A81818] font-medium mb-1">Head of Department</p>
                      <p className="font-semibold text-stone-800">{departmentContacts.hod.name}</p>
                      {departmentContacts.hod.phone && (
                        <p className="text-sm text-stone-600 flex items-center gap-1 mt-1">
                          <Phone className="h-3 w-3" /> {departmentContacts.hod.phone}
                        </p>
                      )}
                      <p className="text-sm text-stone-600 flex items-center gap-1">
                        <Mail className="h-3 w-3" /> {departmentContacts.hod.email}
                      </p>
                    </div>
                  )}
                  
                  {departmentContacts.lecturers?.map((lec) => (
                    <div key={lec.id} className="p-4 bg-stone-50 rounded-lg">
                      <p className="text-xs text-stone-500 mb-1">Lecturer</p>
                      <p className="font-semibold text-stone-800">{lec.name}</p>
                      {lec.phone && (
                        <p className="text-sm text-stone-600 flex items-center gap-1 mt-1">
                          <Phone className="h-3 w-3" /> {lec.phone}
                        </p>
                      )}
                      <p className="text-sm text-stone-600 flex items-center gap-1">
                        <Mail className="h-3 w-3" /> {lec.email}
                      </p>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}

          {/* Helpdesk Contacts */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Phone className="h-5 w-5 text-[#A81818]" />
                Helpdesk Contacts
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                {helpdeskContacts?.account_office?.name && (
                  <div className="p-4 border rounded-lg">
                    <div className="flex items-center gap-2 mb-2">
                      <Wallet className="h-4 w-4 text-[#A81818]" />
                      <span className="font-medium text-sm">Account Office</span>
                    </div>
                    <p className="text-sm font-medium">{helpdeskContacts.account_office.name}</p>
                    {helpdeskContacts.account_office.phone && (
                      <p className="text-sm text-stone-600 flex items-center gap-1">
                        <Phone className="h-3 w-3" /> {helpdeskContacts.account_office.phone}
                      </p>
                    )}
                  </div>
                )}
                
                {helpdeskContacts?.scholarship?.name && (
                  <div className="p-4 border rounded-lg">
                    <div className="flex items-center gap-2 mb-2">
                      <GraduationCap className="h-4 w-4 text-[#A81818]" />
                      <span className="font-medium text-sm">Scholarship</span>
                    </div>
                    <p className="text-sm font-medium">{helpdeskContacts.scholarship.name}</p>
                    {helpdeskContacts.scholarship.phone && (
                      <p className="text-sm text-stone-600 flex items-center gap-1">
                        <Phone className="h-3 w-3" /> {helpdeskContacts.scholarship.phone}
                      </p>
                    )}
                  </div>
                )}
                
                {helpdeskContacts?.transport?.name && (
                  <div className="p-4 border rounded-lg">
                    <div className="flex items-center gap-2 mb-2">
                      <Bus className="h-4 w-4 text-[#A81818]" />
                      <span className="font-medium text-sm">Transport</span>
                    </div>
                    <p className="text-sm font-medium">{helpdeskContacts.transport.name}</p>
                    {helpdeskContacts.transport.phone && (
                      <p className="text-sm text-stone-600 flex items-center gap-1">
                        <Phone className="h-3 w-3" /> {helpdeskContacts.transport.phone}
                      </p>
                    )}
                  </div>
                )}
                
                {helpdeskContacts?.hostel?.name && (
                  <div className="p-4 border rounded-lg">
                    <div className="flex items-center gap-2 mb-2">
                      <Home className="h-4 w-4 text-[#A81818]" />
                      <span className="font-medium text-sm">Hostel</span>
                    </div>
                    <p className="text-sm font-medium">{helpdeskContacts.hostel.name}</p>
                    {helpdeskContacts.hostel.phone && (
                      <p className="text-sm text-stone-600 flex items-center gap-1">
                        <Phone className="h-3 w-3" /> {helpdeskContacts.hostel.phone}
                      </p>
                    )}
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
