import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { useAuth } from '../context/AuthContext';
import { feedbackAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Badge } from '../components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Alert, AlertDescription } from '../components/ui/alert';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '../components/ui/select';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '../components/ui/table';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '../components/ui/dialog';
import { Textarea } from '../components/ui/textarea';
import {
  MessageSquare, Lock, Unlock, Play, Square, Loader2, CheckCircle,
  AlertTriangle, ShieldCheck, Star, Printer, Edit3, Trash2, Plus,
  XCircle, Settings, Eye, BarChart3, TrendingUp, TrendingDown, Award, Building2, Users,
} from 'lucide-react';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  Cell, Legend,
} from 'recharts';

export default function FeedbackPage() {
  const { user } = useAuth();
  const role = user?.role;

  if (role === 'super_admin') return <SuperAdminFeedback />;
  if (role === 'principal') return <PrincipalFeedback />;
  if (role === 'student') return <StudentFeedback />;
  if (role === 'hod') return <HODFeedback />;
  if (role === 'lecturer') return <LecturerFeedback />;
  return <div className="text-center py-16 text-stone-400">Feedback not available for your role.</div>;
}

// ======================== SUPER ADMIN ========================
function SuperAdminFeedback() {
  const [config, setConfig] = useState(null);
  const [loading, setLoading] = useState(true);
  const [editQ, setEditQ] = useState(null);
  const [newQText, setNewQText] = useState('');
  const [tab, setTab] = useState('config');
  const [term, setTerm] = useState('');
  const [minAtt, setMinAtt] = useState(75);
  const [comments, setComments] = useState([]);
  const [analytics, setAnalytics] = useState({ analytics: [], questions: [] });
  const [commentFilter, setCommentFilter] = useState({ branch: '', year: '' });

  const fetchConfig = useCallback(async () => {
    try {
      const res = await feedbackAPI.getConfig();
      setConfig(res.data);
      setMinAtt(res.data.min_attendance_pct || 75);
      setTerm(res.data.feedback_term || '');
    } catch { toast.error('Failed to load config'); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { fetchConfig(); }, [fetchConfig]);

  const fetchComments = useCallback(async () => {
    try {
      const params = {};
      if (commentFilter.branch && commentFilter.branch !== 'all_branches') params.branch = commentFilter.branch;
      if (commentFilter.year && commentFilter.year !== 'all_years') params.year = commentFilter.year;
      const res = await feedbackAPI.getComments(params);
      setComments(res.data);
    } catch { /* silent */ }
  }, [commentFilter]);

  const fetchAnalytics = useCallback(async () => {
    try {
      const res = await feedbackAPI.getAnalytics({});
      setAnalytics(res.data);
    } catch { /* silent */ }
  }, []);

  useEffect(() => { if (tab === 'comments') fetchComments(); }, [tab, fetchComments]);
  useEffect(() => { if (tab === 'analytics') fetchAnalytics(); }, [tab, fetchAnalytics]);

  const handleSaveQuestions = async (questions) => {
    try {
      await feedbackAPI.updateQuestions({ questions });
      toast.success('Questions saved');
      fetchConfig();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
  };

  const handleAddQuestion = () => {
    if (!newQText.trim()) return;
    const qs = [...(config?.questions || [])];
    qs.push({ id: qs.length + 1, text: newQText.trim() });
    handleSaveQuestions(qs);
    setNewQText('');
  };

  const handleDeleteQuestion = (id) => {
    const qs = (config?.questions || []).filter(q => q.id !== id)
      .map((q, i) => ({ ...q, id: i + 1 }));
    handleSaveQuestions(qs);
  };

  const handleEditSave = (id, text) => {
    const qs = (config?.questions || []).map(q => q.id === id ? { ...q, text } : q);
    handleSaveQuestions(qs);
    setEditQ(null);
  };

  const handleLock = async () => {
    try { await feedbackAPI.lockQuestions(); toast.success('Questions locked'); fetchConfig(); }
    catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
  };
  const handleUnlock = async () => {
    try { await feedbackAPI.unlockQuestions(); toast.success('Questions unlocked'); fetchConfig(); }
    catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
  };
  const handleStart = async () => {
    if (!term) { toast.error('Enter feedback term'); return; }
    try { await feedbackAPI.startFeedback({ feedback_term: term, min_attendance_pct: minAtt }); toast.success('Feedback started!'); fetchConfig(); }
    catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
  };
  const handleStop = async () => {
    try { await feedbackAPI.stopFeedback(); toast.success('Feedback stopped'); fetchConfig(); }
    catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
  };
  const handleSaveAtt = async () => {
    try { await feedbackAPI.updateAttendanceCriteria({ min_attendance_pct: minAtt }); toast.success(`Attendance criteria set to ${minAtt}%`); }
    catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
  };

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="h-8 w-8 animate-spin text-[#A81818]" /></div>;

  return (
    <div className="space-y-6 animate-fade-in" data-testid="feedback-admin-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-heading text-2xl font-bold text-stone-800">Feedback Management</h1>
          <p className="text-stone-500">Configure questions, manage feedback cycles</p>
        </div>
        <Badge className={config?.feedback_active ? 'bg-emerald-100 text-emerald-700 border-emerald-200 text-sm px-3 py-1' : 'bg-stone-100 text-stone-600 border-stone-200 text-sm px-3 py-1'} data-testid="feedback-status-badge">
          {config?.feedback_active ? '● Feedback Active' : '○ Feedback Inactive'}
        </Badge>
      </div>

      <Tabs value={tab} onValueChange={setTab}>
        <TabsList className="grid w-full grid-cols-3 max-w-lg">
          <TabsTrigger value="config" data-testid="tab-config"><Settings className="h-4 w-4 mr-1" /> Config</TabsTrigger>
          <TabsTrigger value="analytics" data-testid="tab-analytics"><Star className="h-4 w-4 mr-1" /> Analytics</TabsTrigger>
          <TabsTrigger value="comments" data-testid="tab-comments"><Eye className="h-4 w-4 mr-1" /> Comments</TabsTrigger>
        </TabsList>

        <TabsContent value="config">
          <div className="grid gap-4 lg:grid-cols-2">
            {/* Questions Management */}
            <Card>
              <CardHeader className="p-4">
                <CardTitle className="text-base flex items-center gap-2">
                  <MessageSquare className="h-4 w-4 text-[#A81818]" /> Feedback Questions ({config?.questions?.length || 0})
                  {config?.questions_locked && <Badge className="bg-amber-100 text-amber-700"><Lock className="h-3 w-3 mr-1" />Locked</Badge>}
                </CardTitle>
              </CardHeader>
              <CardContent className="p-4 pt-0 space-y-2">
                {config?.questions?.map((q) => (
                  <div key={q.id} className="flex items-center gap-2 p-2 rounded border text-sm">
                    <span className="text-stone-400 w-6 text-center font-medium">{q.id}.</span>
                    {editQ === q.id ? (
                      <Input defaultValue={q.text} className="flex-1 text-sm h-8" autoFocus
                        onKeyDown={(e) => { if (e.key === 'Enter') handleEditSave(q.id, e.target.value); if (e.key === 'Escape') setEditQ(null); }}
                        onBlur={(e) => handleEditSave(q.id, e.target.value)} />
                    ) : (
                      <span className="flex-1">{q.text}</span>
                    )}
                    {!config?.questions_locked && (
                      <div className="flex gap-1">
                        <Button variant="ghost" size="sm" className="h-7 w-7 p-0" onClick={() => setEditQ(q.id)}><Edit3 className="h-3 w-3" /></Button>
                        <Button variant="ghost" size="sm" className="h-7 w-7 p-0 text-red-500" onClick={() => handleDeleteQuestion(q.id)}><Trash2 className="h-3 w-3" /></Button>
                      </div>
                    )}
                  </div>
                ))}
                {!config?.questions_locked && (
                  <div className="flex gap-2 mt-3">
                    <Input placeholder="New question..." value={newQText} onChange={(e) => setNewQText(e.target.value)} className="text-sm"
                      onKeyDown={(e) => { if (e.key === 'Enter') handleAddQuestion(); }} />
                    <Button variant="outline" size="sm" onClick={handleAddQuestion}><Plus className="h-4 w-4" /></Button>
                  </div>
                )}
                <div className="flex gap-2 mt-3">
                  {!config?.questions_locked ? (
                    <Button size="sm" className="bg-amber-600 hover:bg-amber-700" onClick={handleLock} data-testid="lock-questions-btn"><Lock className="h-3 w-3 mr-1" /> Lock Questions</Button>
                  ) : (
                    <Button size="sm" variant="outline" onClick={handleUnlock} disabled={config?.feedback_active} data-testid="unlock-questions-btn"><Unlock className="h-3 w-3 mr-1" /> Unlock</Button>
                  )}
                </div>
              </CardContent>
            </Card>

            {/* Feedback Controls */}
            <Card>
              <CardHeader className="p-4">
                <CardTitle className="text-base flex items-center gap-2">
                  <ShieldCheck className="h-4 w-4 text-[#A81818]" /> Feedback Controls
                </CardTitle>
              </CardHeader>
              <CardContent className="p-4 pt-0 space-y-4">
                <div>
                  <Label>Feedback Term / Semester</Label>
                  <Input value={term} onChange={(e) => setTerm(e.target.value)} placeholder="e.g. Odd Sem 2025-26" data-testid="feedback-term-input" />
                </div>
                <div>
                  <Label>Minimum Attendance % Required</Label>
                  <div className="flex gap-2 items-center">
                    <Input type="number" min="0" max="100" value={minAtt} onChange={(e) => setMinAtt(parseInt(e.target.value) || 0)} className="w-24" data-testid="min-attendance-input" />
                    <span className="text-sm text-stone-500">%</span>
                    <Button variant="outline" size="sm" onClick={handleSaveAtt}>Save</Button>
                  </div>
                </div>
                <div className="flex gap-2 pt-2">
                  {!config?.feedback_active ? (
                    <Button className="bg-emerald-600 hover:bg-emerald-700" onClick={handleStart} disabled={!config?.questions_locked} data-testid="start-feedback-btn">
                      <Play className="h-4 w-4 mr-2" /> Start Feedback
                    </Button>
                  ) : (
                    <Button className="bg-red-600 hover:bg-red-700" onClick={handleStop} data-testid="stop-feedback-btn">
                      <Square className="h-4 w-4 mr-2" /> Stop Feedback
                    </Button>
                  )}
                </div>
                {/* Release to Staff */}
                {!config?.feedback_active && (
                  <div className="flex gap-2 pt-3 border-t mt-3">
                    {!config?.released_to_staff ? (
                      <Button className="bg-blue-600 hover:bg-blue-700" onClick={async () => {
                        try { await feedbackAPI.releaseFeedback(); toast.success('Results released to HODs & Lecturers'); fetchConfig(); }
                        catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
                      }} disabled={config?.feedback_active} data-testid="release-feedback-btn">
                        <CheckCircle className="h-4 w-4 mr-2" /> Release to Staff
                      </Button>
                    ) : (
                      <Button variant="outline" className="border-blue-500 text-blue-600" onClick={async () => {
                        try { await feedbackAPI.unreleaseFeedback(); toast.success('Results hidden from staff'); fetchConfig(); }
                        catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
                      }} data-testid="unrelease-feedback-btn">
                        <XCircle className="h-4 w-4 mr-2" /> Hide from Staff
                      </Button>
                    )}
                    {config?.released_to_staff && <Badge className="bg-blue-100 text-blue-700 text-xs">Released {config.released_at ? new Date(config.released_at).toLocaleDateString() : ''}</Badge>}
                  </div>
                )}
                {!config?.questions_locked && (
                  <Alert className="border-amber-200 bg-amber-50">
                    <AlertDescription className="text-amber-700 text-sm">Lock questions first before starting feedback.</AlertDescription>
                  </Alert>
                )}
                {config?.started_at && <p className="text-xs text-stone-400">Started: {new Date(config.started_at).toLocaleString()}</p>}
                {config?.stopped_at && <p className="text-xs text-stone-400">Last stopped: {new Date(config.stopped_at).toLocaleString()}</p>}
                
                {/* Delete All Feedback */}
                <div className="pt-4 mt-4 border-t border-red-200">
                  <Button variant="outline" className="border-red-300 text-red-600 hover:bg-red-50" onClick={async () => {
                    if (!window.confirm('Are you sure you want to DELETE ALL feedback data? This action cannot be undone. All ratings, comments, and submission records will be permanently removed.')) return;
                    try {
                      const res = await feedbackAPI.clearAllFeedback();
                      toast.success(res.data?.message || 'All feedback data cleared');
                      fetchConfig();
                      fetchAnalytics();
                    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to clear'); }
                  }} data-testid="clear-all-feedback-btn">
                    <Trash2 className="h-4 w-4 mr-2" /> Delete All Feedback Data
                  </Button>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="analytics">
          {analytics.analytics?.length > 0 ? (
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="text-xs">Lecturer</TableHead>
                    <TableHead className="text-xs">Subject</TableHead>
                    <TableHead className="text-xs text-center">Responses</TableHead>
                    {analytics.questions?.map(q => (
                      <TableHead key={q.id} className="text-xs text-center w-12">Q{q.id}</TableHead>
                    ))}
                    <TableHead className="text-xs text-center font-bold">Avg</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {analytics.analytics.map((a, i) => (
                    <TableRow key={i}>
                      <TableCell className="text-sm">{a.lecturer_name}</TableCell>
                      <TableCell className="text-sm">{a.subject_name}</TableCell>
                      <TableCell className="text-sm text-center">{a.total_responses}</TableCell>
                      {analytics.questions?.map(q => (
                        <TableCell key={q.id} className="text-sm text-center">
                          {a.question_averages[String(q.id)]?.toFixed(1) || '-'}
                        </TableCell>
                      ))}
                      <TableCell className="text-sm text-center font-bold text-[#A81818]">{a.overall_average?.toFixed(1)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          ) : (
            <div className="text-center py-16 text-stone-400"><Star className="h-12 w-12 mx-auto mb-2 opacity-30" /><p>No feedback data yet</p></div>
          )}
        </TabsContent>

        <TabsContent value="comments">
          <Card>
            <CardHeader className="p-4 flex flex-row items-center justify-between">
              <CardTitle className="text-base">Anonymous Student Comments (Class-wise)</CardTitle>
              <div className="flex gap-2">
                <Select value={commentFilter.branch} onValueChange={(v) => setCommentFilter(p => ({ ...p, branch: v }))}>
                  <SelectTrigger className="w-32 text-xs"><SelectValue placeholder="Branch" /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all_branches">All</SelectItem>
                    {['Computer','Civil','Mechanical','Electrical','Electronics'].map(b => <SelectItem key={b} value={b}>{b}</SelectItem>)}
                  </SelectContent>
                </Select>
                <Select value={commentFilter.year} onValueChange={(v) => setCommentFilter(p => ({ ...p, year: v }))}>
                  <SelectTrigger className="w-24 text-xs"><SelectValue placeholder="Year" /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all_years">All</SelectItem>
                    {[1,2,3].map(y => <SelectItem key={y} value={String(y)}>Y{y}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
            </CardHeader>
            <CardContent className="p-4 pt-0">
              {comments?.class_groups?.length > 0 ? (
                <div className="space-y-5">
                  {comments.class_groups.map((grp, gi) => (
                    <div key={gi}>
                      <div className="flex items-center gap-2 mb-2">
                        <Badge className="bg-stone-800 text-white text-xs">{grp.class_name}</Badge>
                        <span className="text-xs text-stone-400">({grp.comments.length} comments)</span>
                      </div>
                      <div className="space-y-2 pl-3 border-l-2 border-stone-200">
                        {grp.comments.map((c, ci) => (
                          <div key={ci} className="p-2.5 rounded-lg bg-stone-50">
                            <p className="text-sm text-stone-700 italic">"{c.comment}"</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-center py-8 text-stone-400">No comments found</p>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}

// ======================== PRINCIPAL ANALYTICS ========================
const DEPT_COLORS = ['#A81818', '#2563eb', '#059669', '#d97706', '#7c3aed', '#db2777', '#0891b2', '#65a30d'];

function ratingColor(val) {
  if (val >= 8) return 'text-emerald-600';
  if (val >= 6) return 'text-amber-600';
  if (val >= 4) return 'text-orange-600';
  return 'text-red-600';
}
function ratingBg(val) {
  if (val >= 8) return 'bg-emerald-500';
  if (val >= 6) return 'bg-amber-500';
  if (val >= 4) return 'bg-orange-500';
  return 'bg-red-500';
}
function heatCell(val) {
  if (!val && val !== 0) return 'bg-stone-100 text-stone-400';
  if (val >= 8.5) return 'bg-emerald-600 text-white';
  if (val >= 7.5) return 'bg-emerald-400 text-white';
  if (val >= 6.5) return 'bg-emerald-200 text-emerald-900';
  if (val >= 5.5) return 'bg-amber-200 text-amber-900';
  if (val >= 4.5) return 'bg-orange-200 text-orange-900';
  if (val >= 3.5) return 'bg-orange-400 text-white';
  return 'bg-red-500 text-white';
}

function PrincipalFeedback() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [deptFilter, setDeptFilter] = useState('all');
  const [tab, setTab] = useState('overview');

  useEffect(() => {
    const load = async () => {
      try {
        const params = deptFilter !== 'all' ? { branch: deptFilter } : {};
        const res = await feedbackAPI.getPrincipalAnalytics(params);
        setData(res.data);
      } catch { toast.error('Failed to load analytics'); }
      finally { setLoading(false); }
    };
    load();
  }, [deptFilter]);

  const deptChartData = useMemo(() => {
    if (!data?.departments) return [];
    return data.departments.map((d, i) => ({
      name: d.department.length > 10 ? d.department.slice(0, 10) + '.' : d.department,
      fullName: d.department,
      rating: d.average_rating,
      responses: d.total_responses,
      lecturers: d.lecturer_count,
      fill: DEPT_COLORS[i % DEPT_COLORS.length],
    }));
  }, [data]);

  const lecturerChartData = useMemo(() => {
    if (!data?.lecturers) return [];
    const grouped = {};
    for (const l of data.lecturers) {
      if (!grouped[l.lecturer_id]) {
        grouped[l.lecturer_id] = { name: l.lecturer_name, dept: l.department, avgs: [], responses: 0 };
      }
      grouped[l.lecturer_id].avgs.push(l.overall_average);
      grouped[l.lecturer_id].responses += l.total_responses;
    }
    return Object.entries(grouped)
      .map(([id, v]) => ({
        id,
        name: v.name.length > 18 ? v.name.slice(0, 18) + '.' : v.name,
        fullName: v.name,
        dept: v.dept,
        rating: +(v.avgs.reduce((a, b) => a + b, 0) / v.avgs.length).toFixed(2),
        responses: v.responses,
      }))
      .sort((a, b) => b.rating - a.rating);
  }, [data]);

  const heatmapData = useMemo(() => {
    if (!data?.lecturers || !data?.questions) return [];
    const grouped = {};
    for (const l of data.lecturers) {
      const key = l.lecturer_id;
      if (!grouped[key]) {
        grouped[key] = { name: l.lecturer_name, dept: l.department, subjects: [], qAvgs: {}, qCounts: {} };
      }
      grouped[key].subjects.push(l.subject_name);
      for (const [qid, avg] of Object.entries(l.question_averages)) {
        grouped[key].qAvgs[qid] = (grouped[key].qAvgs[qid] || 0) + avg;
        grouped[key].qCounts[qid] = (grouped[key].qCounts[qid] || 0) + 1;
      }
    }
    return Object.entries(grouped).map(([id, v]) => {
      const qFinal = {};
      let sum = 0, cnt = 0;
      for (const qid of Object.keys(v.qAvgs)) {
        qFinal[qid] = +(v.qAvgs[qid] / v.qCounts[qid]).toFixed(2);
        sum += qFinal[qid]; cnt++;
      }
      return { id, name: v.name, dept: v.dept, questionAverages: qFinal, overall: cnt > 0 ? +(sum / cnt).toFixed(2) : 0 };
    }).sort((a, b) => b.overall - a.overall);
  }, [data]);

  const allDepts = useMemo(() => {
    if (!data?.departments) return [];
    return data.departments.map(d => d.department);
  }, [data]);

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="h-8 w-8 animate-spin text-[#A81818]" /></div>;

  if (!data || data.total_responses === 0) return (
    <div className="text-center py-16" data-testid="principal-no-data">
      <BarChart3 className="h-16 w-16 mx-auto mb-3 text-stone-300" />
      <p className="text-lg text-stone-500 font-medium">No Feedback Data Available</p>
      <p className="text-sm text-stone-400 mt-1">Analytics will appear once students start submitting feedback.</p>
    </div>
  );

  return (
    <div className="space-y-6 animate-fade-in" data-testid="principal-feedback-dashboard">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-heading text-2xl font-bold text-stone-800">Feedback Analytics</h1>
          <p className="text-stone-500">
            {data.feedback_term && <span>{data.feedback_term} &middot; </span>}
            {data.total_responses} total responses across {data.departments?.length} departments
          </p>
        </div>
        <div className="flex gap-2 items-center">
          <Select value={deptFilter} onValueChange={(v) => { setLoading(true); setDeptFilter(v); }}>
            <SelectTrigger className="w-44" data-testid="dept-filter">
              <Building2 className="h-4 w-4 mr-1 text-stone-400" />
              <SelectValue placeholder="All Departments" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Departments</SelectItem>
              {allDepts.map(d => <SelectItem key={d} value={d}>{d}</SelectItem>)}
            </SelectContent>
          </Select>
          <Button variant="outline" onClick={() => window.print()} data-testid="print-analytics-btn">
            <Printer className="h-4 w-4 mr-1" /> Print
          </Button>
        </div>
      </div>

      {/* Tabs */}
      <Tabs value={tab} onValueChange={setTab}>
        <TabsList className="grid w-full grid-cols-4 max-w-xl">
          <TabsTrigger value="overview" data-testid="tab-overview"><BarChart3 className="h-4 w-4 mr-1" /> Overview</TabsTrigger>
          <TabsTrigger value="lecturers" data-testid="tab-lecturers"><Users className="h-4 w-4 mr-1" /> Lecturers</TabsTrigger>
          <TabsTrigger value="heatmap" data-testid="tab-heatmap"><Star className="h-4 w-4 mr-1" /> Heatmap</TabsTrigger>
          <TabsTrigger value="highlights" data-testid="tab-highlights"><Award className="h-4 w-4 mr-1" /> Highlights</TabsTrigger>
        </TabsList>

        {/* ---- OVERVIEW TAB ---- */}
        <TabsContent value="overview" className="space-y-6">
          {/* Department Cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {data.departments.map((d, i) => (
              <Card key={d.department} className="border-l-4 hover:shadow-md transition-shadow" style={{ borderLeftColor: DEPT_COLORS[i % DEPT_COLORS.length] }} data-testid={`dept-card-${d.department}`}>
                <CardContent className="p-4">
                  <div className="flex items-center justify-between mb-2">
                    <h3 className="font-semibold text-stone-800 text-sm">{d.department}</h3>
                    <span className={`text-xl font-bold ${ratingColor(d.average_rating)}`}>{d.average_rating.toFixed(1)}</span>
                  </div>
                  <div className="w-full bg-stone-200 rounded-full h-2 mb-2">
                    <div className={`h-2 rounded-full ${ratingBg(d.average_rating)}`} style={{ width: `${d.average_rating * 10}%` }} />
                  </div>
                  <div className="flex justify-between text-xs text-stone-500">
                    <span>{d.lecturer_count} lecturer{d.lecturer_count !== 1 ? 's' : ''}</span>
                    <span>{d.total_responses} responses</span>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>

          {/* Department Bar Chart */}
          {deptChartData.length > 1 && (
            <Card>
              <CardHeader className="p-4 pb-2">
                <CardTitle className="text-base flex items-center gap-2"><BarChart3 className="h-4 w-4 text-[#A81818]" /> Department Comparison</CardTitle>
              </CardHeader>
              <CardContent className="p-4 pt-0">
                <ResponsiveContainer width="100%" height={280}>
                  <BarChart data={deptChartData} margin={{ top: 10, right: 10, left: 0, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e7e5e4" />
                    <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                    <YAxis domain={[0, 10]} tick={{ fontSize: 12 }} />
                    <Tooltip content={({ active, payload }) => {
                      if (!active || !payload?.length) return null;
                      const d = payload[0].payload;
                      return (
                        <div className="bg-white border rounded-lg shadow-lg p-3 text-sm">
                          <p className="font-semibold">{d.fullName}</p>
                          <p>Avg Rating: <strong className={ratingColor(d.rating)}>{d.rating.toFixed(1)}/10</strong></p>
                          <p className="text-stone-500">{d.responses} responses &middot; {d.lecturers} lecturers</p>
                        </div>
                      );
                    }} />
                    <Bar dataKey="rating" radius={[6, 6, 0, 0]} maxBarSize={60}>
                      {deptChartData.map((entry, i) => <Cell key={i} fill={entry.fill} />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* ---- LECTURERS TAB ---- */}
        <TabsContent value="lecturers" className="space-y-4">
          {lecturerChartData.length > 0 && (
            <Card>
              <CardHeader className="p-4 pb-2">
                <CardTitle className="text-base flex items-center gap-2"><Users className="h-4 w-4 text-[#A81818]" /> Lecturer Ratings</CardTitle>
              </CardHeader>
              <CardContent className="p-4 pt-0">
                <ResponsiveContainer width="100%" height={Math.max(250, lecturerChartData.length * 40)}>
                  <BarChart data={lecturerChartData} layout="vertical" margin={{ top: 5, right: 30, left: 10, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e7e5e4" />
                    <XAxis type="number" domain={[0, 10]} tick={{ fontSize: 11 }} />
                    <YAxis type="category" dataKey="name" width={140} tick={{ fontSize: 11 }} />
                    <Tooltip content={({ active, payload }) => {
                      if (!active || !payload?.length) return null;
                      const d = payload[0].payload;
                      return (
                        <div className="bg-white border rounded-lg shadow-lg p-3 text-sm">
                          <p className="font-semibold">{d.fullName}</p>
                          <p className="text-stone-500">{d.dept}</p>
                          <p>Avg Rating: <strong className={ratingColor(d.rating)}>{d.rating.toFixed(1)}/10</strong></p>
                          <p className="text-stone-500">{d.responses} responses</p>
                        </div>
                      );
                    }} />
                    <Bar dataKey="rating" radius={[0, 6, 6, 0]} maxBarSize={28}>
                      {lecturerChartData.map((entry, i) => (
                        <Cell key={i} fill={entry.rating >= 8 ? '#059669' : entry.rating >= 6 ? '#d97706' : entry.rating >= 4 ? '#ea580c' : '#dc2626'} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          )}

          {/* Detailed Table */}
          <Card>
            <CardHeader className="p-4 pb-2">
              <CardTitle className="text-base">Subject-wise Breakdown</CardTitle>
            </CardHeader>
            <CardContent className="p-4 pt-0 overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow className="bg-stone-50">
                    <TableHead className="text-xs">Lecturer</TableHead>
                    <TableHead className="text-xs">Dept</TableHead>
                    <TableHead className="text-xs">Subject</TableHead>
                    <TableHead className="text-xs text-center">Responses</TableHead>
                    {data.questions?.map(q => (
                      <TableHead key={q.id} className="text-xs text-center w-12" title={q.text}>Q{q.id}</TableHead>
                    ))}
                    <TableHead className="text-xs text-center font-bold">Avg</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {data.lecturers?.sort((a, b) => b.overall_average - a.overall_average).map((l, i) => (
                    <TableRow key={i} className={i % 2 === 0 ? '' : 'bg-stone-50/50'}>
                      <TableCell className="text-sm font-medium">{l.lecturer_name}</TableCell>
                      <TableCell className="text-xs"><Badge variant="outline" className="text-[10px]">{l.department}</Badge></TableCell>
                      <TableCell className="text-sm">{l.subject_name}</TableCell>
                      <TableCell className="text-sm text-center">{l.total_responses}</TableCell>
                      {data.questions?.map(q => {
                        const val = l.question_averages?.[String(q.id)];
                        return (
                          <TableCell key={q.id} className={`text-sm text-center font-medium ${ratingColor(val)}`}>
                            {val?.toFixed(1) || '-'}
                          </TableCell>
                        );
                      })}
                      <TableCell className="text-sm text-center font-bold text-[#A81818]">{l.overall_average?.toFixed(1)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </TabsContent>

        {/* ---- HEATMAP TAB ---- */}
        <TabsContent value="heatmap">
          <Card>
            <CardHeader className="p-4 pb-2">
              <CardTitle className="text-base flex items-center gap-2"><Star className="h-4 w-4 text-[#A81818]" /> Performance Heatmap (Lecturer x Question)</CardTitle>
            </CardHeader>
            <CardContent className="p-4 pt-0 overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="text-xs font-bold sticky left-0 bg-white z-10">Lecturer</TableHead>
                    <TableHead className="text-xs">Dept</TableHead>
                    {data.questions?.map(q => (
                      <TableHead key={q.id} className="text-xs text-center w-14" title={q.text}>Q{q.id}</TableHead>
                    ))}
                    <TableHead className="text-xs text-center font-bold w-14">Avg</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {heatmapData.map((row) => (
                    <TableRow key={row.id}>
                      <TableCell className="text-sm font-medium sticky left-0 bg-white z-10">{row.name}</TableCell>
                      <TableCell className="text-xs"><Badge variant="outline" className="text-[10px]">{row.dept}</Badge></TableCell>
                      {data.questions?.map(q => {
                        const val = row.questionAverages[String(q.id)];
                        return (
                          <TableCell key={q.id} className={`text-center text-xs font-semibold border ${heatCell(val)}`} data-testid={`heat-${row.id}-q${q.id}`}>
                            {val?.toFixed(1) || '-'}
                          </TableCell>
                        );
                      })}
                      <TableCell className={`text-center text-xs font-bold border ${heatCell(row.overall)}`}>
                        {row.overall.toFixed(1)}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>

              {/* Heatmap Legend */}
              <div className="mt-4 flex items-center gap-2 text-xs text-stone-500">
                <span>Scale:</span>
                <span className="px-2 py-0.5 rounded bg-red-500 text-white">0-3.5</span>
                <span className="px-2 py-0.5 rounded bg-orange-400 text-white">3.5-4.5</span>
                <span className="px-2 py-0.5 rounded bg-orange-200 text-orange-900">4.5-5.5</span>
                <span className="px-2 py-0.5 rounded bg-amber-200 text-amber-900">5.5-6.5</span>
                <span className="px-2 py-0.5 rounded bg-emerald-200 text-emerald-900">6.5-7.5</span>
                <span className="px-2 py-0.5 rounded bg-emerald-400 text-white">7.5-8.5</span>
                <span className="px-2 py-0.5 rounded bg-emerald-600 text-white">8.5-10</span>
              </div>

              {/* Question Legend */}
              <div className="mt-3 text-xs text-stone-500 space-y-0.5">
                <p className="font-medium text-stone-600">Questions:</p>
                {data.questions?.map(q => <p key={q.id}>Q{q.id}: {q.text}</p>)}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* ---- HIGHLIGHTS TAB ---- */}
        <TabsContent value="highlights" className="space-y-6">
          <div className="grid gap-6 md:grid-cols-2">
            {/* Top Performers */}
            <Card className="border-emerald-200">
              <CardHeader className="p-4 pb-2 bg-emerald-50/50">
                <CardTitle className="text-base flex items-center gap-2 text-emerald-800">
                  <TrendingUp className="h-4 w-4" /> Top Performers
                </CardTitle>
              </CardHeader>
              <CardContent className="p-4 pt-2 space-y-2">
                {data.top_performers?.length > 0 ? data.top_performers.map((t, i) => (
                  <div key={t.lecturer_id} className="flex items-center gap-3 p-2 rounded-lg hover:bg-emerald-50 transition-colors" data-testid={`top-performer-${i}`}>
                    <div className="w-8 h-8 rounded-full bg-emerald-100 flex items-center justify-center font-bold text-emerald-700 text-sm shrink-0">
                      {i + 1}
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-stone-800 text-sm truncate">{t.lecturer_name}</p>
                      <p className="text-xs text-stone-500">{t.department} &middot; {t.total_responses} responses</p>
                    </div>
                    <span className="text-lg font-bold text-emerald-600">{t.overall_average.toFixed(1)}</span>
                  </div>
                )) : (
                  <p className="text-stone-400 text-sm text-center py-4">Not enough data</p>
                )}
              </CardContent>
            </Card>

            {/* Needs Improvement */}
            <Card className="border-amber-200">
              <CardHeader className="p-4 pb-2 bg-amber-50/50">
                <CardTitle className="text-base flex items-center gap-2 text-amber-800">
                  <TrendingDown className="h-4 w-4" /> Areas for Improvement
                </CardTitle>
              </CardHeader>
              <CardContent className="p-4 pt-2 space-y-2">
                {data.needs_improvement?.length > 0 ? data.needs_improvement.map((t, i) => (
                  <div key={t.lecturer_id} className="flex items-center gap-3 p-2 rounded-lg hover:bg-amber-50 transition-colors" data-testid={`needs-improvement-${i}`}>
                    <div className="w-8 h-8 rounded-full bg-amber-100 flex items-center justify-center font-bold text-amber-700 text-sm shrink-0">
                      {i + 1}
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-stone-800 text-sm truncate">{t.lecturer_name}</p>
                      <p className="text-xs text-stone-500">{t.department} &middot; {t.total_responses} responses</p>
                    </div>
                    <span className={`text-lg font-bold ${ratingColor(t.overall_average)}`}>{t.overall_average.toFixed(1)}</span>
                  </div>
                )) : (
                  <p className="text-stone-400 text-sm text-center py-4">Not enough data (need 6+ lecturers)</p>
                )}
              </CardContent>
            </Card>
          </div>

          {/* Summary stats */}
          <div className="grid gap-4 grid-cols-2 sm:grid-cols-4">
            <Card>
              <CardContent className="p-4 text-center">
                <p className="text-2xl font-bold text-[#A81818]">{data.total_responses}</p>
                <p className="text-xs text-stone-500 mt-1">Total Responses</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4 text-center">
                <p className="text-2xl font-bold text-stone-800">{data.departments?.length}</p>
                <p className="text-xs text-stone-500 mt-1">Departments</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4 text-center">
                <p className="text-2xl font-bold text-stone-800">{heatmapData.length}</p>
                <p className="text-xs text-stone-500 mt-1">Lecturers Evaluated</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-4 text-center">
                <p className="text-2xl font-bold text-stone-800">{data.questions?.length}</p>
                <p className="text-xs text-stone-500 mt-1">Questions</p>
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}



// ======================== STUDENT ========================
function StudentFeedback() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [activeFeedback, setActiveFeedback] = useState(null);
  const [ratings, setRatings] = useState({});
  const [comment, setComment] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    const fetch = async () => {
      try {
        const res = await feedbackAPI.getStudentSubjects();
        setData(res.data);
      } catch (e) {
        setError(e.response?.data?.detail || 'Feedback is not currently active');
      } finally { setLoading(false); }
    };
    fetch();
  }, []);

  const handleSubmit = async () => {
    if (!activeFeedback) return;
    const questions = data?.questions || [];
    for (const q of questions) {
      if (!ratings[String(q.id)]) {
        toast.error(`Please rate question ${q.id}`);
        return;
      }
    }
    setSubmitting(true);
    try {
      await feedbackAPI.submitFeedback({
        subject_id: activeFeedback.subject_id,
        lecturer_id: activeFeedback.lecturer_id,
        ratings,
        comment,
      });
      toast.success('Feedback submitted anonymously!');
      setActiveFeedback(null);
      setRatings({});
      setComment('');
      // Refresh
      const res = await feedbackAPI.getStudentSubjects();
      setData(res.data);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to submit');
    } finally { setSubmitting(false); }
  };

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="h-8 w-8 animate-spin text-[#A81818]" /></div>;

  if (error) return (
    <div className="text-center py-16" data-testid="feedback-error">
      <AlertTriangle className="h-16 w-16 mx-auto mb-3 text-amber-500 opacity-60" />
      <p className="text-lg text-stone-600">{error}</p>
    </div>
  );

  const allDone = data?.subjects?.length > 0 && data.subjects.every(s => s.feedback_submitted);
  const noSubjects = data?.subjects?.length === 0;

  return (
    <div className="space-y-6 animate-fade-in" data-testid="student-feedback-page">
      <div>
        <h1 className="font-heading text-2xl font-bold text-stone-800">Teaching Feedback</h1>
        <p className="text-stone-500">{data?.feedback_term} | Attendance: {data?.attendance_pct}%</p>
      </div>

      <Alert className="border-blue-200 bg-blue-50" data-testid="feedback-disclaimer">
        <AlertDescription className="text-blue-700 text-sm">
          <strong>Your feedback is completely anonymous.</strong> No one — not even the Super Admin — can see who submitted which response. Your identity is never stored with your ratings or comments. Please provide honest and constructive feedback.
        </AlertDescription>
      </Alert>

      {allDone ? (
        <Card className="border-emerald-200 bg-emerald-50">
          <CardContent className="p-8 text-center">
            <CheckCircle className="h-16 w-16 text-emerald-500 mx-auto mb-3" />
            <h2 className="text-xl font-semibold text-emerald-800">All Feedback Submitted!</h2>
            <p className="text-emerald-600 mt-1">Thank you for your valuable feedback.</p>
          </CardContent>
        </Card>
      ) : noSubjects ? (
        <Card className="border-amber-200 bg-amber-50">
          <CardContent className="p-8 text-center">
            <AlertTriangle className="h-16 w-16 text-amber-500 mx-auto mb-3 opacity-60" />
            <h2 className="text-xl font-semibold text-amber-800">No Subjects Available</h2>
            <p className="text-amber-600 mt-1">No subjects found from your locked timetable. Please contact your HOD if you believe this is an error.</p>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-3">
          {data?.subjects?.map((s) => (
            <Card key={`${s.subject_id}_${s.lecturer_id}`} className={`border-l-4 ${s.feedback_submitted ? 'border-l-emerald-500 opacity-60' : 'border-l-[#A81818]'}`}>
              <CardContent className="p-4 flex items-center justify-between">
                <div>
                  <p className="font-semibold text-stone-800">{s.subject_name}</p>
                  <p className="text-sm text-stone-500">{s.lecturer_name} ({s.subject_type})</p>
                </div>
                {s.feedback_submitted ? (
                  <Badge className="bg-emerald-100 text-emerald-700"><CheckCircle className="h-3 w-3 mr-1" /> Submitted</Badge>
                ) : (
                  <Button size="sm" className="bg-[#A81818] hover:bg-[#8B1414]" onClick={() => { setActiveFeedback(s); setRatings({}); setComment(''); }} data-testid={`fill-feedback-${s.subject_id}`}>
                    <Star className="h-4 w-4 mr-1" /> Fill Feedback
                  </Button>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Feedback Form Dialog */}
      <Dialog open={!!activeFeedback} onOpenChange={() => setActiveFeedback(null)}>
        <DialogContent className="max-w-2xl max-h-[85vh] overflow-y-auto" data-testid="feedback-form-dialog">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Star className="h-5 w-5 text-[#A81818]" />
              Feedback: {activeFeedback?.subject_name}
            </DialogTitle>
            <p className="text-sm text-stone-500">{activeFeedback?.lecturer_name} | {activeFeedback?.subject_type}</p>
          </DialogHeader>

          <Alert className="border-amber-200 bg-amber-50">
            <AlertDescription className="text-amber-700 text-xs">
              This feedback is <strong>anonymous</strong> and <strong>cannot be edited</strong> after submission. Rate each question on a scale of <strong>1 (Poor) to 10 (Excellent)</strong>.
            </AlertDescription>
          </Alert>

          <div className="space-y-4">
            {data?.questions?.map((q) => (
              <div key={q.id} className="space-y-2">
                <Label className="text-sm"><span className="text-stone-400 mr-1">Q{q.id}.</span> {q.text}</Label>
                <div className="flex gap-1.5 flex-wrap">
                  {[1,2,3,4,5,6,7,8,9,10].map(n => (
                    <button key={n} onClick={() => setRatings(prev => ({ ...prev, [String(q.id)]: n }))}
                      className={`w-9 h-9 rounded-lg text-sm font-medium border-2 transition-all ${
                        ratings[String(q.id)] === n
                          ? 'bg-[#A81818] text-white border-[#A81818] scale-110'
                          : ratings[String(q.id)] >= n
                          ? 'bg-red-100 border-red-300 text-red-700'
                          : 'bg-stone-50 border-stone-200 text-stone-600 hover:border-stone-400'
                      }`}
                      data-testid={`rating-q${q.id}-${n}`}
                    >{n}</button>
                  ))}
                </div>
              </div>
            ))}

            <div className="pt-2 border-t">
              <Label className="text-sm">Additional Comments (Optional & Anonymous)</Label>
              <Textarea
                value={comment}
                onChange={(e) => setComment(e.target.value)}
                placeholder="Share constructive feedback... (visible only to Super Admin)"
                rows={3}
                className="mt-1"
                data-testid="feedback-comment"
              />
              <p className="text-[11px] text-stone-400 mt-1">Comments are visible only to Super Admin, not to lecturers or HOD.</p>
            </div>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setActiveFeedback(null)}>Cancel</Button>
            <Button className="bg-[#A81818] hover:bg-[#8B1414]" onClick={handleSubmit} disabled={submitting} data-testid="submit-feedback-btn">
              {submitting ? <><Loader2 className="h-4 w-4 mr-2 animate-spin" />Submitting...</> : 'Submit Feedback'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

// ======================== LECTURER ========================
function LecturerFeedback() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetch = async () => {
      try {
        const res = await feedbackAPI.getLecturerReport();
        setReport(res.data);
      } catch { /* silent */ }
      finally { setLoading(false); }
    };
    fetch();
  }, []);

  const handlePrint = () => window.print();

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="h-8 w-8 animate-spin text-[#A81818]" /></div>;

  if (report?.not_released) return (
    <div className="text-center py-16 text-stone-400" data-testid="feedback-not-released">
      <Lock className="h-16 w-16 mx-auto mb-3 opacity-30" />
      <p className="text-lg font-medium text-stone-600">Feedback Results Not Yet Released</p>
      <p className="text-sm mt-1">The Super Admin has not released feedback results yet. Please check back later.</p>
    </div>
  );

  if (!report?.subjects?.length) return (
    <div className="text-center py-16 text-stone-400" data-testid="no-feedback">
      <MessageSquare className="h-16 w-16 mx-auto mb-3 opacity-30" />
      <p className="text-lg">No feedback received yet</p>
      <p className="text-sm mt-1">Feedback reports will appear here after students submit their responses.</p>
    </div>
  );

  return (
    <div className="space-y-6 animate-fade-in" data-testid="lecturer-feedback-page">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-heading text-2xl font-bold text-stone-800">My Feedback Report</h1>
          <p className="text-stone-500">Student feedback on teaching effectiveness</p>
        </div>
        <Button variant="outline" onClick={handlePrint} data-testid="print-report-btn">
          <Printer className="h-4 w-4 mr-2" /> Print Report
        </Button>
      </div>

      {/* Printable Report */}
      <div className="print:p-8" id="feedback-report">
        <div className="text-center mb-6 print:mb-8">
          <img src="/sgi-banner.jpg" alt="SGI" className="h-20 mx-auto mb-2" onError={(e) => { e.target.style.display = 'none'; }} />
          <h2 className="text-lg font-bold text-stone-800">DEPARTMENT OF {report.department?.toUpperCase()}</h2>
          <h3 className="text-base font-semibold text-stone-600">STUDENT FEEDBACK ON TEACHING - LEARNING PROCESS</h3>
          <p className="text-sm text-stone-500 mt-1">
            Faculty: <strong>{report.lecturer_name}</strong>
            {report.subjects?.[0]?.feedback_term && ` | ${report.subjects[0].feedback_term}`}
            {report.subjects?.[0]?.year && ` | Year ${report.subjects[0].year}`}
          </p>
        </div>

        <div className="overflow-x-auto">
          <Table className="border">
            <TableHeader>
              <TableRow className="bg-stone-100">
                <TableHead className="text-xs font-bold border text-center">Subject</TableHead>
                {report.questions?.map(q => (
                  <TableHead key={q.id} className="text-xs font-bold border text-center w-14" title={q.text}>Q{q.id}</TableHead>
                ))}
                <TableHead className="text-xs font-bold border text-center bg-[#A81818]/10">Average</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {report.subjects?.map((s) => (
                <TableRow key={s.subject_id}>
                  <TableCell className="text-sm border font-medium">
                    {s.subject_name}
                    <span className={`text-[10px] ml-1.5 px-1.5 py-0.5 rounded ${s.subject_type === 'practical' ? 'bg-amber-100 text-amber-700' : 'bg-blue-100 text-blue-700'}`}>
                      {s.subject_type === 'practical' ? 'Practical' : 'Theory'}
                    </span>
                    <span className="text-xs text-stone-400 ml-1">({s.total_responses} responses)</span>
                  </TableCell>
                  {report.questions?.map(q => {
                    const val = s.question_averages?.[String(q.id)];
                    return (
                      <TableCell key={q.id} className={`text-sm border text-center font-medium ${val >= 8 ? 'text-emerald-600' : val >= 6 ? 'text-amber-600' : val ? 'text-red-600' : 'text-stone-300'}`}>
                        {val?.toFixed(1) || '-'}
                      </TableCell>
                    );
                  })}
                  <TableCell className="text-sm border text-center font-bold text-[#A81818] bg-[#A81818]/5">
                    {s.overall_average?.toFixed(1) || '-'}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>

        {/* Question Legend */}
        <div className="mt-4 text-xs text-stone-500 space-y-0.5">
          <p className="font-medium text-stone-600">Questions:</p>
          {report.questions?.map(q => (
            <p key={q.id}>Q{q.id}: {q.text}</p>
          ))}
        </div>

        {/* Signature lines */}
        <div className="mt-12 flex justify-between px-8 print:mt-20">
          <div className="text-center">
            <div className="w-40 border-b border-stone-400 mb-1"></div>
            <p className="text-sm text-stone-600">HOD Signature</p>
          </div>
          <div className="text-center">
            <div className="w-40 border-b border-stone-400 mb-1"></div>
            <p className="text-sm text-stone-600">Director Signature</p>
          </div>
        </div>
      </div>
    </div>
  );
}


// ======================== HOD FEEDBACK ========================
function HODFeedback() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const res = await feedbackAPI.getHodDepartmentReport();
        setReport(res.data);
      } catch { /* silent */ }
      finally { setLoading(false); }
    };
    load();
  }, []);

  const handlePrint = () => window.print();

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="h-8 w-8 animate-spin text-[#A81818]" /></div>;

  if (report?.not_released) return (
    <div className="text-center py-16 text-stone-400" data-testid="hod-feedback-not-released">
      <Lock className="h-16 w-16 mx-auto mb-3 opacity-30" />
      <p className="text-lg font-medium text-stone-600">Feedback Results Not Yet Released</p>
      <p className="text-sm mt-1">The Super Admin has not released feedback results yet. Please check back later.</p>
    </div>
  );

  if (!report?.lecturers?.length) return (
    <div className="text-center py-16 text-stone-400" data-testid="hod-no-feedback">
      <MessageSquare className="h-16 w-16 mx-auto mb-3 opacity-30" />
      <p className="text-lg">No feedback data available</p>
      <p className="text-sm mt-1">Feedback reports will appear here once students submit and Super Admin releases results.</p>
    </div>
  );

  // Group lecturers by name for faculty-wise display
  const facultyMap = {};
  for (const l of report.lecturers) {
    if (!facultyMap[l.lecturer_id]) {
      facultyMap[l.lecturer_id] = { name: l.lecturer_name, subjects: [] };
    }
    facultyMap[l.lecturer_id].subjects.push(l);
  }
  const facultyList = Object.entries(facultyMap).map(([id, f]) => ({
    id, name: f.name,
    subjects: f.subjects,
    overall: f.subjects.length > 0 ? +(f.subjects.reduce((a, b) => a + b.overall_average, 0) / f.subjects.length).toFixed(2) : 0,
    totalResponses: f.subjects.reduce((a, b) => a + b.total_responses, 0),
  })).sort((a, b) => b.overall - a.overall);

  return (
    <div className="space-y-6 animate-fade-in" data-testid="hod-feedback-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="font-heading text-2xl font-bold text-stone-800">Department Feedback Report</h1>
          <p className="text-stone-500">{report.department} Department {report.feedback_term && `| ${report.feedback_term}`}</p>
        </div>
        <Button variant="outline" onClick={handlePrint} data-testid="hod-print-btn">
          <Printer className="h-4 w-4 mr-2" /> Print All
        </Button>
      </div>

      {/* Faculty-wise Cards */}
      <div className="space-y-4" id="hod-feedback-report">
        {facultyList.map((fac) => (
          <Card key={fac.id} className="border-l-4 border-l-[#A81818] print:break-inside-avoid">
            <CardHeader className="p-4 pb-2">
              <div className="flex items-center justify-between">
                <CardTitle className="text-base">{fac.name}</CardTitle>
                <div className="flex items-center gap-3">
                  <Badge className="bg-stone-100 text-stone-700 text-xs">{fac.totalResponses} responses</Badge>
                  <span className={`text-lg font-bold ${fac.overall >= 8 ? 'text-emerald-600' : fac.overall >= 6 ? 'text-amber-600' : 'text-red-600'}`}>
                    {fac.overall.toFixed(1)}/10
                  </span>
                </div>
              </div>
            </CardHeader>
            <CardContent className="p-4 pt-0">
              <div className="overflow-x-auto">
                <Table>
                  <TableHeader>
                    <TableRow className="bg-stone-50">
                      <TableHead className="text-xs">Subject</TableHead>
                      <TableHead className="text-xs text-center">Responses</TableHead>
                      {report.questions?.map(q => (
                        <TableHead key={q.id} className="text-xs text-center w-12" title={q.text}>Q{q.id}</TableHead>
                      ))}
                      <TableHead className="text-xs text-center font-bold">Avg</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {fac.subjects.map((s, i) => (
                      <TableRow key={i}>
                        <TableCell className="text-sm">
                          {s.subject_name}
                          <span className={`text-[10px] ml-1.5 px-1.5 py-0.5 rounded ${s.subject_type === 'practical' ? 'bg-amber-100 text-amber-700' : 'bg-blue-100 text-blue-700'}`}>
                            {s.subject_type === 'practical' ? 'Prac' : 'Theory'}
                          </span>
                          <span className="text-xs text-stone-400 ml-1">(Y{s.year} {s.division})</span>
                        </TableCell>
                        <TableCell className="text-sm text-center">{s.total_responses}</TableCell>
                        {report.questions?.map(q => {
                          const val = s.question_averages?.[String(q.id)];
                          return (
                            <TableCell key={q.id} className={`text-sm text-center font-medium ${val >= 8 ? 'text-emerald-600' : val >= 6 ? 'text-amber-600' : val ? 'text-red-600' : 'text-stone-300'}`}>
                              {val?.toFixed(1) || '-'}
                            </TableCell>
                          );
                        })}
                        <TableCell className="text-sm text-center font-bold text-[#A81818]">{s.overall_average?.toFixed(1)}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            </CardContent>
          </Card>
        ))}

        {/* Question Legend */}
        <div className="text-xs text-stone-500 space-y-0.5 print:mt-8">
          <p className="font-medium text-stone-600">Questions:</p>
          {report.questions?.map(q => <p key={q.id}>Q{q.id}: {q.text}</p>)}
        </div>

        {/* Signatures */}
        <div className="mt-12 flex justify-between px-8 print:mt-20">
          <div className="text-center">
            <div className="w-40 border-b border-stone-400 mb-1"></div>
            <p className="text-sm text-stone-600">HOD Signature</p>
          </div>
          <div className="text-center">
            <div className="w-40 border-b border-stone-400 mb-1"></div>
            <p className="text-sm text-stone-600">Director Signature</p>
          </div>
        </div>
      </div>
    </div>
  );
}
