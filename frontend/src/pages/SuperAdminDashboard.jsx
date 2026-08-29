import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { executiveAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Badge } from '../components/ui/badge';
import { Progress } from '../components/ui/progress';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '../components/ui/table';
import {
  Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogFooter,
} from '../components/ui/dialog';
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger,
} from '../components/ui/dropdown-menu';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Cell, PieChart, Pie, Area, AreaChart,
} from 'recharts';
import {
  Loader2, Building2, GraduationCap, Users, BookOpen, Calendar, TrendingUp,
  Download, RotateCcw, AlertTriangle, CheckCircle2, Clock, Shield,
  Server, Layers, BookMarked, FileJson, FileSpreadsheet, ChevronDown,
  ClipboardCheck, Sparkles,
  RefreshCw,
} from 'lucide-react';
import { getAttendanceColor } from '../lib/utils';
import StaffAccountability from '../components/StaffAccountability';
import ClassAttendanceDetail from '../components/ClassAttendanceDetail';

const COLORS = ['#A81818', '#2563eb', '#059669', '#d97706', '#7c3aed', '#0891b2', '#db2777', '#65a30d'];

export default function SuperAdminDashboard() {
  const { user, selectedVertical: authVertical, setSelectedVertical: setAuthVertical } = useAuth();
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedVertical, setSelectedVertical] = useState(authVertical);
  const [verticalStats, setVerticalStats] = useState(null);
  const [trends, setTrends] = useState(null);
  const [classAtt, setClassAtt] = useState(null);
  const [attDate, setAttDate] = useState(new Date().toISOString().split('T')[0]);
  const [syllabusOv, setSyllabusOv] = useState(null);
  const [defaulters, setDefaulters] = useState(null);
  const [aiInsights, setAiInsights] = useState(null);
  const [aiLoading, setAiLoading] = useState(false);
  const [vLoading, setVLoading] = useState(false);
  const [resetDialog, setResetDialog] = useState({ open: false, vertical: null });
  const [resetConfirm, setResetConfirm] = useState('');
  const [resetting, setResetting] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const res = await executiveAPI.getAllVerticalsSummary();
        setSummary(res.data);
        // Auto-select first vertical if none selected
        const vList = res.data?.verticals || [];
        if (vList.length > 0) {
          const initialVid = authVertical || vList[0].id;
          setAuthVertical(initialVid);
          loadVerticalDetail(initialVid);
        }
      } catch { toast.error('Failed to load dashboard'); }
      finally { setLoading(false); }
    })();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const loadVerticalDetail = useCallback(async (vid, date) => {
    setVLoading(true);
    setSelectedVertical(vid);
    setAuthVertical(vid);  // Sync with global context
    setAiInsights(null);
    try {
      const [statsRes, trendsRes, classRes, sylRes, defRes] = await Promise.all([
        executiveAPI.getVerticalStats(vid, date),
        executiveAPI.getAttendanceTrends(vid, 7),
        executiveAPI.getClassAttendance(vid, date),
        executiveAPI.getSyllabusOverview(vid),
        executiveAPI.getDefaulterStaff(vid, 7),
      ]);
      setVerticalStats(statsRes.data);
      setTrends(trendsRes.data);
      setClassAtt(classRes.data);
      setSyllabusOv(sylRes.data);
      setDefaulters(defRes.data);
    } catch { toast.error('Failed to load vertical details'); }
    finally { setVLoading(false); }
  }, []);

  const changeAttDate = (date) => {
    setAttDate(date);
    if (selectedVertical) loadVerticalDetail(selectedVertical, date);
  };

  const loadAIInsights = async () => {
    if (!selectedVertical) return;
    setAiLoading(true);
    try {
      const res = await executiveAPI.getAIInsights(selectedVertical);
      setAiInsights(res.data);
    } catch { toast.error('Failed to generate AI insights'); }
    finally { setAiLoading(false); }
  };

  const handleBackup = async (vid, name, format = 'json') => {
    try {
      const res = format === 'csv' ? await executiveAPI.backupVerticalCSV(vid) : await executiveAPI.backupVertical(vid);
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement('a'); a.href = url;
      a.download = `backup_${name.replace(/ /g, '_')}_${new Date().toISOString().slice(0, 10)}.${format}`;
      a.click(); window.URL.revokeObjectURL(url);
      toast.success(`${format.toUpperCase()} backup downloaded`);
    } catch { toast.error('Backup failed'); }
  };

  const handleReset = async () => {
    if (!resetDialog.vertical) return;
    setResetting(true);
    try {
      const res = await executiveAPI.resetVertical(resetDialog.vertical.id, { confirm: resetConfirm });
      toast.success(res.data.message);
      setResetDialog({ open: false, vertical: null }); setResetConfirm('');
      setSelectedVertical(null); setVerticalStats(null);
      const sRes = await executiveAPI.getAllVerticalsSummary();
      setSummary(sRes.data);
    } catch (e) { toast.error(e.response?.data?.detail || 'Reset failed'); }
    finally { setResetting(false); }
  };

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="h-8 w-8 animate-spin text-[#A81818]" /></div>;

  const gt = summary?.grand_totals || {};
  const verticals = summary?.verticals || [];
  const pieData = verticals.filter(v => v.students > 0).map((v, i) => ({
    name: v.short_name || v.name, fullName: v.name, value: v.students, fill: COLORS[i % COLORS.length],
  }));

  return (
    <div className="space-y-5 animate-fade-in" data-testid="super-admin-dashboard">
      {/* Header */}
      <div className="bg-gradient-to-r from-stone-800 to-stone-900 rounded-xl p-5 text-white">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <div>
            <h1 className="font-heading text-xl sm:text-2xl font-bold flex items-center gap-2"><Shield className="h-6 w-6" /> Welcome, {user?.name || 'Super Admin'}</h1>
            <p className="text-white/60 text-sm mt-0.5">Institute Command Center &middot; Sanjay Ghodawat Institute</p>
          </div>
          <div className="flex items-center gap-2 bg-white/10 rounded-lg px-3 py-1.5 text-xs">
            <Calendar className="h-4 w-4" />
            {new Date().toLocaleDateString('en-IN', { weekday: 'short', day: '2-digit', month: 'short', year: 'numeric' })}
          </div>
        </div>
      </div>

      {/* Grand Totals */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        {[
          { title: 'Total Students', value: gt.students, icon: GraduationCap, color: 'text-emerald-600', bg: 'bg-emerald-50' },
          { title: 'Total Staff', value: gt.lecturers, icon: Users, color: 'text-blue-600', bg: 'bg-blue-50' },
          { title: 'Departments', value: gt.departments, icon: Building2, color: 'text-purple-600', bg: 'bg-purple-50' },
          { title: 'Institutes', value: gt.verticals, icon: Layers, color: 'text-[#A81818]', bg: 'bg-red-50' },
        ].map((s, i) => (
          <Card key={i} className="hover:shadow-md transition-shadow" data-testid={`grand-stat-${i}`}>
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div><p className="text-xs text-stone-500">{s.title}</p><p className="text-2xl font-bold text-stone-800 mt-0.5">{s.value || 0}</p></div>
                <div className={`p-2.5 rounded-xl ${s.bg}`}><s.icon className={`h-5 w-5 ${s.color}`} /></div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Vertical Selector */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {pieData.length > 0 && (
          <Card>
            <CardHeader className="p-4 pb-2"><CardTitle className="text-sm flex items-center gap-2"><GraduationCap className="h-4 w-4 text-[#A81818]" /> Student Distribution</CardTitle></CardHeader>
            <CardContent className="p-3 pt-0">
              <ResponsiveContainer width="100%" height={180}>
                <PieChart>
                  <Pie data={pieData} cx="50%" cy="50%" innerRadius={40} outerRadius={70} dataKey="value" label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`} labelLine={false}>
                    {pieData.map((e, i) => <Cell key={i} fill={e.fill} />)}
                  </Pie>
                  <Tooltip formatter={(v, n, p) => [v, p.payload.fullName]} />
                </PieChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        )}
        <div className={`${pieData.length > 0 ? 'lg:col-span-2' : 'lg:col-span-3'}`}>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {verticals.map((v, i) => (
              <Card key={v.id} className={`cursor-pointer hover:shadow-lg transition-all border-l-4 ${selectedVertical === v.id ? 'ring-2 ring-[#A81818]/30 bg-stone-50' : ''}`}
                style={{ borderLeftColor: COLORS[i % COLORS.length] }}
                onClick={() => loadVerticalDetail(v.id)} data-testid={`vertical-card-${v.id}`}>
                <CardContent className="p-4">
                  <div className="flex items-center justify-between mb-2">
                    <h3 className="font-bold text-stone-800 text-sm">{v.name}</h3>
                    <Badge className={`text-[9px] ${v.is_active ? 'bg-emerald-100 text-emerald-700' : 'bg-stone-100 text-stone-500'}`}>{v.is_active ? 'Active' : 'Inactive'}</Badge>
                  </div>
                  <div className="grid grid-cols-3 gap-2 text-center">
                    <div><p className="text-lg font-bold text-stone-800">{v.students}</p><p className="text-[10px] text-stone-400">Students</p></div>
                    <div><p className="text-lg font-bold text-stone-800">{v.lecturers}</p><p className="text-[10px] text-stone-400">Staff</p></div>
                    <div><p className="text-lg font-bold text-stone-800">{v.departments}</p><p className="text-[10px] text-stone-400">Depts</p></div>
                  </div>
                  <div className="mt-2 flex items-center gap-2">
                    <p className="text-[10px] text-stone-400">Today&apos;s Attendance:</p>
                    <p className={`text-xs font-bold ${getAttendanceColor(v.today_attendance_pct)}`}>{v.today_attendance_pct > 0 ? `${v.today_attendance_pct}%` : '--'}</p>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </div>

      {/* ======== VERTICAL DETAIL ======== */}
      {selectedVertical && (
        <div className="space-y-4">
          {/* Vertical Header */}
          <div className="flex items-center justify-between flex-wrap gap-2 px-1">
            <h2 className="text-lg font-bold text-stone-800 flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-[#A81818]" />
              {verticalStats?.vertical?.name || 'Loading...'}
            </h2>
            <div className="flex gap-2">
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button variant="outline" size="sm" className="text-xs" data-testid="backup-btn">
                    <Download className="h-3.5 w-3.5 mr-1" /> Backup <ChevronDown className="h-3 w-3 ml-1" />
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end">
                  <DropdownMenuItem onClick={() => handleBackup(selectedVertical, verticalStats?.vertical?.name || '', 'json')} data-testid="backup-json-btn">
                    <FileJson className="h-4 w-4 mr-2" /> Full Backup (JSON)
                  </DropdownMenuItem>
                  <DropdownMenuItem onClick={() => handleBackup(selectedVertical, verticalStats?.vertical?.name || '', 'csv')} data-testid="backup-csv-btn">
                    <FileSpreadsheet className="h-4 w-4 mr-2" /> Users Export (CSV)
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
              <Button variant="outline" size="sm" className="text-xs border-red-300 text-red-600 hover:bg-red-50" onClick={() => setResetDialog({ open: true, vertical: verticalStats?.vertical })} data-testid="reset-btn">
                <RotateCcw className="h-3.5 w-3.5 mr-1" /> Reset
              </Button>
            </div>
          </div>

          {vLoading ? (
            <div className="flex justify-center py-12"><Loader2 className="h-8 w-8 animate-spin text-[#A81818]" /></div>
          ) : verticalStats ? (
            <Tabs defaultValue="overview">
              <TabsList className="grid w-full grid-cols-3 sm:grid-cols-6 max-w-3xl">
                <TabsTrigger value="overview" data-testid="tab-overview">Overview</TabsTrigger>
                <TabsTrigger value="staff" data-testid="tab-staff">Staff</TabsTrigger>
                <TabsTrigger value="attendance" data-testid="tab-attendance">Attendance</TabsTrigger>
                <TabsTrigger value="syllabus" data-testid="tab-syllabus">Syllabus</TabsTrigger>
                <TabsTrigger value="analytics" data-testid="tab-analytics">Trends</TabsTrigger>
                <TabsTrigger value="ai" data-testid="tab-ai">AI Insights</TabsTrigger>
              </TabsList>

              {/* ===== OVERVIEW TAB ===== */}
              <TabsContent value="overview" className="space-y-4 mt-4">
                <OverviewTab stats={verticalStats} classAtt={classAtt} attDate={attDate} onDateChange={changeAttDate} />
              </TabsContent>

              {/* ===== STAFF TAB ===== */}
              <TabsContent value="staff" className="space-y-4 mt-4">
                <StaffTab defaulters={defaulters} verticalId={selectedVertical} />
              </TabsContent>

              {/* ===== ATTENDANCE TAB ===== */}
              <TabsContent value="attendance" className="space-y-4 mt-4">
                <AttendanceTab stats={verticalStats} classAtt={classAtt} attDate={attDate} onDateChange={changeAttDate} />
              </TabsContent>

              {/* ===== SYLLABUS TAB ===== */}
              <TabsContent value="syllabus" className="space-y-4 mt-4">
                <SyllabusTab data={syllabusOv} />
              </TabsContent>

              {/* ===== TRENDS TAB ===== */}
              <TabsContent value="analytics" className="space-y-4 mt-4">
                <TrendsTab trends={trends} stats={verticalStats} />
              </TabsContent>

              {/* ===== AI INSIGHTS TAB ===== */}
              <TabsContent value="ai" className="space-y-4 mt-4">
                <AIInsightsTab insights={aiInsights} loading={aiLoading} onGenerate={loadAIInsights} />
              </TabsContent>
            </Tabs>
          ) : null}
        </div>
      )}

      {/* Reset Dialog */}
      <Dialog open={resetDialog.open} onOpenChange={(o) => { setResetDialog({ ...resetDialog, open: o }); setResetConfirm(''); }}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle className="text-red-600 flex items-center gap-2"><AlertTriangle className="h-5 w-5" /> Reset Institute Data</DialogTitle>
            <DialogDescription className="sr-only">Confirm reset of all data for this institute</DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-2">
            <div className="p-3 bg-red-50 rounded-lg border border-red-200 text-sm text-red-800">
              <p className="font-bold mb-1">WARNING: This will permanently delete:</p>
              <ul className="list-disc pl-4 space-y-0.5 text-xs">
                <li>All students and parent accounts</li>
                <li>All lecturers and HOD accounts</li>
                <li>All subjects, classes, and infrastructure</li>
                <li>All timetable and attendance data</li>
                <li>All syllabus plans and tracking data</li>
              </ul>
              <p className="mt-2 text-xs">Departments and Institute Admin accounts will be preserved.</p>
            </div>
            <div>
              <p className="text-sm mb-2">Type <strong className="text-red-600">&ldquo;{resetDialog.vertical?.name}&rdquo;</strong> to confirm:</p>
              <Input value={resetConfirm} onChange={(e) => setResetConfirm(e.target.value)} placeholder="Type institute name" data-testid="reset-confirm-input" />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setResetDialog({ open: false, vertical: null })} data-testid="cancel-reset-btn">Cancel</Button>
            <Button className="bg-red-600 hover:bg-red-700" onClick={handleReset} disabled={resetConfirm !== resetDialog.vertical?.name || resetting} data-testid="confirm-reset-btn">
              {resetting ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <RotateCcw className="h-4 w-4 mr-2" />} Reset All Data
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}


/* =============== OVERVIEW TAB =============== */
function OverviewTab({ stats, classAtt, attDate, onDateChange }) {
  const c = stats.counts;
  const today = new Date().toISOString().split('T')[0];
  const [expandedDepts, setExpandedDepts] = useState({});
  const [classDetail, setClassDetail] = useState(null);
  const toggleDept = (name) => setExpandedDepts(p => ({ ...p, [name]: !p[name] }));
  const classesFor = (deptName) => (classAtt?.classes || []).filter(cl => cl.department === deptName);
  const totals = (stats.departments || []).reduce((acc, d) => ({
    students: acc.students + (d.students || 0),
    lecturers: acc.lecturers + (d.lecturers || 0),
    subjects: acc.subjects + (d.subjects || 0),
    present: acc.present + (d.present_today || 0),
    total: acc.total + (d.total_today || 0),
  }), { students: 0, lecturers: 0, subjects: 0, present: 0, total: 0 });
  const totalPct = totals.total > 0 ? Math.round(totals.present / totals.total * 1000) / 10 : 0;
  return (
    <>
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
        {[
          { label: 'Students', value: c.students, icon: GraduationCap },
          { label: 'Staff', value: c.lecturers, icon: Users },
          { label: 'Departments', value: c.departments, icon: Building2 },
          { label: 'Subjects', value: c.subjects, icon: BookOpen },
          { label: 'Classes', value: c.classes, icon: Layers },
        ].map((s, i) => (
          <div key={i} className="p-3 bg-stone-50 rounded-lg text-center">
            <s.icon className="h-4 w-4 mx-auto text-stone-400 mb-1" />
            <p className="text-lg font-bold text-stone-800">{s.value}</p>
            <p className="text-[10px] text-stone-400">{s.label}</p>
          </div>
        ))}
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[
          { label: 'Infrastructure', value: c.infrastructure, icon: Server },
          { label: 'Syllabus Plans', value: c.syllabus_plans, icon: BookMarked },
          { label: 'Locked Timetables', value: c.locked_timetables, icon: Clock },
          { label: "Today's Att.", value: `${stats.today_attendance.percentage}%`, icon: CheckCircle2, color: getAttendanceColor(stats.today_attendance.percentage) },
        ].map((s, i) => (
          <div key={i} className="p-3 bg-stone-50 rounded-lg text-center">
            <s.icon className="h-4 w-4 mx-auto text-stone-400 mb-1" />
            <p className={`text-lg font-bold ${s.color || 'text-stone-800'}`}>{s.value}</p>
            <p className="text-[10px] text-stone-400">{s.label}</p>
          </div>
        ))}
      </div>
      {/* Department Overview Table */}
      {stats.departments?.length > 0 && (
        <Card>
          <CardHeader className="p-4 pb-2 flex flex-row items-center justify-between flex-wrap gap-2">
            <CardTitle className="text-sm">Department Overview</CardTitle>
            <div className="flex items-center gap-1.5">
              <span className="text-[10px] text-stone-400">Attendance date:</span>
              <input
                type="date"
                value={attDate}
                max={today}
                onChange={(e) => e.target.value && onDateChange(e.target.value)}
                className="h-7 text-xs border rounded-md px-2 text-stone-700"
                data-testid="overview-att-date"
              />
            </div>
          </CardHeader>
          <CardContent className="p-4 pt-0">
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow className="bg-stone-50">
                    <TableHead className="text-xs">Department</TableHead>
                    <TableHead className="text-xs text-center">HOD</TableHead>
                    <TableHead className="text-xs text-center">Students</TableHead>
                    <TableHead className="text-xs text-center">Staff</TableHead>
                    <TableHead className="text-xs text-center">Subjects</TableHead>
                    <TableHead className="text-xs text-center">Present / Students</TableHead>
                    <TableHead className="text-xs text-center">Att %</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {stats.departments.map((d, i) => {
                    const deptClasses = classesFor(d.name);
                    const isOpen = !!expandedDepts[d.name];
                    return (
                      <React.Fragment key={i}>
                        <TableRow
                          data-testid={`dept-row-${i}`}
                          className={deptClasses.length > 0 ? 'cursor-pointer hover:bg-stone-50' : ''}
                          onClick={() => deptClasses.length > 0 && toggleDept(d.name)}
                        >
                          <TableCell className="text-sm font-medium">
                            <span className="flex items-center gap-1.5">
                              {deptClasses.length > 0 && (
                                <ChevronDown className={`h-3.5 w-3.5 text-stone-400 transition-transform ${isOpen ? 'rotate-180' : ''}`} />
                              )}
                              {d.name}
                            </span>
                          </TableCell>
                          <TableCell className="text-center">
                            <Badge variant="outline" className={`text-[10px] ${d.hod_name === 'Not Assigned' ? 'text-red-500 border-red-200' : ''}`}>{d.hod_name}</Badge>
                          </TableCell>
                          <TableCell className="text-sm text-center font-medium">{d.students}</TableCell>
                          <TableCell className="text-sm text-center">{d.lecturers}</TableCell>
                          <TableCell className="text-sm text-center">{d.subjects}</TableCell>
                          <TableCell className="text-sm text-center font-medium">{d.present_today || 0}/{d.total_today || 0}</TableCell>
                          <TableCell className="text-center">
                            <span className={`text-sm font-bold ${getAttendanceColor(d.attendance_pct)}`}>{d.attendance_pct > 0 ? `${d.attendance_pct}%` : '--'}</span>
                          </TableCell>
                        </TableRow>
                        {isOpen && deptClasses.map((cl, j) => (
                          <TableRow key={`${i}-${j}`} className="bg-stone-50/60 cursor-pointer hover:bg-stone-100" data-testid={`class-row-${i}-${j}`}
                            onClick={() => setClassDetail(cl)}>
                            <TableCell className="text-xs text-stone-600 pl-10">
                              Year {cl.year || '--'}{cl.division ? ` · Div ${cl.division}` : ''}
                              <span className="ml-1 text-[10px] text-blue-500 underline">details</span>
                            </TableCell>
                            <TableCell />
                            <TableCell className="text-xs text-center">{cl.total_students}</TableCell>
                            <TableCell />
                            <TableCell />
                            <TableCell className="text-xs text-center font-medium text-blue-600 underline decoration-dotted">{cl.marked ? `${cl.present}/${cl.total_students}` : '--'}</TableCell>
                            <TableCell className="text-center">
                              <span className={`text-xs font-bold ${getAttendanceColor(cl.percentage)}`}>{cl.marked ? `${cl.percentage}%` : '--'}</span>
                            </TableCell>
                          </TableRow>
                        ))}
                      </React.Fragment>
                    );
                  })}
                  {/* Grand Total */}
                  <TableRow className="bg-stone-100 border-t-2 border-stone-300" data-testid="dept-grand-total-row">
                    <TableCell className="text-sm font-bold text-stone-800">Grand Total</TableCell>
                    <TableCell />
                    <TableCell className="text-sm text-center font-bold">{totals.students}</TableCell>
                    <TableCell className="text-sm text-center font-bold">{totals.lecturers}</TableCell>
                    <TableCell className="text-sm text-center font-bold">{totals.subjects}</TableCell>
                    <TableCell className="text-sm text-center font-bold">{totals.present}/{totals.total}</TableCell>
                    <TableCell className="text-center">
                      <span className={`text-sm font-bold ${getAttendanceColor(totalPct)}`}>{totalPct > 0 ? `${totalPct}%` : '--'}</span>
                    </TableCell>
                  </TableRow>
                </TableBody>
              </Table>
            </div>
          </CardContent>
        </Card>
      )}
      {/* Year Distribution */}
      {stats.year_distribution?.length > 0 && (
        <Card>
          <CardHeader className="p-4 pb-2"><CardTitle className="text-sm">Student Year Distribution</CardTitle></CardHeader>
          <CardContent className="p-3 pt-0">
            <ResponsiveContainer width="100%" height={140}>
              <BarChart data={stats.year_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e7e5e4" />
                <XAxis dataKey="year" tickFormatter={(v) => `Year ${v}`} tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip labelFormatter={(v) => `Year ${v}`} />
                <Bar dataKey="count" fill="#A81818" radius={[4, 4, 0, 0]} name="Students" maxBarSize={50} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      )}

      {classDetail && (
        <ClassAttendanceDetail
          department={classDetail.department}
          year={classDetail.year}
          division={classDetail.division}
          date={attDate}
          onClose={() => setClassDetail(null)}
        />
      )}
    </>
  );
}


/* =============== STAFF TAB =============== */
function StaffTab({ defaulters, verticalId }) {
  return (
    <>
      {/* Dept & class wise accountability (login + attendance filling) */}
      <StaffAccountability key={verticalId} />

      {/* Defaulter Staff (7-day) */}
      {defaulters?.defaulters?.length > 0 && (
        <Card>
          <CardHeader className="p-4 pb-2">
            <CardTitle className="text-sm flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-red-500" /> Attendance Defaulters (Last 7 Days)
            </CardTitle>
          </CardHeader>
          <CardContent className="p-4 pt-0">
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow className="bg-stone-50">
                    <TableHead className="text-xs">Name</TableHead>
                    <TableHead className="text-xs">Department</TableHead>
                    <TableHead className="text-xs text-center">Compliance</TableHead>
                    <TableHead className="text-xs text-center">Expected</TableHead>
                    <TableHead className="text-xs text-center">Marked</TableHead>
                    <TableHead className="text-xs text-center">Days Missed</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {defaulters.defaulters.slice(0, 10).map((d, i) => (
                    <TableRow key={i}>
                      <TableCell className="text-sm font-medium">{d.name}</TableCell>
                      <TableCell className="text-xs text-stone-500">{d.department}</TableCell>
                      <TableCell className="text-center">
                        <span className={`text-sm font-bold ${d.compliance_pct >= 80 ? 'text-emerald-600' : d.compliance_pct >= 50 ? 'text-amber-600' : 'text-red-600'}`}>{d.compliance_pct}%</span>
                      </TableCell>
                      <TableCell className="text-sm text-center">{d.expected}</TableCell>
                      <TableCell className="text-sm text-center">{d.marked}</TableCell>
                      <TableCell className="text-sm text-center font-medium text-red-600">{d.missed_days}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          </CardContent>
        </Card>
      )}
    </>
  );
}


/* =============== ATTENDANCE TAB =============== */
function AttendanceTab({ stats, classAtt, attDate, onDateChange }) {
  const [classDetail, setClassDetail] = useState(null);
  const today = new Date().toISOString().split('T')[0];
  if (!stats || !classAtt) return null;

  const deptChartData = (stats.departments || []).map((d, i) => ({
    name: d.name.length > 12 ? d.name.slice(0, 12) + '.' : d.name,
    fullName: d.name,
    students: d.students,
    attendance: d.attendance_pct,
    present: d.present_today || 0,
    fill: COLORS[i % COLORS.length],
  }));

  return (
    <>
      {/* Date selector */}
      <div className="flex items-center justify-end gap-1.5">
        <span className="text-[10px] text-stone-400">Attendance date:</span>
        <input
          type="date"
          value={attDate}
          max={today}
          onChange={(e) => e.target.value && onDateChange(e.target.value)}
          className="h-7 text-xs border rounded-md px-2 text-stone-700"
          data-testid="attendance-tab-date"
        />
      </div>

      {/* Today summary */}
      <div className="grid grid-cols-3 gap-3">
        <Card className="border-emerald-200">
          <CardContent className="p-3 text-center">
            <CheckCircle2 className="h-5 w-5 mx-auto text-emerald-500 mb-1" />
            <p className="text-xl font-bold text-emerald-600">{stats.today_attendance.present}</p>
            <p className="text-[10px] text-stone-400">Students Present Today</p>
          </CardContent>
        </Card>
        <Card className="border-red-200">
          <CardContent className="p-3 text-center">
            <AlertTriangle className="h-5 w-5 mx-auto text-red-400 mb-1" />
            <p className="text-xl font-bold text-red-600">{stats.today_attendance.total - stats.today_attendance.present}</p>
            <p className="text-[10px] text-stone-400">Students Absent / Unmarked</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-3 text-center">
            <TrendingUp className="h-5 w-5 mx-auto text-blue-400 mb-1" />
            <p className={`text-xl font-bold ${getAttendanceColor(stats.today_attendance.percentage)}`}>{stats.today_attendance.percentage}%</p>
            <p className="text-[10px] text-stone-400">Present of {stats.today_attendance.total} Students</p>
          </CardContent>
        </Card>
      </div>

      {/* Dept-wise attendance chart */}
      {deptChartData.length > 0 && (
        <Card>
          <CardHeader className="p-4 pb-2"><CardTitle className="text-sm">Department-wise Attendance Today</CardTitle></CardHeader>
          <CardContent className="p-3 pt-0">
            <ResponsiveContainer width="100%" height={Math.max(100, deptChartData.length * 40)}>
              <BarChart data={deptChartData} layout="vertical" margin={{ left: 10, right: 30 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e7e5e4" />
                <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 10 }} tickFormatter={(v) => `${v}%`} />
                <YAxis type="category" dataKey="name" width={120} tick={{ fontSize: 10 }} />
                <Tooltip formatter={(v) => [`${v}%`, 'Attendance']} labelFormatter={(l, p) => p?.[0]?.payload?.fullName || l} />
                <Bar dataKey="attendance" radius={[0, 4, 4, 0]} name="Att %" maxBarSize={22}>
                  {deptChartData.map((d, i) => (
                    <Cell key={i} fill={d.attendance >= 75 ? '#059669' : d.attendance >= 50 ? '#d97706' : d.attendance > 0 ? '#dc2626' : '#d6d3d1'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      )}

      {/* Class-wise attendance */}
      {classAtt?.classes?.length > 0 && (
        <Card>
          <CardHeader className="p-4 pb-2"><CardTitle className="text-sm">Class-wise Attendance — {classAtt.date || attDate}</CardTitle></CardHeader>
          <CardContent className="p-4 pt-0">
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow className="bg-stone-50">
                    <TableHead className="text-xs">Department</TableHead>
                    <TableHead className="text-xs text-center">Year</TableHead>
                    <TableHead className="text-xs text-center">Div</TableHead>
                    <TableHead className="text-xs text-center">Students</TableHead>
                    <TableHead className="text-xs text-center">Present</TableHead>
                    <TableHead className="text-xs text-center">Absent</TableHead>
                    <TableHead className="text-xs text-center">Att %</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {classAtt.classes.map((cl, i) => (
                    <TableRow key={i} className="cursor-pointer hover:bg-stone-50" onClick={() => setClassDetail(cl)} data-testid={`att-class-row-${i}`}>
                      <TableCell className="text-sm">{cl.department} <span className="text-[10px] text-blue-500 underline">details</span></TableCell>
                      <TableCell className="text-sm text-center">{cl.year || '--'}</TableCell>
                      <TableCell className="text-sm text-center">{cl.division || '--'}</TableCell>
                      <TableCell className="text-sm text-center">{cl.total_students}</TableCell>
                      <TableCell className="text-sm text-center font-medium text-emerald-600 underline decoration-dotted">{cl.marked ? cl.present : '--'}</TableCell>
                      <TableCell className="text-sm text-center font-medium text-red-600 underline decoration-dotted">{cl.marked ? cl.absent : '--'}</TableCell>
                      <TableCell className="text-center">
                        <span className={`text-sm font-bold ${getAttendanceColor(cl.percentage)}`}>{cl.percentage > 0 ? `${cl.percentage}%` : '--'}</span>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          </CardContent>
        </Card>
      )}

      {classAtt?.classes?.length === 0 && stats.today_attendance.total === 0 && (
        <div className="text-center py-8 text-stone-400">
          <ClipboardCheck className="h-12 w-12 mx-auto mb-2 opacity-30" />
          <p className="text-sm">No attendance records for today yet</p>
        </div>
      )}

      {classDetail && (
        <ClassAttendanceDetail
          department={classDetail.department}
          year={classDetail.year}
          division={classDetail.division}
          date={attDate}
          onClose={() => setClassDetail(null)}
        />
      )}
    </>
  );
}


/* =============== SYLLABUS TAB =============== */
function SyllabusTab({ data }) {
  if (!data) return null;
  if (data.summary?.total === 0) {
    return (
      <div className="text-center py-8 text-stone-400">
        <BookMarked className="h-12 w-12 mx-auto mb-2 opacity-30" />
        <p className="text-sm">No syllabus plans found for this institute</p>
      </div>
    );
  }

  return (
    <>
      {/* Summary cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="p-3 bg-stone-50 rounded-lg text-center">
          <p className="text-xs text-stone-500">Total Plans</p>
          <p className="text-xl font-bold text-stone-800">{data.summary.total}</p>
        </div>
        <div className="p-3 bg-emerald-50 rounded-lg text-center">
          <p className="text-xs text-stone-500">On Track</p>
          <p className="text-xl font-bold text-emerald-600">{data.summary.on_track}</p>
        </div>
        <div className="p-3 bg-red-50 rounded-lg text-center">
          <p className="text-xs text-stone-500">Behind</p>
          <p className="text-xl font-bold text-red-600">{data.summary.behind}</p>
        </div>
        <div className="p-3 bg-blue-50 rounded-lg text-center">
          <p className="text-xs text-stone-500">Avg Completion</p>
          <p className={`text-xl font-bold ${getAttendanceColor(data.summary.avg_completion)}`}>{data.summary.avg_completion}%</p>
        </div>
      </div>

      {/* Department-wise */}
      {data.departments?.length > 0 && (
        <Card>
          <CardHeader className="p-4 pb-2"><CardTitle className="text-sm">Department-wise Syllabus Completion</CardTitle></CardHeader>
          <CardContent className="p-4 pt-0">
            <div className="space-y-3">
              {data.departments.map((d, i) => (
                <div key={i} className="flex items-center gap-3">
                  <p className="text-sm w-40 truncate font-medium">{d.department}</p>
                  <div className="flex-1">
                    <Progress value={d.avg_completion} className="h-2.5" />
                  </div>
                  <span className={`text-sm font-bold w-12 text-right ${getAttendanceColor(d.avg_completion)}`}>{d.avg_completion}%</span>
                  <Badge variant="outline" className="text-[10px]">{d.plans} plans</Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Class-wise */}
      {data.classes?.length > 0 && (
        <Card>
          <CardHeader className="p-4 pb-2"><CardTitle className="text-sm">Class-wise Syllabus Completion</CardTitle></CardHeader>
          <CardContent className="p-4 pt-0">
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow className="bg-stone-50">
                    <TableHead className="text-xs">Department</TableHead>
                    <TableHead className="text-xs text-center">Year</TableHead>
                    <TableHead className="text-xs text-center">Division</TableHead>
                    <TableHead className="text-xs text-center">Plans</TableHead>
                    <TableHead className="text-xs text-center">Completion</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {data.classes.map((cl, i) => (
                    <TableRow key={i}>
                      <TableCell className="text-sm">{cl.department}</TableCell>
                      <TableCell className="text-sm text-center">{cl.year || '--'}</TableCell>
                      <TableCell className="text-sm text-center">{cl.division || '--'}</TableCell>
                      <TableCell className="text-sm text-center">{cl.plans}</TableCell>
                      <TableCell className="text-center">
                        <div className="flex items-center gap-2 justify-center">
                          <Progress value={cl.avg_completion} className="w-16 h-1.5" />
                          <span className={`text-xs font-bold ${getAttendanceColor(cl.avg_completion)}`}>{cl.avg_completion}%</span>
                        </div>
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
  );
}


/* =============== TRENDS TAB =============== */
function TrendsTab({ trends, stats }) {
  if (!trends) return null;

  return (
    <>
      {/* 7-Day Trend */}
      {trends.trends?.length > 0 && (
        <Card>
          <CardHeader className="p-4 pb-2"><CardTitle className="text-sm">7-Day Attendance Trend</CardTitle></CardHeader>
          <CardContent className="p-3 pt-0">
            <ResponsiveContainer width="100%" height={200}>
              <AreaChart data={trends.trends}>
                <defs>
                  <linearGradient id="trendGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#A81818" stopOpacity={0.2} />
                    <stop offset="95%" stopColor="#A81818" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e7e5e4" />
                <XAxis dataKey="day" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} tickFormatter={(v) => `${v}%`} />
                <Tooltip formatter={(v) => [`${v}%`, 'Attendance']} labelFormatter={(l, p) => p?.[0]?.payload?.date || l} />
                <Area type="monotone" dataKey="percentage" stroke="#A81818" strokeWidth={2} fill="url(#trendGrad)" dot={{ r: 3, fill: '#A81818' }} />
              </AreaChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      )}

      {/* Department Avg Attendance */}
      {trends.department_trends?.length > 0 && (
        <Card>
          <CardHeader className="p-4 pb-2"><CardTitle className="text-sm">Department Avg Attendance (7 Days)</CardTitle></CardHeader>
          <CardContent className="p-3 pt-0">
            <ResponsiveContainer width="100%" height={Math.max(100, trends.department_trends.length * 45)}>
              <BarChart data={trends.department_trends} layout="vertical" margin={{ left: 10, right: 30 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e7e5e4" />
                <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 10 }} tickFormatter={(v) => `${v}%`} />
                <YAxis type="category" dataKey="name" width={140} tick={{ fontSize: 10 }} />
                <Tooltip formatter={(v) => [`${v}%`, 'Avg Attendance']} />
                <Bar dataKey="avg_attendance" radius={[0, 4, 4, 0]} name="Avg %" maxBarSize={22}>
                  {trends.department_trends.map((d, i) => (
                    <Cell key={i} fill={d.avg_attendance >= 75 ? '#059669' : d.avg_attendance >= 50 ? '#d97706' : '#dc2626'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      )}

      {/* Quick Stats */}
      <div className="p-4 bg-stone-50 rounded-lg space-y-2">
        <p className="text-xs font-semibold text-stone-600">Quick Stats</p>
        <div className="grid grid-cols-2 gap-x-6 gap-y-1.5 text-sm">
          <div className="flex justify-between"><span className="text-stone-500">HODs Assigned</span><span className="font-medium">{stats?.counts?.hods || 0}</span></div>
          <div className="flex justify-between"><span className="text-stone-500">Feedback Active</span><Badge className={stats?.feedback_active ? 'bg-emerald-100 text-emerald-700' : 'bg-stone-100 text-stone-500'}>{stats?.feedback_active ? 'Yes' : 'No'}</Badge></div>
          <div className="flex justify-between"><span className="text-stone-500">Feedback Responses</span><span className="font-medium">{stats?.counts?.feedback_responses || 0}</span></div>
          <div className="flex justify-between"><span className="text-stone-500">Syllabus Plans</span><span className="font-medium">{stats?.counts?.syllabus_plans || 0}</span></div>
        </div>
      </div>
    </>
  );
}


/* =============== AI INSIGHTS TAB =============== */
function AIInsightsTab({ insights, loading, onGenerate }) {
  return (
    <Card>
      <CardHeader className="p-4 pb-2">
        <div className="flex items-center justify-between">
          <CardTitle className="text-sm flex items-center gap-2"><Sparkles className="h-4 w-4 text-[#A81818]" /> AI Analytics</CardTitle>
          <Button size="sm" variant="outline" className="text-xs" onClick={onGenerate} disabled={loading} data-testid="generate-ai-btn">
            {loading ? <Loader2 className="h-3.5 w-3.5 animate-spin mr-1" /> : <RefreshCw className="h-3.5 w-3.5 mr-1" />}
            {loading ? 'Analyzing...' : insights ? 'Regenerate' : 'Generate Insights'}
          </Button>
        </div>
      </CardHeader>
      <CardContent className="p-4 pt-2">
        {loading ? (
          <div className="flex flex-col items-center justify-center py-8 gap-3">
            <Loader2 className="h-8 w-8 animate-spin text-[#A81818]" />
            <p className="text-sm text-stone-500">AI is analyzing your institute data...</p>
          </div>
        ) : insights?.generated ? (
          <div className="space-y-3">
            <div className="p-4 bg-gradient-to-br from-stone-50 to-stone-100 rounded-lg border">
              <pre className="whitespace-pre-wrap text-sm text-stone-700 font-sans leading-relaxed" data-testid="ai-insights-text">{insights.insights}</pre>
            </div>
            {insights.generated_at && (
              <p className="text-[10px] text-stone-400 text-right">Generated: {new Date(insights.generated_at).toLocaleString('en-IN')}</p>
            )}
          </div>
        ) : (
          <div className="text-center py-8 text-stone-400">
            <Sparkles className="h-12 w-12 mx-auto mb-2 opacity-30" />
            <p className="text-sm">Click &quot;Generate Insights&quot; to get AI-powered analysis</p>
            <p className="text-xs mt-1">Analyzes attendance, staff activity, and trends</p>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
