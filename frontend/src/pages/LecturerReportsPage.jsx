import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { lecturerAPI, granularReportsAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Label } from '../components/ui/label';
import { Badge } from '../components/ui/badge';
import { Progress } from '../components/ui/progress';
import { Calendar } from '../components/ui/calendar';
import { Popover, PopoverContent, PopoverTrigger } from '../components/ui/popover';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from '../components/ui/dialog';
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
  BarChart3, CalendarIcon, Loader2, Download, FileText, FileSpreadsheet,
  Users, BookOpen, AlertTriangle, TrendingUp, PieChart, Eye, ChevronDown, ChevronUp, X
} from 'lucide-react';
import { format, subDays } from 'date-fns';
import DaywiseRegister from '../components/DaywiseRegister';

export default function LecturerReportsPage() {
  const { user } = useAuth();
  const [loading, setLoading] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [report, setReport] = useState(null);
  
  // Date range
  const [fromDate, setFromDate] = useState(subDays(new Date(), 30));
  const [toDate, setToDate] = useState(new Date());
  
  // Active tab for analysis view
  const [analysisTab, setAnalysisTab] = useState('students');
  
  // Granular drill-down state
  const [selectedStudent, setSelectedStudent] = useState(null);
  const [studentDetails, setStudentDetails] = useState(null);
  const [detailsLoading, setDetailsLoading] = useState(false);
  const [showDetailsDialog, setShowDetailsDialog] = useState(false);
  const [expandedSubjects, setExpandedSubjects] = useState({});

  const fetchReport = async () => {
    setLoading(true);
    try {
      const response = await lecturerAPI.getComprehensiveReport({
        from_date: format(fromDate, 'yyyy-MM-dd'),
        to_date: format(toDate, 'yyyy-MM-dd'),
      });
      setReport(response.data);
    } catch (error) {
      console.error('Failed to fetch report:', error);
      toast.error('Failed to fetch report');
    } finally {
      setLoading(false);
    }
  };

  const handleExport = async (exportFormat) => {
    setExporting(true);
    try {
      const blob = await lecturerAPI.exportReport({
        from_date: format(fromDate, 'yyyy-MM-dd'),
        to_date: format(toDate, 'yyyy-MM-dd'),
        format: exportFormat,
        view: analysisTab,
      });
      
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `attendance_report_${format(fromDate, 'yyyy-MM-dd')}_to_${format(toDate, 'yyyy-MM-dd')}.${exportFormat === 'excel' ? 'xlsx' : 'pdf'}`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
      
      toast.success(`Report exported as ${exportFormat.toUpperCase()}`);
    } catch (error) {
      toast.error(`Failed to export ${exportFormat.toUpperCase()} report`);
    } finally {
      setExporting(false);
    }
  };

  // Fetch detailed student report
  const fetchStudentDetails = async (student) => {
    setSelectedStudent(student);
    setShowDetailsDialog(true);
    setDetailsLoading(true);
    setExpandedSubjects({});
    
    try {
      const response = await granularReportsAPI.getStudentDetails(student.student_id, {
        from_date: format(fromDate, 'yyyy-MM-dd'),
        to_date: format(toDate, 'yyyy-MM-dd'),
      });
      setStudentDetails(response.data);
    } catch (error) {
      console.error('Failed to fetch student details:', error);
      toast.error('Failed to fetch student details');
    } finally {
      setDetailsLoading(false);
    }
  };

  const toggleSubjectExpanded = (subjectId) => {
    setExpandedSubjects(prev => ({
      ...prev,
      [subjectId]: !prev[subjectId]
    }));
  };

  // Auto-fetch on mount
  useEffect(() => {
    fetchReport();
  }, []);

  return (
    <div className="space-y-6 animate-fade-in" data-testid="lecturer-reports-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-heading text-2xl font-bold text-stone-800">Attendance Reports</h1>
          <p className="text-stone-500">Comprehensive analysis of your classes</p>
        </div>
      </div>

      {/* Date Range Filter */}
      <Card>
        <CardContent className="p-4">
          <div className="flex flex-wrap items-end gap-4">
            <div>
              <Label className="text-xs mb-1.5 block">From Date</Label>
              <Popover>
                <PopoverTrigger asChild>
                  <Button variant="outline" className="w-[160px] justify-start text-left font-normal">
                    <CalendarIcon className="mr-2 h-4 w-4" />
                    {format(fromDate, 'dd MMM yyyy')}
                  </Button>
                </PopoverTrigger>
                <PopoverContent className="w-auto p-0">
                  <Calendar
                    mode="single"
                    selected={fromDate}
                    onSelect={(date) => date && setFromDate(date)}
                    initialFocus
                  />
                </PopoverContent>
              </Popover>
            </div>
            <div>
              <Label className="text-xs mb-1.5 block">To Date</Label>
              <Popover>
                <PopoverTrigger asChild>
                  <Button variant="outline" className="w-[160px] justify-start text-left font-normal">
                    <CalendarIcon className="mr-2 h-4 w-4" />
                    {format(toDate, 'dd MMM yyyy')}
                  </Button>
                </PopoverTrigger>
                <PopoverContent className="w-auto p-0">
                  <Calendar
                    mode="single"
                    selected={toDate}
                    onSelect={(date) => date && setToDate(date)}
                    initialFocus
                  />
                </PopoverContent>
              </Popover>
            </div>
            <Button
              onClick={fetchReport}
              className="bg-[#A81818] hover:bg-[#8B1414]"
              disabled={loading}
              data-testid="generate-report-btn"
            >
              {loading ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Loading...
                </>
              ) : (
                <>
                  <BarChart3 className="mr-2 h-4 w-4" />
                  Generate Report
                </>
              )}
            </Button>
            
            {report && (
              <div className="flex gap-2 ml-auto">
                <Button
                  variant="outline"
                  onClick={() => handleExport('pdf')}
                  disabled={exporting}
                  className="border-red-500 text-red-600 hover:bg-red-50"
                  data-testid="export-pdf-btn"
                >
                  <FileText className="mr-2 h-4 w-4" />
                  PDF
                </Button>
                <Button
                  variant="outline"
                  onClick={() => handleExport('excel')}
                  disabled={exporting}
                  className="border-green-600 text-green-600 hover:bg-green-50"
                  data-testid="export-excel-btn"
                >
                  <FileSpreadsheet className="mr-2 h-4 w-4" />
                  Excel
                </Button>
              </div>
            )}
          </div>
        </CardContent>
      </Card>

      {loading && (
        <Card>
          <CardContent className="py-12">
            <div className="flex flex-col items-center justify-center">
              <Loader2 className="h-8 w-8 animate-spin text-[#A81818]" />
              <p className="mt-2 text-stone-500">Generating report...</p>
            </div>
          </CardContent>
        </Card>
      )}

      {report && !loading && (
        <>
          {/* Summary Cards */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <Card className="stat-card">
              <CardContent className="p-4">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-xs text-stone-500">Total Students</p>
                    <p className="text-2xl font-bold text-stone-800">{report.summary.total_students}</p>
                  </div>
                  <Users className="h-8 w-8 text-blue-500 opacity-50" />
                </div>
              </CardContent>
            </Card>
            <Card className="stat-card">
              <CardContent className="p-4">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-xs text-stone-500">Total Records</p>
                    <p className="text-2xl font-bold text-stone-800">{report.summary.total_records}</p>
                  </div>
                  <BookOpen className="h-8 w-8 text-purple-500 opacity-50" />
                </div>
              </CardContent>
            </Card>
            <Card className="stat-card">
              <CardContent className="p-4">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-xs text-stone-500">Avg Attendance</p>
                    <p className={`text-2xl font-bold ${getAttendanceColor(report.summary.avg_attendance)}`}>
                      {report.summary.avg_attendance}%
                    </p>
                  </div>
                  <TrendingUp className="h-8 w-8 text-emerald-500 opacity-50" />
                </div>
              </CardContent>
            </Card>
            <Card className="stat-card border-l-4 border-l-amber-500">
              <CardContent className="p-4">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-xs text-stone-500">Low Attendance</p>
                    <p className="text-2xl font-bold text-amber-600">
                      {report.low_attendance_students?.length || 0}
                    </p>
                  </div>
                  <AlertTriangle className="h-8 w-8 text-amber-500 opacity-50" />
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Analysis Tabs */}
          <Tabs value={analysisTab} onValueChange={setAnalysisTab} className="w-full">
            <TabsList className="grid w-full grid-cols-4 max-w-lg">
              <TabsTrigger value="students" data-testid="tab-students">Students</TabsTrigger>
              <TabsTrigger value="subjects" data-testid="tab-subjects">Subjects</TabsTrigger>
              <TabsTrigger value="classes" data-testid="tab-classes">Classes</TabsTrigger>
              <TabsTrigger value="days" data-testid="tab-days">Day Pattern</TabsTrigger>
            </TabsList>

            {/* Student-wise Analysis */}
            <TabsContent value="students" className="mt-4">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <Users className="h-5 w-5 text-[#A81818]" />
                    Student-wise Attendance ({report.student_wise?.length || 0} students)
                    <span className="text-xs font-normal text-stone-400 ml-2">Click on a student for detailed breakdown</span>
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="overflow-x-auto">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead className="w-12">#</TableHead>
                          <TableHead>Enrollment</TableHead>
                          <TableHead>Name</TableHead>
                          <TableHead>Roll</TableHead>
                          <TableHead className="text-center">Present</TableHead>
                          <TableHead className="text-center">Absent</TableHead>
                          <TableHead className="text-center">Total</TableHead>
                          <TableHead className="text-right">%</TableHead>
                          <TableHead className="w-16 text-center">Details</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {report.student_wise?.slice().sort((a, b) => {
                          const ra = parseInt(a.roll_number) || 0;
                          const rb = parseInt(b.roll_number) || 0;
                          return ra - rb;
                        }).map((student, index) => (
                          <TableRow 
                            key={student.student_id} 
                            className={`cursor-pointer hover:bg-stone-50 ${student.percentage < 75 ? 'bg-amber-50 hover:bg-amber-100' : ''}`}
                            onClick={() => fetchStudentDetails(student)}
                          >
                            <TableCell className="text-stone-500">{index + 1}</TableCell>
                            <TableCell className="font-medium">{student.enrollment_no}</TableCell>
                            <TableCell>{student.name}</TableCell>
                            <TableCell>{student.roll_number || '-'}</TableCell>
                            <TableCell className="text-center text-emerald-600">{student.present}</TableCell>
                            <TableCell className="text-center text-red-600">{student.absent}</TableCell>
                            <TableCell className="text-center">{student.total}</TableCell>
                            <TableCell className="text-right">
                              <span className={`font-semibold ${getAttendanceColor(student.percentage)}`}>
                                {student.percentage}%
                              </span>
                              {student.percentage < 75 && (
                                <AlertTriangle className="inline ml-1 h-4 w-4 text-amber-500" />
                              )}
                            </TableCell>
                            <TableCell className="text-center">
                              <Button 
                                variant="ghost" 
                                size="sm"
                                className="h-8 w-8 p-0"
                                onClick={(e) => { e.stopPropagation(); fetchStudentDetails(student); }}
                                data-testid={`view-details-${student.student_id}`}
                              >
                                <Eye className="h-4 w-4 text-[#A81818]" />
                              </Button>
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </div>
                </CardContent>
              </Card>
            </TabsContent>

            {/* Subject-wise Analysis */}
            <TabsContent value="subjects" className="mt-4">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <BookOpen className="h-5 w-5 text-[#A81818]" />
                    Subject-wise Attendance
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    {report.subject_wise?.map((subject) => (
                      <div key={subject.subject_id} className="p-4 border rounded-lg">
                        <div className="flex items-center justify-between mb-2">
                          <div className="flex items-center gap-2">
                            <h4 className="font-semibold text-stone-800">{subject.subject_name}</h4>
                            <Badge variant="outline" className={
                              subject.subject_type === 'practical' 
                                ? 'border-amber-400 text-amber-600' 
                                : 'border-red-400 text-red-600'
                            }>
                              {subject.subject_type}
                            </Badge>
                          </div>
                          <span className={`text-lg font-bold ${getAttendanceColor(subject.percentage)}`}>
                            {subject.percentage}%
                          </span>
                        </div>
                        <Progress value={subject.percentage} className="h-2 mb-2" />
                        <div className="flex gap-4 text-sm text-stone-500">
                          <span>Total Records: {subject.total_records}</span>
                          <span className="text-emerald-600">Present: {subject.present}</span>
                          <span className="text-red-600">Absent: {subject.absent}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </TabsContent>

            {/* Class-wise Analysis */}
            <TabsContent value="classes" className="mt-4">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <PieChart className="h-5 w-5 text-[#A81818]" />
                    Class-wise Attendance
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {report.class_wise?.map((cls, index) => (
                      <div 
                        key={index} 
                        className="p-4 border rounded-lg bg-gradient-to-br from-white to-stone-50"
                      >
                        <h4 className="font-semibold text-stone-800 mb-2">
                          {cls.branch} Year {cls.year} Div {cls.division}
                        </h4>
                        <div className="text-3xl font-bold mb-2">
                          <span className={getAttendanceColor(cls.percentage)}>{cls.percentage}%</span>
                        </div>
                        <Progress value={cls.percentage} className="h-2 mb-3" />
                        <div className="grid grid-cols-2 gap-2 text-sm">
                          <div className="text-stone-500">
                            <span className="block text-xs">Students</span>
                            <span className="font-medium text-stone-800">{cls.total_students}</span>
                          </div>
                          <div className="text-stone-500">
                            <span className="block text-xs">Records</span>
                            <span className="font-medium text-stone-800">{cls.total_records}</span>
                          </div>
                          <div className="text-stone-500">
                            <span className="block text-xs">Present</span>
                            <span className="font-medium text-emerald-600">{cls.present}</span>
                          </div>
                          <div className="text-stone-500">
                            <span className="block text-xs">Absent</span>
                            <span className="font-medium text-red-600">{cls.absent}</span>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </TabsContent>

            {/* Day-wise Pattern */}
            <TabsContent value="days" className="mt-4">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <CalendarIcon className="h-5 w-5 text-[#A81818]" />
                    Day-wise Attendance Pattern
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-4">
                    {report.day_wise?.map((day) => (
                      <div 
                        key={day.day} 
                        className="p-4 border rounded-lg text-center"
                      >
                        <h4 className="font-medium text-stone-600 mb-2">{day.day}</h4>
                        <div className={`text-2xl font-bold ${getAttendanceColor(day.percentage)}`}>
                          {day.percentage}%
                        </div>
                        <Progress value={day.percentage} className="h-1.5 my-2" />
                        <div className="text-xs text-stone-500">
                          <span className="text-emerald-600">{day.present}P</span> / 
                          <span className="text-red-600">{day.absent}A</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>

          {/* Low Attendance Alert Section */}
          {report.low_attendance_students?.length > 0 && (
            <Card className="border-l-4 border-l-amber-500">
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-base text-amber-700">
                  <AlertTriangle className="h-5 w-5" />
                  Low Attendance Students (Below 75%)
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="overflow-x-auto">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>#</TableHead>
                        <TableHead>Enrollment</TableHead>
                        <TableHead>Name</TableHead>
                        <TableHead>Class</TableHead>
                        <TableHead className="text-center">Present</TableHead>
                        <TableHead className="text-center">Absent</TableHead>
                        <TableHead className="text-right">%</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {report.low_attendance_students.map((student, index) => (
                        <TableRow key={student.student_id} className="bg-amber-50/50">
                          <TableCell>{index + 1}</TableCell>
                          <TableCell className="font-medium">{student.enrollment_no}</TableCell>
                          <TableCell>{student.name}</TableCell>
                          <TableCell>{student.branch} Y{student.year} {student.division}</TableCell>
                          <TableCell className="text-center text-emerald-600">{student.present}</TableCell>
                          <TableCell className="text-center text-red-600">{student.absent}</TableCell>
                          <TableCell className="text-right">
                            <span className="font-semibold text-red-600">{student.percentage}%</span>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              </CardContent>
            </Card>
          )}
        </>
      )}

      {!report && !loading && (
        <Card>
          <CardContent className="py-12">
            <div className="text-center text-stone-500">
              <BarChart3 className="h-12 w-12 mx-auto mb-3 opacity-50" />
              <p>Select a date range and click "Generate Report" to view attendance data</p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Day-wise Attendance Register */}
      <DaywiseRegister />

      {/* Student Details Dialog */}
      <Dialog open={showDetailsDialog} onOpenChange={setShowDetailsDialog}>
        <DialogContent className="max-w-3xl max-h-[80vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Users className="h-5 w-5 text-[#A81818]" />
              Student Attendance Details
            </DialogTitle>
          </DialogHeader>
          
          {detailsLoading ? (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="h-8 w-8 animate-spin text-[#A81818]" />
            </div>
          ) : studentDetails ? (
            <div className="space-y-6">
              {/* Student Info */}
              <div className="p-4 bg-stone-50 rounded-lg">
                <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                  <div>
                    <h3 className="font-semibold text-lg text-stone-800">{studentDetails.student.name}</h3>
                    <p className="text-sm text-stone-500">
                      {studentDetails.student.enrollment_no} | Roll: {studentDetails.student.roll_number || 'N/A'}
                    </p>
                    <p className="text-sm text-stone-500">
                      {studentDetails.student.branch} | Year {studentDetails.student.year} | Div {studentDetails.student.division}
                      {studentDetails.student.batch && ` | Batch ${studentDetails.student.batch}`}
                    </p>
                  </div>
                  <div className="text-center bg-white p-3 rounded-lg border">
                    <p className="text-xs text-stone-500">Overall Attendance</p>
                    <p className={`text-2xl font-bold ${getAttendanceColor(studentDetails.summary.percentage)}`}>
                      {studentDetails.summary.percentage}%
                    </p>
                    <p className="text-xs text-stone-400 mt-1">
                      {studentDetails.summary.present}/{studentDetails.summary.total} classes
                    </p>
                  </div>
                </div>
              </div>

              {/* Subject-wise Breakdown with Expandable Date Records */}
              <div className="space-y-3">
                <h4 className="font-semibold text-stone-700 flex items-center gap-2">
                  <BookOpen className="h-4 w-4 text-[#A81818]" />
                  Subject-wise Breakdown (Click to see date details)
                </h4>
                
                {studentDetails.subject_records?.map((subject) => (
                  <div key={subject.subject_id} className="border rounded-lg overflow-hidden">
                    <div 
                      className={`p-3 cursor-pointer flex items-center justify-between hover:bg-stone-50 ${
                        expandedSubjects[subject.subject_id] ? 'bg-stone-50' : ''
                      }`}
                      onClick={() => toggleSubjectExpanded(subject.subject_id)}
                    >
                      <div className="flex items-center gap-3">
                        {expandedSubjects[subject.subject_id] ? (
                          <ChevronUp className="h-4 w-4 text-stone-400" />
                        ) : (
                          <ChevronDown className="h-4 w-4 text-stone-400" />
                        )}
                        <div>
                          <span className="font-medium text-stone-800">{subject.subject_name}</span>
                          <Badge 
                            variant="outline" 
                            className={`ml-2 text-xs ${
                              subject.subject_type === 'practical' 
                                ? 'border-amber-400 text-amber-600' 
                                : 'border-red-400 text-red-600'
                            }`}
                          >
                            {subject.subject_type}
                          </Badge>
                        </div>
                      </div>
                      <div className="flex items-center gap-4">
                        <div className="text-sm text-stone-500">
                          <span className="text-emerald-600">{subject.present}P</span>
                          {' / '}
                          <span className="text-red-600">{subject.absent}A</span>
                          {' / '}
                          <span>{subject.total}</span>
                        </div>
                        <span className={`font-bold ${getAttendanceColor(subject.percentage)}`}>
                          {subject.percentage}%
                        </span>
                      </div>
                    </div>
                    
                    {/* Expanded Date Records */}
                    {expandedSubjects[subject.subject_id] && (
                      <div className="border-t bg-stone-50/50 p-3">
                        <div className="max-h-48 overflow-y-auto">
                          <Table>
                            <TableHeader>
                              <TableRow>
                                <TableHead className="text-xs">Date</TableHead>
                                <TableHead className="text-xs text-center">Slot</TableHead>
                                <TableHead className="text-xs text-center">Status</TableHead>
                              </TableRow>
                            </TableHeader>
                            <TableBody>
                              {subject.records?.map((record, idx) => (
                                <TableRow key={idx} className="text-xs">
                                  <TableCell>{record.date}</TableCell>
                                  <TableCell className="text-center">{record.slot_number || '-'}</TableCell>
                                  <TableCell className="text-center">
                                    <Badge 
                                      variant="outline"
                                      className={record.status === 'present' 
                                        ? 'bg-emerald-50 text-emerald-600 border-emerald-200' 
                                        : 'bg-red-50 text-red-600 border-red-200'
                                      }
                                    >
                                      {record.status === 'present' ? 'Present' : 'Absent'}
                                    </Badge>
                                  </TableCell>
                                </TableRow>
                              ))}
                            </TableBody>
                          </Table>
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="text-center text-stone-500 py-8">
              No details available
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
