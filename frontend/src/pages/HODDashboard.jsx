import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { dashboardAPI, userAPI, classAPI, syllabusAPI } from '../lib/api';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { Button } from '../components/ui/button';
import { Progress } from '../components/ui/progress';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '../components/ui/select';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '../components/ui/table';
import StaffComplianceDashboard from '../components/StaffComplianceDashboard';
import StaffAccountability from '../components/StaffAccountability';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell,
} from 'recharts';
import {
  Users, GraduationCap, BookOpen, CheckCircle2, Calendar,
  Loader2, BookMarked, ChevronRight, AlertTriangle,
} from 'lucide-react';
import { YEARS, DIVISIONS, getAttendanceColor } from '../lib/utils';
import { useNavigate } from 'react-router-dom';

export default function HODDashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);
  const [students, setStudents] = useState([]);
  const [lecturers, setLecturers] = useState([]);
  const [classes, setClasses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [syllabusData, setSyllabusData] = useState(null);
  const [syllabusLoading, setSyllabusLoading] = useState(false);
  const [sylYear, setSylYear] = useState('');
  const [sylDiv, setSylDiv] = useState('');

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    try {
      const [statsRes, studentsRes, lecturersRes, classesRes] = await Promise.all([
        dashboardAPI.getStats(),
        userAPI.getUsers({ role: 'student' }),
        userAPI.getUsers({ role: 'lecturer' }),
        classAPI.getClasses(),
      ]);
      setStats(statsRes.data);
      setStudents(studentsRes.data);
      setLecturers(lecturersRes.data);
      setClasses(classesRes.data);
    } catch (e) { console.error(e); }
    finally { setLoading(false); }
  };

  const fetchSyllabus = useCallback(async () => {
    setSyllabusLoading(true);
    try {
      const params = {};
      if (sylYear && sylYear !== 'all') params.year = parseInt(sylYear);
      if (sylDiv && sylDiv !== 'all') params.division = sylDiv;
      const res = await syllabusAPI.getDashboardOverview(params);
      setSyllabusData(res.data);
    } catch { /* silent */ }
    finally { setSyllabusLoading(false); }
  }, [sylYear, sylDiv]);

  useEffect(() => { fetchSyllabus(); }, [fetchSyllabus]);

  if (loading) return <div className="flex items-center justify-center h-64"><Loader2 className="h-8 w-8 animate-spin text-amber-500" /></div>;

  const studentsByYear = [1, 2, 3].map(yr => ({
    year: `Year ${yr}`,
    count: students.filter(s => s.year === yr).length,
  }));

  const statCards = [
    { title: 'Dept Students', value: students.length, icon: GraduationCap, color: 'text-emerald-600', bg: 'bg-emerald-50' },
    { title: 'Dept Lecturers', value: lecturers.length, icon: Users, color: 'text-blue-600', bg: 'bg-blue-50' },
    { title: 'Total Classes', value: classes.length, icon: BookOpen, color: 'text-purple-600', bg: 'bg-purple-50' },
    { title: "Today's Attendance", value: `${stats?.today_attendance_percentage || 0}%`, icon: CheckCircle2, color: 'text-[#A81818]', bg: 'bg-red-50' },
  ];

  const statusColor = (s) => s === 'on_track' ? 'bg-emerald-100 text-emerald-700' : s === 'slightly_behind' ? 'bg-amber-100 text-amber-700' : 'bg-red-100 text-red-700';
  const statusLabel = (s) => s === 'on_track' ? 'On Track' : s === 'slightly_behind' ? 'Slightly Behind' : 'Behind';

  return (
    <div className="space-y-6 animate-fade-in" data-testid="hod-dashboard">
      {/* Welcome Banner */}
      <div className="bg-gradient-to-r from-amber-600 to-amber-700 rounded-xl p-5 sm:p-6 text-white">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <h1 className="font-heading text-xl sm:text-2xl font-bold">HOD - {user?.department}</h1>
            <p className="text-white/70 text-sm mt-0.5">Department management dashboard</p>
          </div>
          <div className="flex items-center gap-2 bg-white/10 rounded-lg px-3 py-1.5 text-xs sm:text-sm w-fit">
            <Calendar className="h-4 w-4" />
            {new Date().toLocaleDateString('en-IN', { weekday: 'short', day: '2-digit', month: 'short', year: 'numeric' })}
          </div>
        </div>
      </div>

      {/* Stat Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        {statCards.map((s, i) => (
          <Card key={i} className="hover:shadow-md transition-shadow" data-testid={`stat-card-${i}`}>
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs text-stone-500">{s.title}</p>
                  <p className="text-2xl font-bold text-stone-800 mt-0.5">{s.value}</p>
                </div>
                <div className={`p-2.5 rounded-xl ${s.bg}`}><s.icon className={`h-5 w-5 ${s.color}`} /></div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Students by Year */}
        <Card>
          <CardHeader className="p-4 pb-2">
            <CardTitle className="text-base flex items-center gap-2"><GraduationCap className="h-4 w-4 text-amber-500" /> Students by Year</CardTitle>
          </CardHeader>
          <CardContent className="p-4 pt-0">
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={studentsByYear}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e7e5e4" />
                  <XAxis dataKey="year" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#d97706" radius={[4, 4, 0, 0]} name="Students" maxBarSize={50} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        {/* Classes Overview with REAL data */}
        <Card>
          <CardHeader className="p-4 pb-2">
            <CardTitle className="text-base flex items-center gap-2"><BookOpen className="h-4 w-4 text-amber-500" /> Classes Overview</CardTitle>
          </CardHeader>
          <CardContent className="p-4 pt-0">
            <div className="space-y-2.5 max-h-52 overflow-y-auto">
              {classes.map((cls, i) => {
                const clsStudents = students.filter(s => s.year === cls.year && s.division === cls.division);
                return (
                  <div key={i} className="flex items-center justify-between p-2.5 bg-stone-50 rounded-lg">
                    <div>
                      <p className="font-medium text-stone-800 text-sm">Y{cls.year} - Div {cls.division}</p>
                      <p className="text-xs text-stone-500">{clsStudents.length} students</p>
                    </div>
                    <Badge variant="outline" className="text-xs">{cls.student_count || clsStudents.length}</Badge>
                  </div>
                );
              })}
              {classes.length === 0 && <p className="text-center text-stone-400 py-6 text-sm">No classes found</p>}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Syllabus Completion Overview */}
      <Card data-testid="hod-syllabus-overview">
        <CardHeader className="p-4 pb-2">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <CardTitle className="text-base flex items-center gap-2">
              <BookMarked className="h-4 w-4 text-amber-500" /> Syllabus Completion - {user?.department}
            </CardTitle>
            <div className="flex gap-2">
              <Select value={sylYear} onValueChange={setSylYear}>
                <SelectTrigger className="w-28 h-8 text-xs" data-testid="hod-syl-year"><SelectValue placeholder="All Years" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Years</SelectItem>
                  {YEARS.map(y => <SelectItem key={y.value} value={y.value.toString()}>Year {y.value}</SelectItem>)}
                </SelectContent>
              </Select>
              <Select value={sylDiv} onValueChange={setSylDiv}>
                <SelectTrigger className="w-24 h-8 text-xs" data-testid="hod-syl-div"><SelectValue placeholder="All Div" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All</SelectItem>
                  {DIVISIONS.map(d => <SelectItem key={d} value={d}>{d}</SelectItem>)}
                </SelectContent>
              </Select>
              <Button variant="outline" size="sm" className="h-8 text-xs" onClick={() => navigate('/syllabus')}>
                Details <ChevronRight className="h-3 w-3 ml-1" />
              </Button>
            </div>
          </div>
        </CardHeader>
        <CardContent className="p-4 pt-2">
          {syllabusLoading ? (
            <div className="flex justify-center py-8"><Loader2 className="h-6 w-6 animate-spin text-amber-500" /></div>
          ) : syllabusData?.summary?.total_plans > 0 ? (
            <div className="space-y-4">
              {/* Summary */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div className="p-3 bg-stone-50 rounded-lg text-center">
                  <p className="text-xs text-stone-500">Plans</p>
                  <p className="text-xl font-bold text-stone-800">{syllabusData.summary.total_plans}</p>
                </div>
                <div className="p-3 bg-emerald-50 rounded-lg text-center">
                  <p className="text-xs text-stone-500">On Track</p>
                  <p className="text-xl font-bold text-emerald-600">{syllabusData.summary.on_track}</p>
                </div>
                <div className="p-3 bg-amber-50 rounded-lg text-center">
                  <p className="text-xs text-stone-500">Slightly Behind</p>
                  <p className="text-xl font-bold text-amber-600">{syllabusData.summary.slightly_behind}</p>
                </div>
                <div className="p-3 bg-red-50 rounded-lg text-center">
                  <p className="text-xs text-stone-500">Behind</p>
                  <p className="text-xl font-bold text-red-600">{syllabusData.summary.behind}</p>
                </div>
              </div>

              {/* Division-wise table */}
              {syllabusData.divisions?.length > 0 && (
                <div className="overflow-x-auto">
                  <Table>
                    <TableHeader>
                      <TableRow className="bg-stone-50">
                        <TableHead className="text-xs">Division</TableHead>
                        <TableHead className="text-xs text-center">Subjects</TableHead>
                        <TableHead className="text-xs text-center">Theory</TableHead>
                        <TableHead className="text-xs text-center">Practical</TableHead>
                        <TableHead className="text-xs text-center">Overall</TableHead>
                        <TableHead className="text-xs text-center">Status</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {syllabusData.divisions.map((d, i) => (
                        <TableRow key={i}>
                          <TableCell className="text-sm font-medium">Y{d.year} {d.division}</TableCell>
                          <TableCell className="text-sm text-center">{d.total_subjects}</TableCell>
                          <TableCell className="text-center">
                            <div className="flex items-center gap-2 justify-center">
                              <Progress value={d.avg_theory_pct} className="w-16 h-1.5" />
                              <span className={`text-xs font-medium ${getAttendanceColor(d.avg_theory_pct)}`}>{d.avg_theory_pct}%</span>
                            </div>
                          </TableCell>
                          <TableCell className="text-center">
                            <div className="flex items-center gap-2 justify-center">
                              <Progress value={d.avg_practical_pct} className="w-16 h-1.5" />
                              <span className={`text-xs font-medium ${getAttendanceColor(d.avg_practical_pct)}`}>{d.avg_practical_pct}%</span>
                            </div>
                          </TableCell>
                          <TableCell className="text-center">
                            <span className={`text-sm font-bold ${getAttendanceColor(d.avg_overall_pct)}`}>{d.avg_overall_pct}%</span>
                          </TableCell>
                          <TableCell className="text-center">
                            <div className="flex gap-1 justify-center">
                              {d.on_track > 0 && <Badge className="bg-emerald-100 text-emerald-700 text-[10px]">{d.on_track}</Badge>}
                              {d.slightly_behind > 0 && <Badge className="bg-amber-100 text-amber-700 text-[10px]">{d.slightly_behind}</Badge>}
                              {d.behind > 0 && <Badge className="bg-red-100 text-red-700 text-[10px]">{d.behind}</Badge>}
                            </div>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              )}

              {/* Subject-level Detail */}
              <div className="space-y-2 max-h-64 overflow-y-auto">
                {syllabusData.subjects?.map((s, i) => (
                  <div key={i} className="flex items-center gap-3 p-2.5 rounded-lg border hover:bg-stone-50 transition-colors">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <p className="text-sm font-medium text-stone-800 truncate">{s.subject_name}</p>
                        <Badge className={`text-[9px] ${statusColor(s.status)}`}>{statusLabel(s.status)}</Badge>
                      </div>
                      <p className="text-[11px] text-stone-500">{s.lecturer_name} | Y{s.year} {s.division}</p>
                    </div>
                    <div className="flex items-center gap-3 shrink-0">
                      <div className="text-center w-14">
                        <p className="text-[10px] text-stone-400">Theory</p>
                        <p className={`text-sm font-bold ${getAttendanceColor(s.theory_pct)}`}>{s.theory_pct}%</p>
                      </div>
                      <div className="text-center w-14">
                        <p className="text-[10px] text-stone-400">Practical</p>
                        <p className={`text-sm font-bold ${getAttendanceColor(s.practical_pct)}`}>{s.practical_pct}%</p>
                      </div>
                      <div className="w-20">
                        <Progress value={s.overall_pct} className="h-2" />
                        <p className="text-[10px] text-stone-400 text-center mt-0.5">{s.overall_pct}%</p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="text-center py-8 text-stone-400">
              <BookMarked className="h-12 w-12 mx-auto mb-2 opacity-30" />
              <p className="text-sm">No syllabus plans found</p>
              <p className="text-xs mt-1">Lecturers need to create syllabus plans first</p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Staff Accountability (dept-scoped) */}
      <StaffAccountability />

      {/* Staff Compliance */}
      <StaffComplianceDashboard />

      {/* Lecturers */}
      <Card>
        <CardHeader className="p-4 pb-2">
          <CardTitle className="text-base flex items-center gap-2"><Users className="h-4 w-4 text-amber-500" /> Department Lecturers</CardTitle>
        </CardHeader>
        <CardContent className="p-4 pt-0">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {lecturers.slice(0, 9).map((lec, i) => (
              <div key={i} className="flex items-center gap-3 p-2.5 bg-stone-50 rounded-lg">
                <div className="h-9 w-9 rounded-full bg-amber-100 flex items-center justify-center shrink-0">
                  <span className="text-amber-700 font-semibold text-sm">{lec.name?.charAt(0) || 'L'}</span>
                </div>
                <div className="min-w-0">
                  <p className="font-medium text-stone-800 text-sm truncate">{lec.name}</p>
                  <p className="text-xs text-stone-500 truncate">{lec.email}</p>
                </div>
              </div>
            ))}
            {lecturers.length === 0 && <p className="text-center text-stone-400 py-6 text-sm col-span-full">No lecturers found</p>}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
