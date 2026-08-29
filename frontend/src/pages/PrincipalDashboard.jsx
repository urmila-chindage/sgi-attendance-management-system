import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { dashboardAPI, syllabusAPI } from '../lib/api';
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
  Users, GraduationCap, BookOpen, CheckCircle2, Calendar, TrendingUp,
  Loader2, BookMarked, AlertTriangle, ChevronRight,
} from 'lucide-react';
import { BRANCHES, YEARS, DIVISIONS, getAttendanceColor } from '../lib/utils';
import { useDepartments } from '../hooks/useDepartments';
import { useNavigate } from 'react-router-dom';

const BAR_COLORS = ['#A81818', '#2563eb', '#059669', '#d97706', '#7c3aed', '#0891b2'];

export default function PrincipalDashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [syllabusData, setSyllabusData] = useState(null);
  const [syllabusLoading, setSyllabusLoading] = useState(false);
  const [sylFilter, setSylFilter] = useState({ branch: '', year: '', division: '' });

  const isSuperAdmin = user?.role === 'super_admin';
  const roleTitle = isSuperAdmin ? 'Super Admin' : 'Principal';
  const { departments: dynamicBranches } = useDepartments();

  const fetchStats = async () => {
    try {
      const res = await dashboardAPI.getStats();
      setStats(res.data);
    } catch (e) { console.error(e); }
    finally { setLoading(false); }
  };

  const fetchSyllabus = useCallback(async () => {
    setSyllabusLoading(true);
    try {
      const params = {};
      if (sylFilter.branch && sylFilter.branch !== 'all') params.branch = sylFilter.branch;
      if (sylFilter.year && sylFilter.year !== 'all') params.year = parseInt(sylFilter.year);
      if (sylFilter.division && sylFilter.division !== 'all') params.division = sylFilter.division;
      const res = await syllabusAPI.getDashboardOverview(params);
      setSyllabusData(res.data);
    } catch { /* silent */ }
    finally { setSyllabusLoading(false); }
  }, [sylFilter]);

  useEffect(() => { fetchStats(); }, []);
  useEffect(() => { fetchSyllabus(); }, [fetchSyllabus]);

  if (loading) return <div className="flex items-center justify-center h-64"><Loader2 className="h-8 w-8 animate-spin text-[#A81818]" /></div>;

  const statCards = [
    { title: 'Total Students', value: stats?.total_students || 0, icon: GraduationCap, color: 'text-emerald-600', bg: 'bg-emerald-50' },
    { title: 'Total Lecturers', value: stats?.total_lecturers || 0, icon: Users, color: 'text-blue-600', bg: 'bg-blue-50' },
    { title: 'Total Classes', value: stats?.total_classes || 0, icon: BookOpen, color: 'text-purple-600', bg: 'bg-purple-50' },
    { title: "Today's Attendance", value: `${stats?.today_attendance_percentage || 0}%`, icon: CheckCircle2, color: 'text-[#A81818]', bg: 'bg-red-50' },
  ];

  const branchChartData = (stats?.branches || []).map((b, i) => ({
    name: b.name.length > 8 ? b.name.slice(0, 8) + '.' : b.name,
    fullName: b.name,
    students: b.students,
    attendance: b.attendance_percentage,
    fill: BAR_COLORS[i % BAR_COLORS.length],
  }));

  const statusColor = (s) => s === 'on_track' ? 'bg-emerald-100 text-emerald-700' : s === 'slightly_behind' ? 'bg-amber-100 text-amber-700' : 'bg-red-100 text-red-700';
  const statusLabel = (s) => s === 'on_track' ? 'On Track' : s === 'slightly_behind' ? 'Slightly Behind' : 'Behind';

  return (
    <div className="space-y-6 animate-fade-in" data-testid="principal-dashboard">
      {/* Welcome Banner */}
      <div className={`rounded-xl p-5 sm:p-6 text-white ${isSuperAdmin ? 'bg-gradient-to-r from-stone-800 to-stone-900' : 'bg-gradient-to-r from-[#A81818] to-[#7a1010]'}`}>
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <h1 className="font-heading text-xl sm:text-2xl font-bold">Welcome, {roleTitle}</h1>
            <p className="text-white/70 text-sm mt-0.5">
              {isSuperAdmin ? 'Full system access' : 'Institute monitoring dashboard'}
            </p>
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

      {/* Branch-wise Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Branch Students Chart */}
        <Card>
          <CardHeader className="p-4 pb-2">
            <CardTitle className="text-base flex items-center gap-2"><TrendingUp className="h-4 w-4 text-[#A81818]" /> Branch-wise Students</CardTitle>
          </CardHeader>
          <CardContent className="p-4 pt-0">
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={branchChartData} margin={{ top: 5, right: 5, bottom: 5, left: -10 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e7e5e4" />
                  <XAxis dataKey="name" tick={{ fontSize: 10 }} angle={-30} textAnchor="end" height={45} />
                  <YAxis tick={{ fontSize: 10 }} width={30} />
                  <Tooltip content={({ active, payload }) => {
                    if (!active || !payload?.length) return null;
                    const d = payload[0].payload;
                    return <div className="bg-white border rounded-lg shadow-lg p-2 text-xs"><p className="font-semibold">{d.fullName}</p><p>{d.students} students</p></div>;
                  }} />
                  <Bar dataKey="students" radius={[4, 4, 0, 0]} maxBarSize={40}>
                    {branchChartData.map((e, i) => <Cell key={i} fill={e.fill} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        {/* Branch Attendance Overview */}
        <Card>
          <CardHeader className="p-4 pb-2">
            <CardTitle className="text-base flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-[#A81818]" /> Branch-wise Attendance</CardTitle>
          </CardHeader>
          <CardContent className="p-4 pt-0">
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={branchChartData} layout="vertical" margin={{ top: 5, right: 30, left: 5, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e7e5e4" />
                  <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 10 }} />
                  <YAxis type="category" dataKey="name" width={70} tick={{ fontSize: 10 }} />
                  <Tooltip content={({ active, payload }) => {
                    if (!active || !payload?.length) return null;
                    const d = payload[0].payload;
                    return <div className="bg-white border rounded-lg shadow-lg p-2 text-xs"><p className="font-semibold">{d.fullName}</p><p>Attendance: <strong>{d.attendance}%</strong></p><p>{d.students} students</p></div>;
                  }} />
                  <Bar dataKey="attendance" radius={[0, 4, 4, 0]} maxBarSize={24}>
                    {branchChartData.map((e, i) => (
                      <Cell key={i} fill={e.attendance >= 75 ? '#059669' : e.attendance >= 60 ? '#d97706' : e.attendance > 0 ? '#dc2626' : '#d6d3d1'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
            {branchChartData.every(b => b.attendance === 0) && (
              <p className="text-xs text-stone-400 text-center mt-1">No attendance recorded today yet</p>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Branch Attendance Detail Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        {(stats?.branches || []).map((b, i) => (
          <Card key={i} className="border-t-2 hover:shadow-md transition-shadow" style={{ borderTopColor: BAR_COLORS[i % BAR_COLORS.length] }}>
            <CardContent className="p-3 text-center">
              <p className="text-xs text-stone-500 truncate">{b.name}</p>
              <p className={`text-xl font-bold mt-1 ${getAttendanceColor(b.attendance_percentage)}`}>
                {b.attendance_percentage > 0 ? `${b.attendance_percentage}%` : '--'}
              </p>
              <p className="text-[10px] text-stone-400">{b.students} students</p>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Syllabus Completion Overview */}
      <Card data-testid="syllabus-overview-card">
        <CardHeader className="p-4 pb-2">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <CardTitle className="text-base flex items-center gap-2">
              <BookMarked className="h-4 w-4 text-[#A81818]" /> Syllabus Completion Overview
            </CardTitle>
            <div className="flex gap-2 flex-wrap">
              <Select value={sylFilter.branch} onValueChange={(v) => setSylFilter(p => ({ ...p, branch: v }))}>
                <SelectTrigger className="w-32 h-8 text-xs" data-testid="syl-branch-filter"><SelectValue placeholder="All Branches" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Branches</SelectItem>
                  {dynamicBranches.map(b => <SelectItem key={b.value} value={b.value}>{b.value}</SelectItem>)}
                </SelectContent>
              </Select>
              <Select value={sylFilter.year} onValueChange={(v) => setSylFilter(p => ({ ...p, year: v }))}>
                <SelectTrigger className="w-28 h-8 text-xs" data-testid="syl-year-filter"><SelectValue placeholder="All Years" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Years</SelectItem>
                  {YEARS.map(y => <SelectItem key={y.value} value={y.value.toString()}>Year {y.value}</SelectItem>)}
                </SelectContent>
              </Select>
              <Select value={sylFilter.division} onValueChange={(v) => setSylFilter(p => ({ ...p, division: v }))}>
                <SelectTrigger className="w-24 h-8 text-xs" data-testid="syl-div-filter"><SelectValue placeholder="All Div" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All</SelectItem>
                  {DIVISIONS.map(d => <SelectItem key={d} value={d}>{d}</SelectItem>)}
                </SelectContent>
              </Select>
              <Button variant="outline" size="sm" className="h-8 text-xs" onClick={() => navigate('/syllabus')}>
                Full View <ChevronRight className="h-3 w-3 ml-1" />
              </Button>
            </div>
          </div>
        </CardHeader>
        <CardContent className="p-4 pt-2">
          {syllabusLoading ? (
            <div className="flex justify-center py-8"><Loader2 className="h-6 w-6 animate-spin text-[#A81818]" /></div>
          ) : syllabusData?.summary?.total_plans > 0 ? (
            <div className="space-y-4">
              {/* Summary Row */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div className="p-3 bg-stone-50 rounded-lg text-center">
                  <p className="text-xs text-stone-500">Total Plans</p>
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

              {/* Division-wise Summary */}
              {syllabusData.divisions?.length > 0 && (
                <div className="overflow-x-auto">
                  <Table>
                    <TableHeader>
                      <TableRow className="bg-stone-50">
                        <TableHead className="text-xs">Class</TableHead>
                        <TableHead className="text-xs text-center">Subjects</TableHead>
                        <TableHead className="text-xs text-center">Theory %</TableHead>
                        <TableHead className="text-xs text-center">Practical %</TableHead>
                        <TableHead className="text-xs text-center">Overall %</TableHead>
                        <TableHead className="text-xs text-center">Status</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {syllabusData.divisions.map((d, i) => (
                        <TableRow key={i}>
                          <TableCell className="text-sm font-medium">{d.branch} Y{d.year} {d.division}</TableCell>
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
              <div className="space-y-2 max-h-72 overflow-y-auto">
                {syllabusData.subjects?.map((s, i) => (
                  <div key={i} className="flex items-center gap-3 p-2.5 rounded-lg border hover:bg-stone-50 transition-colors">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <p className="text-sm font-medium text-stone-800 truncate">{s.subject_name}</p>
                        <Badge className={`text-[9px] ${statusColor(s.status)}`}>{statusLabel(s.status)}</Badge>
                      </div>
                      <p className="text-[11px] text-stone-500">{s.lecturer_name} | {s.branch} Y{s.year} {s.division}</p>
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
                        <p className="text-[10px] text-stone-400 text-center mt-0.5">{s.overall_pct}% done</p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="text-center py-8 text-stone-400">
              <BookMarked className="h-12 w-12 mx-auto mb-2 opacity-30" />
              <p className="text-sm">No syllabus plans found for the selected filters</p>
              <p className="text-xs mt-1">Lecturers need to create syllabus plans first</p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Staff Accountability — dept & class wise */}
      <StaffAccountability />

      {/* Staff Compliance */}
      <StaffComplianceDashboard />
    </div>
  );
}
