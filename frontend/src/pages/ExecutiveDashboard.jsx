import React, { useState, useEffect, useCallback } from 'react';
import { executiveAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Badge } from '../components/ui/badge';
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
  BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Cell, PieChart, Pie, Area, AreaChart,
} from 'recharts';
import {
  Loader2, Building2, GraduationCap, Users, BookOpen, Calendar, TrendingUp,
  Download, RotateCcw, AlertTriangle, CheckCircle2, Clock, Shield,
  Server, Layers, BookMarked, FileJson, FileSpreadsheet, ChevronDown,
} from 'lucide-react';
import { getAttendanceColor } from '../lib/utils';

const COLORS = ['#A81818', '#2563eb', '#059669', '#d97706', '#7c3aed', '#0891b2', '#db2777', '#65a30d'];

export default function ExecutiveDashboard() {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedVertical, setSelectedVertical] = useState(null);
  const [verticalStats, setVerticalStats] = useState(null);
  const [trends, setTrends] = useState(null);
  const [vLoading, setVLoading] = useState(false);
  const [resetDialog, setResetDialog] = useState({ open: false, vertical: null });
  const [resetConfirm, setResetConfirm] = useState('');
  const [resetting, setResetting] = useState(false);

  useEffect(() => {
    const load = async () => {
      try {
        const res = await executiveAPI.getAllVerticalsSummary();
        setSummary(res.data);
      } catch { toast.error('Failed to load executive data'); }
      finally { setLoading(false); }
    };
    load();
  }, []);

  const loadVerticalDetail = useCallback(async (vid) => {
    setVLoading(true);
    setSelectedVertical(vid);
    try {
      const [statsRes, trendsRes] = await Promise.all([
        executiveAPI.getVerticalStats(vid),
        executiveAPI.getAttendanceTrends(vid, 7),
      ]);
      setVerticalStats(statsRes.data);
      setTrends(trendsRes.data);
    } catch { toast.error('Failed to load details'); }
    finally { setVLoading(false); }
  }, []);

  const handleBackup = async (vid, name, format = 'json') => {
    try {
      const res = format === 'csv'
        ? await executiveAPI.backupVerticalCSV(vid)
        : await executiveAPI.backupVertical(vid);
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement('a');
      a.href = url;
      a.download = `backup_${name.replace(/ /g, '_')}_${new Date().toISOString().slice(0, 10)}.${format}`;
      a.click();
      window.URL.revokeObjectURL(url);
      toast.success(`${format.toUpperCase()} backup downloaded for ${name}`);
    } catch { toast.error('Backup failed'); }
  };

  const handleReset = async () => {
    if (!resetDialog.vertical) return;
    setResetting(true);
    try {
      const res = await executiveAPI.resetVertical(resetDialog.vertical.id, { confirm: resetConfirm });
      toast.success(res.data.message);
      setResetDialog({ open: false, vertical: null });
      setResetConfirm('');
      setSelectedVertical(null);
      setVerticalStats(null);
      setTrends(null);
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
    <div className="space-y-6 animate-fade-in" data-testid="executive-dashboard">
      {/* Header */}
      <div className="bg-gradient-to-r from-stone-800 to-stone-900 rounded-xl p-5 sm:p-6 text-white">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <div>
            <h1 className="font-heading text-xl sm:text-2xl font-bold flex items-center gap-2"><Shield className="h-6 w-6" /> Executive Dashboard</h1>
            <p className="text-white/60 text-sm mt-0.5">Cross-institute analytics &middot; Sanjay Ghodawat Institute</p>
          </div>
          <div className="flex items-center gap-2 bg-white/10 rounded-lg px-3 py-1.5 text-xs">
            <Calendar className="h-4 w-4" />
            {new Date().toLocaleDateString('en-IN', { weekday: 'short', day: '2-digit', month: 'short', year: 'numeric' })}
          </div>
        </div>
      </div>

      {/* Grand Total Cards */}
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

      {/* Verticals Overview */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Student Distribution Pie */}
        {pieData.length > 0 && (
          <Card>
            <CardHeader className="p-4 pb-2"><CardTitle className="text-base flex items-center gap-2"><GraduationCap className="h-4 w-4 text-[#A81818]" /> Student Distribution</CardTitle></CardHeader>
            <CardContent className="p-4 pt-0">
              <ResponsiveContainer width="100%" height={200}>
                <PieChart>
                  <Pie data={pieData} cx="50%" cy="50%" innerRadius={45} outerRadius={80} dataKey="value" label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`} labelLine={false}>
                    {pieData.map((e, i) => <Cell key={i} fill={e.fill} />)}
                  </Pie>
                  <Tooltip formatter={(v, n, p) => [v, p.payload.fullName]} />
                </PieChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        )}

        {/* Vertical Cards */}
        <div className={`${pieData.length > 0 ? 'lg:col-span-2' : 'lg:col-span-3'}`}>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {verticals.map((v, i) => (
              <Card key={v.id} className={`cursor-pointer hover:shadow-lg transition-all border-l-4 ${selectedVertical === v.id ? 'ring-2 ring-[#A81818]/30' : ''}`}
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

      {/* Vertical Detail View */}
      {selectedVertical && (
        <Card data-testid="vertical-detail-card">
          <CardHeader className="p-4 pb-2">
            <div className="flex items-center justify-between flex-wrap gap-2">
              <CardTitle className="text-base flex items-center gap-2">
                <TrendingUp className="h-4 w-4 text-[#A81818]" />
                {verticalStats?.vertical?.name || 'Loading...'}
              </CardTitle>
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
          </CardHeader>
          <CardContent className="p-4 pt-2">
            {vLoading ? (
              <div className="flex justify-center py-12"><Loader2 className="h-8 w-8 animate-spin text-[#A81818]" /></div>
            ) : verticalStats ? (
              <Tabs defaultValue="overview">
                <TabsList className="grid w-full grid-cols-3 max-w-md">
                  <TabsTrigger value="overview" data-testid="tab-overview">Overview</TabsTrigger>
                  <TabsTrigger value="departments" data-testid="tab-departments">Departments</TabsTrigger>
                  <TabsTrigger value="analytics" data-testid="tab-analytics">Analytics</TabsTrigger>
                </TabsList>

                {/* Overview Tab */}
                <TabsContent value="overview" className="space-y-4 mt-4">
                  <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
                    {[
                      { label: 'Students', value: verticalStats.counts.students, icon: GraduationCap },
                      { label: 'Staff', value: verticalStats.counts.lecturers, icon: Users },
                      { label: 'Departments', value: verticalStats.counts.departments, icon: Building2 },
                      { label: 'Subjects', value: verticalStats.counts.subjects, icon: BookOpen },
                      { label: 'Classes', value: verticalStats.counts.classes, icon: Layers },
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
                      { label: 'Infrastructure', value: verticalStats.counts.infrastructure, icon: Server },
                      { label: 'Syllabus Plans', value: verticalStats.counts.syllabus_plans, icon: BookMarked },
                      { label: 'Locked Timetables', value: verticalStats.counts.locked_timetables, icon: Clock },
                      { label: "Today's Att.", value: `${verticalStats.today_attendance.percentage}%`, icon: CheckCircle2, color: getAttendanceColor(verticalStats.today_attendance.percentage) },
                    ].map((s, i) => (
                      <div key={i} className="p-3 bg-stone-50 rounded-lg text-center">
                        <s.icon className="h-4 w-4 mx-auto text-stone-400 mb-1" />
                        <p className={`text-lg font-bold ${s.color || 'text-stone-800'}`}>{s.value}</p>
                        <p className="text-[10px] text-stone-400">{s.label}</p>
                      </div>
                    ))}
                  </div>
                  {/* Year Distribution */}
                  {verticalStats.year_distribution?.length > 0 && (
                    <div>
                      <p className="text-xs font-semibold text-stone-600 mb-2">Student Year Distribution</p>
                      <ResponsiveContainer width="100%" height={160}>
                        <BarChart data={verticalStats.year_distribution}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#e7e5e4" />
                          <XAxis dataKey="year" tickFormatter={(v) => `Year ${v}`} tick={{ fontSize: 11 }} />
                          <YAxis tick={{ fontSize: 11 }} />
                          <Tooltip labelFormatter={(v) => `Year ${v}`} />
                          <Bar dataKey="count" fill="#A81818" radius={[4, 4, 0, 0]} name="Students" maxBarSize={50} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  )}
                </TabsContent>

                {/* Departments Tab */}
                <TabsContent value="departments" className="mt-4">
                  <div className="overflow-x-auto">
                    <Table>
                      <TableHeader>
                        <TableRow className="bg-stone-50">
                          <TableHead className="text-xs">Department</TableHead>
                          <TableHead className="text-xs text-center">HOD</TableHead>
                          <TableHead className="text-xs text-center">Students</TableHead>
                          <TableHead className="text-xs text-center">Staff</TableHead>
                          <TableHead className="text-xs text-center">Subjects</TableHead>
                          <TableHead className="text-xs text-center">Today %</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {verticalStats.departments?.map((d, i) => (
                          <TableRow key={i} data-testid={`dept-row-${i}`}>
                            <TableCell className="text-sm font-medium">{d.name}</TableCell>
                            <TableCell className="text-center">
                              <Badge variant="outline" className={`text-[10px] ${d.hod_name === 'Not Assigned' ? 'text-red-500 border-red-200' : ''}`}>{d.hod_name}</Badge>
                            </TableCell>
                            <TableCell className="text-sm text-center font-medium">{d.students}</TableCell>
                            <TableCell className="text-sm text-center">{d.lecturers}</TableCell>
                            <TableCell className="text-sm text-center">{d.subjects}</TableCell>
                            <TableCell className="text-center">
                              <span className={`text-sm font-bold ${getAttendanceColor(d.attendance_pct)}`}>{d.attendance_pct > 0 ? `${d.attendance_pct}%` : '--'}</span>
                            </TableCell>
                          </TableRow>
                        ))}
                        {(!verticalStats.departments || verticalStats.departments.length === 0) && (
                          <TableRow><TableCell colSpan={6} className="text-center text-stone-400 py-8">No departments found</TableCell></TableRow>
                        )}
                      </TableBody>
                    </Table>
                  </div>
                  {verticalStats.departments?.length > 0 && (
                    <div className="mt-4">
                      <p className="text-xs font-semibold text-stone-600 mb-2">Students per Department</p>
                      <ResponsiveContainer width="100%" height={Math.max(120, verticalStats.departments.length * 40)}>
                        <BarChart data={verticalStats.departments} layout="vertical" margin={{ left: 10, right: 30 }}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#e7e5e4" />
                          <XAxis type="number" tick={{ fontSize: 10 }} />
                          <YAxis type="category" dataKey="name" width={140} tick={{ fontSize: 10 }} />
                          <Tooltip />
                          <Bar dataKey="students" fill="#A81818" radius={[0, 4, 4, 0]} name="Students" maxBarSize={20} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  )}
                </TabsContent>

                {/* Analytics Tab */}
                <TabsContent value="analytics" className="space-y-4 mt-4">
                  {/* Today's Attendance Summary */}
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                    <Card className="border-emerald-200">
                      <CardContent className="p-3 text-center">
                        <CheckCircle2 className="h-5 w-5 mx-auto text-emerald-500 mb-1" />
                        <p className="text-xl font-bold text-emerald-600" data-testid="present-count">{verticalStats.today_attendance.present}</p>
                        <p className="text-[10px] text-stone-400">Present Today</p>
                      </CardContent>
                    </Card>
                    <Card className="border-red-200">
                      <CardContent className="p-3 text-center">
                        <AlertTriangle className="h-5 w-5 mx-auto text-red-400 mb-1" />
                        <p className="text-xl font-bold text-red-600" data-testid="absent-count">{verticalStats.today_attendance.total - verticalStats.today_attendance.present}</p>
                        <p className="text-[10px] text-stone-400">Absent Today</p>
                      </CardContent>
                    </Card>
                    <Card>
                      <CardContent className="p-3 text-center">
                        <TrendingUp className="h-5 w-5 mx-auto text-blue-400 mb-1" />
                        <p className={`text-xl font-bold ${getAttendanceColor(verticalStats.today_attendance.percentage)}`} data-testid="attendance-rate">{verticalStats.today_attendance.percentage}%</p>
                        <p className="text-[10px] text-stone-400">Attendance Rate</p>
                      </CardContent>
                    </Card>
                  </div>

                  {/* 7-Day Attendance Trend */}
                  {trends?.trends?.length > 0 && (
                    <div>
                      <p className="text-xs font-semibold text-stone-600 mb-2">7-Day Attendance Trend</p>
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
                          <Tooltip
                            formatter={(v) => [`${v}%`, 'Attendance']}
                            labelFormatter={(l, p) => p?.[0]?.payload?.date || l}
                          />
                          <Area type="monotone" dataKey="percentage" stroke="#A81818" strokeWidth={2} fill="url(#trendGrad)" dot={{ r: 3, fill: '#A81818' }} />
                        </AreaChart>
                      </ResponsiveContainer>
                    </div>
                  )}

                  {/* Department-wise Average Attendance */}
                  {trends?.department_trends?.length > 0 && (
                    <div>
                      <p className="text-xs font-semibold text-stone-600 mb-2">Department Avg Attendance (7 days)</p>
                      <ResponsiveContainer width="100%" height={Math.max(120, trends.department_trends.length * 45)}>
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
                    </div>
                  )}

                  {/* Quick Stats */}
                  <div className="p-4 bg-stone-50 rounded-lg space-y-2">
                    <p className="text-xs font-semibold text-stone-600">Quick Stats</p>
                    <div className="grid grid-cols-2 gap-x-6 gap-y-1.5 text-sm">
                      <div className="flex justify-between"><span className="text-stone-500">Feedback Active</span><Badge className={verticalStats.feedback_active ? 'bg-emerald-100 text-emerald-700' : 'bg-stone-100 text-stone-500'}>{verticalStats.feedback_active ? 'Yes' : 'No'}</Badge></div>
                      <div className="flex justify-between"><span className="text-stone-500">Feedback Responses</span><span className="font-medium">{verticalStats.counts.feedback_responses}</span></div>
                      <div className="flex justify-between"><span className="text-stone-500">HODs Assigned</span><span className="font-medium">{verticalStats.counts.hods}</span></div>
                      <div className="flex justify-between"><span className="text-stone-500">Syllabus Plans</span><span className="font-medium">{verticalStats.counts.syllabus_plans}</span></div>
                    </div>
                  </div>
                </TabsContent>
              </Tabs>
            ) : null}
          </CardContent>
        </Card>
      )}

      {/* Reset Confirmation Dialog */}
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
              {resetting ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <RotateCcw className="h-4 w-4 mr-2" />}
              Reset All Data
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
