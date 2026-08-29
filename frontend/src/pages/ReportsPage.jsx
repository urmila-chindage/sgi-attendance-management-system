import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { dashboardAPI, reportAPI, alertsAPI, hodReportsAPI, syllabusAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Label } from '../components/ui/label';
import { Input } from '../components/ui/input';
import { Badge } from '../components/ui/badge';
import { Progress } from '../components/ui/progress';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Calendar } from '../components/ui/calendar';
import { Popover, PopoverContent, PopoverTrigger } from '../components/ui/popover';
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
import { BRANCHES, YEARS, DIVISIONS, getAttendanceColor } from '../lib/utils';
import { useDepartments } from '../hooks/useDepartments';
import { 
  BarChart3, Loader2, Download, FileText, FileSpreadsheet, AlertTriangle, 
  CalendarIcon, BookOpen, Beaker, Users, Building2 
} from 'lucide-react';
import { format, subDays } from 'date-fns';
import DaywiseRegister from '../components/DaywiseRegister';

export default function ReportsPage() {
  const { user } = useAuth();
  const [loading, setLoading] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [report, setReport] = useState(null);
  const [lowAttendance, setLowAttendance] = useState(null);
  const [loadingAlerts, setLoadingAlerts] = useState(false);
  
  // HOD Detailed Analysis State
  const [analysisTab, setAnalysisTab] = useState('overview');
  const [detailedAnalysis, setDetailedAnalysis] = useState(null);
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [analysisFromDate, setAnalysisFromDate] = useState(subDays(new Date(), 30));
  const [analysisToDate, setAnalysisToDate] = useState(new Date());
  
  // Date-wise subject attendance
  const [datewiseData, setDatewiseData] = useState(null);
  const [datewiseLoading, setDatewiseLoading] = useState(false);
  const [datewiseBranch, setDatewiseBranch] = useState('');
  const [datewiseYear, setDatewiseYear] = useState('');
  const [datewiseDivision, setDatewiseDivision] = useState('');
  const [datewiseFromDate, setDatewiseFromDate] = useState(subDays(new Date(), 30));
  const [datewiseToDate, setDatewiseToDate] = useState(new Date());

  // Syllabus completion report
  const [syllabusReport, setSyllabusReport] = useState(null);
  const [syllabusLoading, setSyllabusLoading] = useState(false);
  const [sylGroupBy, setSylGroupBy] = useState('staff');
  const [sylBranch, setSylBranch] = useState('');
  const [sylYear, setSylYear] = useState('');
  const [sylDivision, setSylDivision] = useState('');

  const [reportType, setReportType] = useState('daily');
  const [filterBranch, setFilterBranch] = useState('');
  const [filterYear, setFilterYear] = useState('');
  const [filterDivision, setFilterDivision] = useState('');
  const [threshold, setThreshold] = useState('75');
  
  const isHOD = user?.role === 'hod' || user?.role === 'super_admin' || user?.role === 'principal';

  const fetchReport = async () => {
    setLoading(true);
    try {
      const params = { report_type: reportType };
      if (filterBranch && filterBranch !== 'all') params.branch = filterBranch;
      if (filterYear && filterYear !== 'all') params.year = parseInt(filterYear);
      if (filterDivision && filterDivision !== 'all') params.division = filterDivision;

      const response = await dashboardAPI.getAttendanceReport(params);
      setReport(response.data);
    } catch (error) {
      toast.error('Failed to fetch report');
    } finally {
      setLoading(false);
    }
  };

  const fetchLowAttendance = async () => {
    setLoadingAlerts(true);
    try {
      const response = await alertsAPI.getLowAttendance({ threshold: parseFloat(threshold) });
      setLowAttendance(response.data);
    } catch (error) {
      toast.error('Failed to fetch low attendance alerts');
    } finally {
      setLoadingAlerts(false);
    }
  };

  const handleExport = async (format) => {
    setExporting(true);
    try {
      const params = {};
      if (filterBranch && filterBranch !== 'all') params.branch = filterBranch;
      if (filterYear && filterYear !== 'all') params.year = parseInt(filterYear);
      if (filterDivision && filterDivision !== 'all') params.division = filterDivision;

      const blob = await reportAPI.exportAttendance(params, format);
      
      // Create download link
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `attendance_report.${format === 'excel' ? 'xlsx' : 'pdf'}`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
      
      toast.success(`Report exported as ${format.toUpperCase()}`);
    } catch (error) {
      toast.error(`Failed to export ${format.toUpperCase()} report`);
    } finally {
      setExporting(false);
    }
  };

  const { departments: dynamicBranches } = useDepartments();

  const availableBranches = user?.role === 'hod' 
    ? dynamicBranches.filter(b => b.value === user.department)
    : dynamicBranches;

  // Fetch HOD Detailed Analysis
  const fetchDetailedAnalysis = async () => {
    setAnalysisLoading(true);
    try {
      const response = await hodReportsAPI.getDetailedAnalysis({
        from_date: format(analysisFromDate, 'yyyy-MM-dd'),
        to_date: format(analysisToDate, 'yyyy-MM-dd'),
      });
      setDetailedAnalysis(response.data);
    } catch (error) {
      toast.error('Failed to fetch detailed analysis');
    } finally {
      setAnalysisLoading(false);
    }
  };

  // Fetch Date-wise Subject Attendance
  const fetchDatewiseAttendance = async () => {
    setDatewiseLoading(true);
    try {
      const params = {
        from_date: format(datewiseFromDate, 'yyyy-MM-dd'),
        to_date: format(datewiseToDate, 'yyyy-MM-dd'),
      };
      if (datewiseBranch && datewiseBranch !== 'all') params.branch = datewiseBranch;
      else if (user?.role === 'hod') params.branch = user.department;
      if (datewiseYear && datewiseYear !== 'all') params.year = parseInt(datewiseYear);
      if (datewiseDivision && datewiseDivision !== 'all') params.division = datewiseDivision;
      const response = await hodReportsAPI.getDatewiseSubjectAttendance(params);
      setDatewiseData(response.data);
    } catch (error) {
      toast.error('Failed to fetch date-wise attendance');
    } finally {
      setDatewiseLoading(false);
    }
  };

  const fetchSyllabusReport = async () => {
    setSyllabusLoading(true);
    try {
      const params = { group_by: sylGroupBy };
      if (sylBranch && sylBranch !== 'all') params.branch = sylBranch;
      else if (user?.role === 'hod') params.branch = user.department;
      if (sylYear && sylYear !== 'all') params.year = parseInt(sylYear);
      if (sylDivision && sylDivision !== 'all') params.division = sylDivision;
      const res = await syllabusAPI.getCompletionReport(params);
      setSyllabusReport(res.data);
    } catch { toast.error('Failed to fetch syllabus report'); }
    finally { setSyllabusLoading(false); }
  };



  return (
    <div className="space-y-6 animate-fade-in" data-testid="reports-page">
      <div>
        <h1 className="font-heading text-2xl font-bold text-stone-800">Attendance Reports</h1>
        <p className="text-stone-500">Generate daily, weekly, and monthly attendance reports</p>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            <div>
              <Label className="text-xs">Report Type</Label>
              <Select value={reportType} onValueChange={setReportType}>
                <SelectTrigger data-testid="report-type-select">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="daily">Daily Report</SelectItem>
                  <SelectItem value="weekly">Weekly Report</SelectItem>
                  <SelectItem value="monthly">Monthly Report</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label className="text-xs">Branch</Label>
              <Select value={filterBranch} onValueChange={setFilterBranch}>
                <SelectTrigger data-testid="report-branch-select">
                  <SelectValue placeholder="All Branches" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Branches</SelectItem>
                  {availableBranches.map((b) => (
                    <SelectItem key={b.value} value={b.value}>{b.value}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label className="text-xs">Year</Label>
              <Select value={filterYear} onValueChange={setFilterYear}>
                <SelectTrigger data-testid="report-year-select">
                  <SelectValue placeholder="All Years" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Years</SelectItem>
                  {YEARS.map((y) => (
                    <SelectItem key={y.value} value={y.value.toString()}>{y.label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label className="text-xs">Division</Label>
              <Select value={filterDivision} onValueChange={setFilterDivision}>
                <SelectTrigger data-testid="report-division-select">
                  <SelectValue placeholder="All Divisions" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Divisions</SelectItem>
                  {DIVISIONS.map((d) => (
                    <SelectItem key={d} value={d}>Division {d}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="flex items-end">
              <Button
                onClick={fetchReport}
                className="w-full bg-[#A81818] hover:bg-[#8B1414]"
                disabled={loading}
                data-testid="generate-report-btn"
              >
                {loading ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Generating...
                  </>
                ) : (
                  <>
                    <BarChart3 className="mr-2 h-4 w-4" />
                    Generate Report
                  </>
                )}
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Report Summary */}
      {report && (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
            <Card className="stat-card">
              <CardContent className="p-4">
                <p className="text-sm text-stone-500">Report Period</p>
                <p className="text-lg font-semibold capitalize">{report.report_type}</p>
                <p className="text-xs text-stone-400 mt-1">
                  {new Date(report.from_date + 'T00:00:00').toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })} to {new Date(report.to_date + 'T00:00:00').toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })}
                </p>
              </CardContent>
            </Card>
            <Card className="stat-card">
              <CardContent className="p-4">
                <p className="text-sm text-stone-500">Total Records</p>
                <p className="text-2xl font-bold text-stone-800">{report.summary.total}</p>
              </CardContent>
            </Card>
            <Card className="stat-card">
              <CardContent className="p-4">
                <p className="text-sm text-stone-500">Present</p>
                <p className="text-2xl font-bold text-emerald-600">{report.summary.present}</p>
              </CardContent>
            </Card>
            <Card className="stat-card">
              <CardContent className="p-4">
                <p className="text-sm text-stone-500">Overall Percentage</p>
                <p className={`text-2xl font-bold ${getAttendanceColor(report.summary.percentage)}`}>
                  {report.summary.percentage}%
                </p>
              </CardContent>
            </Card>
          </div>

          {/* Export Buttons */}
          <Card>
            <CardContent className="p-4">
              <div className="flex flex-wrap items-center gap-4">
                <span className="text-sm font-medium text-stone-600">Export Report:</span>
                <Button
                  variant="outline"
                  onClick={() => handleExport('pdf')}
                  disabled={exporting}
                  className="border-red-500 text-red-600 hover:bg-red-50"
                  data-testid="export-pdf-btn"
                >
                  <FileText className="mr-2 h-4 w-4" />
                  {exporting ? 'Exporting...' : 'Download PDF'}
                </Button>
                <Button
                  variant="outline"
                  onClick={() => handleExport('excel')}
                  disabled={exporting}
                  className="border-green-600 text-green-600 hover:bg-green-50"
                  data-testid="export-excel-btn"
                >
                  <FileSpreadsheet className="mr-2 h-4 w-4" />
                  {exporting ? 'Exporting...' : 'Download Excel'}
                </Button>
              </div>
            </CardContent>
          </Card>

          {/* Report Table */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileText className="h-5 w-5 text-[#A81818]" />
                Student-wise Attendance ({report.report.length})
              </CardTitle>
            </CardHeader>
            <CardContent>
              {report.report.length > 0 ? (
                <div className="overflow-x-auto">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>#</TableHead>
                        <TableHead>Roll</TableHead>
                        <TableHead>Enrollment</TableHead>
                        <TableHead>Name</TableHead>
                        <TableHead>Branch</TableHead>
                        <TableHead>Year</TableHead>
                        <TableHead>Division</TableHead>
                        <TableHead className="text-center">Present</TableHead>
                        <TableHead className="text-center">Absent</TableHead>
                        <TableHead className="text-center">Total</TableHead>
                        <TableHead className="text-right">Percentage</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {report.report.map((student, index) => (
                        <TableRow key={student.student_id} className="table-row-hover">
                          <TableCell className="text-stone-500">{index + 1}</TableCell>
                          <TableCell className="font-semibold">{student.roll_number || '-'}</TableCell>
                          <TableCell className="font-medium">{student.enrollment_no}</TableCell>
                          <TableCell>{student.student_name}</TableCell>
                          <TableCell>{student.branch}</TableCell>
                          <TableCell>Year {student.year}</TableCell>
                          <TableCell>Div {student.division}</TableCell>
                          <TableCell className="text-center text-emerald-600">{student.present}</TableCell>
                          <TableCell className="text-center text-red-600">{student.absent}</TableCell>
                          <TableCell className="text-center">{student.total}</TableCell>
                          <TableCell className="text-right">
                            <span className={`font-semibold ${getAttendanceColor(student.percentage)}`}>
                              {student.percentage}%
                            </span>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              ) : (
                <div className="text-center py-12 text-stone-500">
                  <BarChart3 className="h-12 w-12 mx-auto mb-3 opacity-50" />
                  <p>No attendance data found for the selected criteria</p>
                </div>
              )}
            </CardContent>
          </Card>
        </>
      )}

      {!report && !loading && (
        <Card>
          <CardContent className="py-12">
            <div className="text-center text-stone-500">
              <BarChart3 className="h-12 w-12 mx-auto mb-3 opacity-50" />
              <p>Select filters and click "Generate Report" to view attendance data</p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Low Attendance Alerts Section */}
      <Card className="border-l-4 border-l-amber-500">
        <CardHeader>
          <CardTitle className="font-heading text-lg flex items-center gap-2">
            <AlertTriangle className="h-5 w-5 text-amber-500" />
            Low Attendance Alerts
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex flex-wrap items-end gap-4 mb-4">
            <div className="w-32">
              <Label className="text-xs">Threshold (%)</Label>
              <Input
                type="number"
                min="1"
                max="100"
                value={threshold}
                onChange={(e) => setThreshold(e.target.value)}
                data-testid="threshold-input"
              />
            </div>
            <Button
              onClick={fetchLowAttendance}
              variant="outline"
              className="border-amber-500 text-amber-600 hover:bg-amber-50"
              disabled={loadingAlerts}
              data-testid="fetch-alerts-btn"
            >
              {loadingAlerts ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Loading...
                </>
              ) : (
                <>
                  <AlertTriangle className="mr-2 h-4 w-4" />
                  Find At-Risk Students
                </>
              )}
            </Button>
          </div>

          {lowAttendance && (
            <>
              <p className="text-sm text-stone-500 mb-3">
                Found <span className="font-semibold text-amber-600">{lowAttendance.total_at_risk}</span> students 
                with attendance below <span className="font-semibold">{lowAttendance.threshold}%</span>
              </p>
              
              {lowAttendance.at_risk_students.length > 0 ? (
                <div className="overflow-x-auto max-h-96">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>#</TableHead>
                        <TableHead>Roll</TableHead>
                        <TableHead>Enrollment</TableHead>
                        <TableHead>Name</TableHead>
                        <TableHead>Branch</TableHead>
                        <TableHead>Year</TableHead>
                        <TableHead className="text-center">Present</TableHead>
                        <TableHead className="text-center">Absent</TableHead>
                        <TableHead className="text-right">Attendance</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {lowAttendance.at_risk_students.map((student, index) => (
                        <TableRow key={student.id} className="bg-amber-50/50">
                          <TableCell>{index + 1}</TableCell>
                          <TableCell className="font-semibold">{student.roll_number || '-'}</TableCell>
                          <TableCell className="font-medium">{student.enrollment_no}</TableCell>
                          <TableCell>{student.name}</TableCell>
                          <TableCell>{student.department}</TableCell>
                          <TableCell>Year {student.year}</TableCell>
                          <TableCell className="text-center text-emerald-600">{student.present}</TableCell>
                          <TableCell className="text-center text-red-600">{student.absent}</TableCell>
                          <TableCell className="text-right">
                            <span className="font-semibold text-red-600">
                              {student.attendance_percentage}%
                            </span>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              ) : (
                <p className="text-center py-6 text-emerald-600">
                  No students found with attendance below {lowAttendance.threshold}%
                </p>
              )}
            </>
          )}
        </CardContent>
      </Card>

      {/* HOD Detailed Attendance Analysis */}
      {isHOD && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <BarChart3 className="h-5 w-5 text-[#A81818]" />
              Detailed Attendance Analysis
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Date Range Selection */}
            <div className="flex flex-wrap gap-4 items-end">
              <div>
                <Label className="text-xs">From Date</Label>
                <Popover>
                  <PopoverTrigger asChild>
                    <Button variant="outline" className="w-40 justify-start">
                      <CalendarIcon className="mr-2 h-4 w-4" />
                      {format(analysisFromDate, 'dd MMM yyyy')}
                    </Button>
                  </PopoverTrigger>
                  <PopoverContent className="w-auto p-0"><Calendar mode="single" selected={analysisFromDate} onSelect={(d) => d && setAnalysisFromDate(d)} initialFocus /></PopoverContent>
                </Popover>
              </div>
              <div>
                <Label className="text-xs">To Date</Label>
                <Popover>
                  <PopoverTrigger asChild>
                    <Button variant="outline" className="w-40 justify-start">
                      <CalendarIcon className="mr-2 h-4 w-4" />
                      {format(analysisToDate, 'dd MMM yyyy')}
                    </Button>
                  </PopoverTrigger>
                  <PopoverContent className="w-auto p-0"><Calendar mode="single" selected={analysisToDate} onSelect={(d) => d && setAnalysisToDate(d)} initialFocus /></PopoverContent>
                </Popover>
              </div>
              <Button onClick={fetchDetailedAnalysis} disabled={analysisLoading} className="bg-[#A81818] hover:bg-[#8B1414]">
                {analysisLoading ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <BarChart3 className="h-4 w-4 mr-2" />}
                Analyze
              </Button>
            </div>

            {analysisLoading ? (
              <div className="flex items-center justify-center py-12"><div className="spinner"></div></div>
            ) : detailedAnalysis ? (
              <>
                {/* Summary Cards */}
                <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
                  <div className="p-4 bg-stone-50 rounded-lg text-center">
                    <p className="text-xs text-stone-500">Total Records</p>
                    <p className="text-xl font-bold text-stone-800">{detailedAnalysis.summary.total_records}</p>
                  </div>
                  <div className="p-4 bg-emerald-50 rounded-lg text-center">
                    <p className="text-xs text-stone-500">Present</p>
                    <p className="text-xl font-bold text-emerald-600">{detailedAnalysis.summary.total_present}</p>
                  </div>
                  <div className="p-4 bg-red-50 rounded-lg text-center">
                    <p className="text-xs text-stone-500">Absent</p>
                    <p className="text-xl font-bold text-red-600">{detailedAnalysis.summary.total_absent}</p>
                  </div>
                  <div className="p-4 bg-blue-50 rounded-lg text-center">
                    <p className="text-xs text-stone-500">Avg Attendance</p>
                    <p className={`text-xl font-bold ${getAttendanceColor(detailedAnalysis.summary.avg_attendance)}`}>{detailedAnalysis.summary.avg_attendance}%</p>
                  </div>
                  <div className="p-4 bg-purple-50 rounded-lg text-center">
                    <p className="text-xs text-stone-500">Total Students</p>
                    <p className="text-xl font-bold text-purple-600">{detailedAnalysis.summary.unique_students}</p>
                  </div>
                </div>

                {/* Theory vs Practical */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <Card className="border-l-4 border-l-[#A81818]">
                    <CardContent className="p-4">
                      <div className="flex items-center gap-2 mb-2">
                        <BookOpen className="h-5 w-5 text-[#A81818]" />
                        <span className="font-semibold">Theory Attendance</span>
                      </div>
                      <div className="flex items-center justify-between">
                        <span className="text-sm text-stone-500">{detailedAnalysis.theory_vs_practical.theory.present} / {detailedAnalysis.theory_vs_practical.theory.total}</span>
                        <span className={`text-lg font-bold ${getAttendanceColor(detailedAnalysis.theory_vs_practical.theory.percentage)}`}>
                          {detailedAnalysis.theory_vs_practical.theory.percentage}%
                        </span>
                      </div>
                      <Progress value={detailedAnalysis.theory_vs_practical.theory.percentage} className="mt-2 h-2" />
                    </CardContent>
                  </Card>
                  <Card className="border-l-4 border-l-amber-500">
                    <CardContent className="p-4">
                      <div className="flex items-center gap-2 mb-2">
                        <Beaker className="h-5 w-5 text-amber-500" />
                        <span className="font-semibold">Practical Attendance</span>
                      </div>
                      <div className="flex items-center justify-between">
                        <span className="text-sm text-stone-500">{detailedAnalysis.theory_vs_practical.practical.present} / {detailedAnalysis.theory_vs_practical.practical.total}</span>
                        <span className={`text-lg font-bold ${getAttendanceColor(detailedAnalysis.theory_vs_practical.practical.percentage)}`}>
                          {detailedAnalysis.theory_vs_practical.practical.percentage}%
                        </span>
                      </div>
                      <Progress value={detailedAnalysis.theory_vs_practical.practical.percentage} className="mt-2 h-2" />
                    </CardContent>
                  </Card>
                </div>

                {/* Tabbed Analysis */}
                <Tabs value={analysisTab} onValueChange={setAnalysisTab}>
                  <TabsList className="grid grid-cols-3 w-full max-w-md">
                    <TabsTrigger value="class">Class-wise</TabsTrigger>
                    <TabsTrigger value="subject">Subject-wise</TabsTrigger>
                    <TabsTrigger value="student">Student-wise</TabsTrigger>
                  </TabsList>

                  <TabsContent value="class" className="mt-4">
                    <div className="overflow-x-auto">
                      <Table>
                        <TableHeader>
                          <TableRow>
                            <TableHead>Class</TableHead>
                            <TableHead className="text-center">Total</TableHead>
                            <TableHead className="text-center">Theory %</TableHead>
                            <TableHead className="text-center">Practical %</TableHead>
                            <TableHead className="text-center">Overall %</TableHead>
                            <TableHead className="text-center">Export</TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {detailedAnalysis.class_wise?.map((cls) => (
                            <TableRow key={cls.class_name}>
                              <TableCell className="font-medium">{cls.branch} Y{cls.year} Div {cls.division}</TableCell>
                              <TableCell className="text-center">{cls.total}</TableCell>
                              <TableCell className="text-center">
                                <span className={getAttendanceColor(cls.theory_percentage)}>{cls.theory_percentage}%</span>
                              </TableCell>
                              <TableCell className="text-center">
                                <span className={getAttendanceColor(cls.practical_percentage)}>{cls.practical_percentage}%</span>
                              </TableCell>
                              <TableCell className="text-center">
                                <span className={`font-bold ${getAttendanceColor(cls.percentage)}`}>{cls.percentage}%</span>
                              </TableCell>
                              <TableCell className="text-center">
                                <div className="flex gap-1 justify-center">
                                  <Button
                                    variant="outline"
                                    size="sm"
                                    className="h-7 px-2 text-xs"
                                    onClick={async () => {
                                      try {
                                        const blob = await hodReportsAPI.exportMonthlyReport({
                                          from_date: format(analysisFromDate, 'yyyy-MM-dd'),
                                          to_date: format(analysisToDate, 'yyyy-MM-dd'),
                                          branch: cls.branch,
                                          year: cls.year,
                                          division: cls.division,
                                          export_format: 'excel'
                                        });
                                        const url = window.URL.createObjectURL(blob);
                                        const a = document.createElement('a');
                                        a.href = url;
                                        a.download = `Monthly_Attendance_${cls.branch}_Y${cls.year}_${cls.division}.xlsx`;
                                        a.click();
                                        toast.success('Excel downloaded');
                                      } catch (e) { toast.error('Export failed'); }
                                    }}
                                  >
                                    <FileSpreadsheet className="h-3 w-3 mr-1" />
                                    Excel
                                  </Button>
                                  <Button
                                    variant="outline"
                                    size="sm"
                                    className="h-7 px-2 text-xs"
                                    onClick={async () => {
                                      try {
                                        const blob = await hodReportsAPI.exportMonthlyReport({
                                          from_date: format(analysisFromDate, 'yyyy-MM-dd'),
                                          to_date: format(analysisToDate, 'yyyy-MM-dd'),
                                          branch: cls.branch,
                                          year: cls.year,
                                          division: cls.division,
                                          export_format: 'pdf'
                                        });
                                        const url = window.URL.createObjectURL(blob);
                                        const a = document.createElement('a');
                                        a.href = url;
                                        a.download = `Monthly_Attendance_${cls.branch}_Y${cls.year}_${cls.division}.pdf`;
                                        a.click();
                                        toast.success('PDF downloaded');
                                      } catch (e) { toast.error('Export failed'); }
                                    }}
                                  >
                                    <FileText className="h-3 w-3 mr-1" />
                                    PDF
                                  </Button>
                                </div>
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </div>
                  </TabsContent>

                  <TabsContent value="subject" className="mt-4">
                    <div className="overflow-x-auto">
                      <Table>
                        <TableHeader>
                          <TableRow>
                            <TableHead>Subject</TableHead>
                            <TableHead>Type</TableHead>
                            <TableHead className="text-center">Present</TableHead>
                            <TableHead className="text-center">Absent</TableHead>
                            <TableHead className="text-center">Total</TableHead>
                            <TableHead className="text-right">%</TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {detailedAnalysis.subject_wise?.map((subj) => (
                            <TableRow key={subj.subject_id}>
                              <TableCell className="font-medium">{subj.subject_name}</TableCell>
                              <TableCell>
                                <Badge variant="outline" className={subj.subject_type === 'practical' ? 'border-amber-400 text-amber-600' : 'border-red-400 text-red-600'}>
                                  {subj.subject_type}
                                </Badge>
                              </TableCell>
                              <TableCell className="text-center text-emerald-600">{subj.present}</TableCell>
                              <TableCell className="text-center text-red-600">{subj.absent}</TableCell>
                              <TableCell className="text-center">{subj.total}</TableCell>
                              <TableCell className="text-right">
                                <span className={`font-bold ${getAttendanceColor(subj.percentage)}`}>{subj.percentage}%</span>
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </div>
                  </TabsContent>

                  <TabsContent value="student" className="mt-4">
                    <div className="overflow-x-auto max-h-96 overflow-y-auto">
                      <Table>
                        <TableHeader>
                          <TableRow>
                            <TableHead>#</TableHead>
                            <TableHead>Roll No</TableHead>
                            <TableHead>Name</TableHead>
                            <TableHead>Class</TableHead>
                            <TableHead className="text-center">Theory %</TableHead>
                            <TableHead className="text-center">Practical %</TableHead>
                            <TableHead className="text-center">Overall %</TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {detailedAnalysis.student_wise?.slice().sort((a, b) => {
                            const ra = parseInt(a.roll_number) || 0;
                            const rb = parseInt(b.roll_number) || 0;
                            return ra - rb;
                          }).slice(0, 50).map((student, idx) => (
                            <TableRow key={student.student_id} className={student.percentage < 75 ? 'bg-amber-50' : ''}>
                              <TableCell>{idx + 1}</TableCell>
                              <TableCell className="font-medium">{student.roll_number || student.enrollment_no}</TableCell>
                              <TableCell>{student.student_name}</TableCell>
                              <TableCell className="text-xs text-stone-500">{student.class}</TableCell>
                              <TableCell className="text-center">
                                <span className={getAttendanceColor(student.theory_percentage)}>{student.theory_percentage}%</span>
                              </TableCell>
                              <TableCell className="text-center">
                                <span className={getAttendanceColor(student.practical_percentage)}>{student.practical_percentage}%</span>
                              </TableCell>
                              <TableCell className="text-center">
                                <span className={`font-bold ${getAttendanceColor(student.percentage)}`}>{student.percentage}%</span>
                                {student.percentage < 75 && <AlertTriangle className="inline ml-1 h-4 w-4 text-amber-500" />}
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </div>
                    {detailedAnalysis.student_wise?.length > 50 && (
                      <p className="text-xs text-stone-400 text-center mt-2">Showing first 50 students sorted by roll number</p>
                    )}
                  </TabsContent>
                </Tabs>
              </>
            ) : (
              <div className="text-center py-8 text-stone-500">
                <BarChart3 className="h-12 w-12 mx-auto mb-3 opacity-50" />
                <p>Select date range and click "Analyze" to view detailed breakdown</p>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Date-wise Subject Attendance */}
      {isHOD && (
        <Card data-testid="datewise-subject-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <CalendarIcon className="h-5 w-5 text-[#A81818]" />
              Date-wise Subject Attendance
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap gap-3 items-end">
              {user?.role !== 'hod' && (
                <div className="w-36">
                  <Label className="text-xs">Branch</Label>
                  <Select value={datewiseBranch} onValueChange={setDatewiseBranch}>
                    <SelectTrigger data-testid="datewise-branch"><SelectValue placeholder="Branch" /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">All</SelectItem>
                      {availableBranches.map((b) => <SelectItem key={b.value} value={b.value}>{b.value}</SelectItem>)}
                    </SelectContent>
                  </Select>
                </div>
              )}
              <div className="w-24">
                <Label className="text-xs">Year</Label>
                <Select value={datewiseYear} onValueChange={setDatewiseYear}>
                  <SelectTrigger data-testid="datewise-year"><SelectValue placeholder="Year" /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All</SelectItem>
                    {YEARS.map((y) => <SelectItem key={y.value} value={y.value.toString()}>{y.label}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <div className="w-24">
                <Label className="text-xs">Division</Label>
                <Select value={datewiseDivision} onValueChange={setDatewiseDivision}>
                  <SelectTrigger data-testid="datewise-division"><SelectValue placeholder="Div" /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All</SelectItem>
                    {DIVISIONS.map((d) => <SelectItem key={d} value={d}>{d}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label className="text-xs">From</Label>
                <Popover>
                  <PopoverTrigger asChild>
                    <Button variant="outline" className="w-36 justify-start text-sm">
                      <CalendarIcon className="mr-2 h-3 w-3" />
                      {format(datewiseFromDate, 'dd MMM yyyy')}
                    </Button>
                  </PopoverTrigger>
                  <PopoverContent className="w-auto p-0"><Calendar mode="single" selected={datewiseFromDate} onSelect={(d) => d && setDatewiseFromDate(d)} initialFocus /></PopoverContent>
                </Popover>
              </div>
              <div>
                <Label className="text-xs">To</Label>
                <Popover>
                  <PopoverTrigger asChild>
                    <Button variant="outline" className="w-36 justify-start text-sm">
                      <CalendarIcon className="mr-2 h-3 w-3" />
                      {format(datewiseToDate, 'dd MMM yyyy')}
                    </Button>
                  </PopoverTrigger>
                  <PopoverContent className="w-auto p-0"><Calendar mode="single" selected={datewiseToDate} onSelect={(d) => d && setDatewiseToDate(d)} initialFocus /></PopoverContent>
                </Popover>
              </div>
              <Button onClick={fetchDatewiseAttendance} disabled={datewiseLoading} className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="fetch-datewise-btn">
                {datewiseLoading ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <CalendarIcon className="h-4 w-4 mr-2" />}
                Fetch
              </Button>
            </div>

            {datewiseLoading ? (
              <div className="flex items-center justify-center py-12"><Loader2 className="h-8 w-8 animate-spin text-[#A81818]" /></div>
            ) : datewiseData?.dates?.length > 0 ? (
              <>
                {/* Summary */}
                <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
                  <div className="p-3 bg-stone-50 rounded-lg text-center">
                    <p className="text-xs text-stone-500">Total Days</p>
                    <p className="text-lg font-bold text-stone-800">{datewiseData.summary.total_dates}</p>
                  </div>
                  <div className="p-3 bg-stone-50 rounded-lg text-center">
                    <p className="text-xs text-stone-500">Total Records</p>
                    <p className="text-lg font-bold text-stone-800">{datewiseData.summary.total_records}</p>
                  </div>
                  <div className="p-3 bg-emerald-50 rounded-lg text-center">
                    <p className="text-xs text-stone-500">Present</p>
                    <p className="text-lg font-bold text-emerald-600">{datewiseData.summary.total_present}</p>
                  </div>
                  <div className="p-3 bg-red-50 rounded-lg text-center">
                    <p className="text-xs text-stone-500">Absent</p>
                    <p className="text-lg font-bold text-red-600">{datewiseData.summary.total_absent}</p>
                  </div>
                  <div className="p-3 bg-blue-50 rounded-lg text-center">
                    <p className="text-xs text-stone-500">Overall %</p>
                    <p className={`text-lg font-bold ${getAttendanceColor(datewiseData.summary.overall_percentage)}`}>{datewiseData.summary.overall_percentage}%</p>
                  </div>
                </div>

                {/* Date-wise Table */}
                <div className="overflow-x-auto border rounded-lg">
                  <Table>
                    <TableHeader>
                      <TableRow className="bg-stone-50">
                        <TableHead className="text-xs font-bold sticky left-0 bg-stone-50 z-10 min-w-[100px]">Date</TableHead>
                        {datewiseData.subjects?.map((s) => (
                          <TableHead key={s.id} className="text-xs text-center min-w-[90px]" title={s.name}>
                            <div>{s.name.length > 12 ? s.name.slice(0, 12) + '..' : s.name}</div>
                            <Badge variant="outline" className={`text-[9px] mt-0.5 ${s.type === 'practical' ? 'border-amber-400 text-amber-600' : 'border-stone-300 text-stone-500'}`}>{s.type === 'practical' ? 'Prac' : 'Th'}</Badge>
                          </TableHead>
                        ))}
                        <TableHead className="text-xs text-center font-bold min-w-[70px]">Day %</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {datewiseData.dates.map((day) => {
                        const subjMap = {};
                        day.subjects.forEach(s => { subjMap[s.subject_id] = s; });
                        return (
                          <TableRow key={day.date}>
                            <TableCell className="text-xs font-medium sticky left-0 bg-white z-10 whitespace-nowrap">
                              {new Date(day.date + 'T00:00:00').toLocaleDateString('en-IN', { day: '2-digit', month: 'short', weekday: 'short' })}
                            </TableCell>
                            {datewiseData.subjects?.map((s) => {
                              const data = subjMap[s.id];
                              if (!data) return <TableCell key={s.id} className="text-center text-xs text-stone-300">-</TableCell>;
                              return (
                                <TableCell key={s.id} className="text-center text-xs" data-testid={`datewise-cell-${day.date}-${s.id}`}>
                                  <span className="text-emerald-600 font-medium">{data.present}</span>
                                  <span className="text-stone-400">/</span>
                                  <span className="text-stone-600">{data.total}</span>
                                  <div className={`text-[10px] font-semibold ${getAttendanceColor(data.percentage)}`}>{data.percentage}%</div>
                                </TableCell>
                              );
                            })}
                            <TableCell className="text-center text-xs">
                              <span className={`font-bold ${getAttendanceColor(day.day_percentage)}`}>{day.day_percentage}%</span>
                            </TableCell>
                          </TableRow>
                        );
                      })}
                    </TableBody>
                  </Table>
                </div>
              </>
            ) : datewiseData ? (
              <div className="text-center py-8 text-stone-500">
                <CalendarIcon className="h-12 w-12 mx-auto mb-3 opacity-50" />
                <p>No attendance data found for the selected criteria</p>
              </div>
            ) : (
              <div className="text-center py-8 text-stone-500">
                <CalendarIcon className="h-12 w-12 mx-auto mb-3 opacity-50" />
                <p>Select class filters and date range, then click "Fetch" to view date-wise subject attendance</p>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Syllabus Completion Report */}
      {isHOD && (
        <Card data-testid="syllabus-report-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <BookOpen className="h-5 w-5 text-[#A81818]" />
              Syllabus Completion Report
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap gap-3 items-end">
              {/* Group By */}
              <div className="w-32">
                <Label className="text-xs">Group By</Label>
                <Select value={sylGroupBy} onValueChange={setSylGroupBy}>
                  <SelectTrigger data-testid="syl-groupby"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="staff">Staff-wise</SelectItem>
                    <SelectItem value="class">Class-wise</SelectItem>
                    <SelectItem value="department">Department-wise</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              {user?.role !== 'hod' && (
                <div className="w-36">
                  <Label className="text-xs">Branch</Label>
                  <Select value={sylBranch} onValueChange={setSylBranch}>
                    <SelectTrigger data-testid="syl-branch"><SelectValue placeholder="All" /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="all">All</SelectItem>
                      {availableBranches.map(b => <SelectItem key={b.value} value={b.value}>{b.value}</SelectItem>)}
                    </SelectContent>
                  </Select>
                </div>
              )}
              <div className="w-24">
                <Label className="text-xs">Year</Label>
                <Select value={sylYear} onValueChange={setSylYear}>
                  <SelectTrigger data-testid="syl-year"><SelectValue placeholder="All" /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All</SelectItem>
                    {YEARS.map(y => <SelectItem key={y.value} value={y.value.toString()}>{y.label}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <div className="w-24">
                <Label className="text-xs">Division</Label>
                <Select value={sylDivision} onValueChange={setSylDivision}>
                  <SelectTrigger data-testid="syl-division"><SelectValue placeholder="All" /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All</SelectItem>
                    {DIVISIONS.map(d => <SelectItem key={d} value={d}>{d}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <Button onClick={fetchSyllabusReport} disabled={syllabusLoading} className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="fetch-syl-report-btn">
                {syllabusLoading ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <BookOpen className="h-4 w-4 mr-2" />}
                Fetch Report
              </Button>
            </div>

            {syllabusLoading ? (
              <div className="flex justify-center py-12"><Loader2 className="h-8 w-8 animate-spin text-[#A81818]" /></div>
            ) : syllabusReport?.report?.length > 0 ? (
              <div className="space-y-4">
                {/* Summary */}
                <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
                  <div className="p-3 bg-stone-50 rounded-lg text-center">
                    <p className="text-xs text-stone-500">Plans</p>
                    <p className="text-lg font-bold text-stone-800">{syllabusReport.summary.total_plans}</p>
                  </div>
                  <div className="p-3 bg-blue-50 rounded-lg text-center">
                    <p className="text-xs text-stone-500">Theory Avg</p>
                    <p className={`text-lg font-bold ${getAttendanceColor(syllabusReport.summary.avg_theory)}`}>{syllabusReport.summary.avg_theory}%</p>
                  </div>
                  <div className="p-3 bg-amber-50 rounded-lg text-center">
                    <p className="text-xs text-stone-500">Practical Avg</p>
                    <p className={`text-lg font-bold ${getAttendanceColor(syllabusReport.summary.avg_practical)}`}>{syllabusReport.summary.avg_practical}%</p>
                  </div>
                  <div className="p-3 bg-emerald-50 rounded-lg text-center">
                    <p className="text-xs text-stone-500">On Track</p>
                    <p className="text-lg font-bold text-emerald-600">{syllabusReport.summary.on_track}</p>
                  </div>
                  <div className="p-3 bg-red-50 rounded-lg text-center">
                    <p className="text-xs text-stone-500">Behind</p>
                    <p className="text-lg font-bold text-red-600">{syllabusReport.summary.behind}</p>
                  </div>
                </div>

                {/* Report Table */}
                <div className="overflow-x-auto border rounded-lg">
                  <Table>
                    <TableHeader>
                      <TableRow className="bg-stone-50">
                        <TableHead className="text-xs font-bold">
                          {sylGroupBy === 'staff' ? 'Lecturer' : sylGroupBy === 'class' ? 'Class' : 'Department'}
                        </TableHead>
                        <TableHead className="text-xs text-center">Subjects</TableHead>
                        <TableHead className="text-xs text-center">Theory %</TableHead>
                        <TableHead className="text-xs text-center">Practical %</TableHead>
                        <TableHead className="text-xs text-center">Overall %</TableHead>
                        <TableHead className="text-xs text-center">Status</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {syllabusReport.report.map((item, i) => (
                        <React.Fragment key={i}>
                          <TableRow className="hover:bg-stone-50">
                            <TableCell className="text-sm font-medium">
                              {sylGroupBy === 'staff' ? item.lecturer_name : sylGroupBy === 'class' ? item.class_label : item.department}
                              {sylGroupBy === 'department' && <span className="text-xs text-stone-400 ml-1">({item.lecturer_count} staff)</span>}
                            </TableCell>
                            <TableCell className="text-sm text-center">{item.subjects?.length || 0}</TableCell>
                            <TableCell className="text-center">
                              <div className="flex items-center gap-2 justify-center">
                                <Progress value={item.avg_theory} className="w-16 h-1.5" />
                                <span className={`text-xs font-medium ${getAttendanceColor(item.avg_theory)}`}>{item.avg_theory}%</span>
                              </div>
                            </TableCell>
                            <TableCell className="text-center">
                              <div className="flex items-center gap-2 justify-center">
                                <Progress value={item.avg_practical} className="w-16 h-1.5" />
                                <span className={`text-xs font-medium ${getAttendanceColor(item.avg_practical)}`}>{item.avg_practical}%</span>
                              </div>
                            </TableCell>
                            <TableCell className="text-center">
                              <span className={`text-sm font-bold ${getAttendanceColor(item.avg_overall)}`}>{item.avg_overall}%</span>
                            </TableCell>
                            <TableCell className="text-center">
                              {item.subjects && (
                                <div className="flex gap-1 justify-center">
                                  {item.subjects.filter(s => s.status === 'on_track').length > 0 && <Badge className="bg-emerald-100 text-emerald-700 text-[10px]">{item.subjects.filter(s => s.status === 'on_track').length}</Badge>}
                                  {item.subjects.filter(s => s.status === 'slightly_behind').length > 0 && <Badge className="bg-amber-100 text-amber-700 text-[10px]">{item.subjects.filter(s => s.status === 'slightly_behind').length}</Badge>}
                                  {item.subjects.filter(s => s.status === 'behind').length > 0 && <Badge className="bg-red-100 text-red-700 text-[10px]">{item.subjects.filter(s => s.status === 'behind').length}</Badge>}
                                </div>
                              )}
                            </TableCell>
                          </TableRow>
                          {/* Subject details under each group */}
                          {item.subjects?.map((s, j) => (
                            <TableRow key={`${i}-${j}`} className="bg-stone-50/50">
                              <TableCell className="text-xs pl-8 text-stone-600">
                                {s.subject_name}
                                {sylGroupBy !== 'staff' && <span className="text-stone-400 ml-1">({s.lecturer_name})</span>}
                                {sylGroupBy === 'staff' && <span className="text-stone-400 ml-1">(Y{s.year} {s.division})</span>}
                              </TableCell>
                              <TableCell></TableCell>
                              <TableCell className="text-center text-xs">
                                <span className={getAttendanceColor(s.theory_pct)}>{s.theory_completed}/{s.theory_total} ({s.theory_pct}%)</span>
                              </TableCell>
                              <TableCell className="text-center text-xs">
                                <span className={getAttendanceColor(s.practical_pct)}>{s.practical_completed}/{s.practical_total} ({s.practical_pct}%)</span>
                              </TableCell>
                              <TableCell className="text-center text-xs font-medium">
                                <span className={getAttendanceColor(s.overall_pct)}>{s.overall_pct}%</span>
                              </TableCell>
                              <TableCell className="text-center">
                                <Badge className={`text-[9px] ${s.status === 'on_track' ? 'bg-emerald-100 text-emerald-700' : s.status === 'slightly_behind' ? 'bg-amber-100 text-amber-700' : 'bg-red-100 text-red-700'}`}>
                                  {s.status === 'on_track' ? 'On Track' : s.status === 'slightly_behind' ? 'Slightly Behind' : 'Behind'}
                                </Badge>
                              </TableCell>
                            </TableRow>
                          ))}
                        </React.Fragment>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              </div>
            ) : syllabusReport ? (
              <div className="text-center py-8 text-stone-500">
                <BookOpen className="h-12 w-12 mx-auto mb-3 opacity-50" />
                <p>No syllabus plans found for the selected filters</p>
              </div>
            ) : (
              <div className="text-center py-8 text-stone-500">
                <BookOpen className="h-12 w-12 mx-auto mb-3 opacity-50" />
                <p>Select filters and click "Fetch Report" to view syllabus completion data</p>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Day-wise Attendance Register */}
      <DaywiseRegister />
    </div>
  );
}
