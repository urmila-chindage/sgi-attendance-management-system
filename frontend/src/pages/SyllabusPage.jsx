import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { syllabusAPI, subjectAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Badge } from '../components/ui/badge';
import { Progress } from '../components/ui/progress';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '../components/ui/select';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '../components/ui/table';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '../components/ui/dialog';
import { Checkbox } from '../components/ui/checkbox';
import {
  BookOpen, Upload, Download, Plus, Loader2, CheckCircle, XCircle,
  BarChart3, FileSpreadsheet, Trash2, TrendingUp, TrendingDown, Minus,
  Clock, Target, Beaker, GraduationCap, AlertTriangle, ArrowRight,
} from 'lucide-react';
import { useDepartments } from '../hooks/useDepartments';

export default function SyllabusPage() {
  const { user } = useAuth();
  const { departments: dynamicBranches } = useDepartments();
  const isHOD = user?.role === 'hod';
  const [activeTab, setActiveTab] = useState('plans');
  const [plans, setPlans] = useState([]);
  const [analytics, setAnalytics] = useState([]);
  const [loading, setLoading] = useState(false);
  const [subjects, setSubjects] = useState([]);

  // Create plan form
  const [showCreate, setShowCreate] = useState(false);
  const [createForm, setCreateForm] = useState({
    subject_id: '', branch: user?.department || '', year: '',
    division: '', term_start: '', term_end: '',
    weekly_theory_hours: '', weekly_practical_hours: '',
  });

  // Upload dialog
  const [uploadPlanId, setUploadPlanId] = useState(null);
  const [uploadFile, setUploadFile] = useState(null);
  const [uploading, setUploading] = useState(false);

  // Coverage dialog
  const [coveragePlan, setCoveragePlan] = useState(null);
  const [coverageType, setCoverageType] = useState('theory');

  // HOD filters
  const [hodYear, setHodYear] = useState('');
  const [hodDiv, setHodDiv] = useState('');

  const fetchPlans = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (isHOD && hodYear) params.year = hodYear;
      const res = await syllabusAPI.getPlans(params);
      setPlans(res.data);
    } catch { toast.error('Failed to fetch plans'); }
    finally { setLoading(false); }
  }, [isHOD, hodYear]);

  const fetchAnalytics = useCallback(async () => {
    try {
      const params = {};
      if (isHOD && hodYear) params.year = hodYear;
      if (isHOD && hodDiv) params.division = hodDiv;
      const res = await syllabusAPI.getAnalytics(params);
      setAnalytics(res.data);
    } catch { /* silent */ }
  }, [isHOD, hodYear, hodDiv]);

  const fetchSubjects = async (branch, year) => {
    try {
      const res = await subjectAPI.getSubjects({ branch, year: parseInt(year) });
      setSubjects(res.data);
    } catch { /* silent */ }
  };

  useEffect(() => { fetchPlans(); fetchAnalytics(); }, [fetchPlans, fetchAnalytics]);

  useEffect(() => {
    if (createForm.branch && createForm.year) {
      fetchSubjects(createForm.branch, createForm.year);
    }
  }, [createForm.branch, createForm.year]);

  const handleCreatePlan = async () => {
    try {
      await syllabusAPI.createPlan(createForm);
      toast.success('Syllabus plan created! Download the template to add topics.');
      setShowCreate(false);
      setCreateForm({ subject_id: '', branch: user?.department || '', year: '', division: '', term_start: '', term_end: '', weekly_theory_hours: '', weekly_practical_hours: '' });
      fetchPlans();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to create plan');
    }
  };

  const handleDownloadTemplate = async (planId) => {
    try {
      const blob = await syllabusAPI.downloadTemplate(planId);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `syllabus_plan_template.xlsx`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
      toast.success('Template downloaded');
    } catch { toast.error('Download failed'); }
  };

  const handleUploadTemplate = async () => {
    if (!uploadFile || !uploadPlanId) return;
    setUploading(true);
    try {
      const res = await syllabusAPI.uploadTemplate(uploadPlanId, uploadFile);
      toast.success(res.data.message);
      setUploadPlanId(null);
      setUploadFile(null);
      fetchPlans();
      fetchAnalytics();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Upload failed');
    } finally { setUploading(false); }
  };

  const handleDeletePlan = async (planId) => {
    if (!window.confirm('Delete this syllabus plan?')) return;
    try {
      await syllabusAPI.deletePlan(planId);
      toast.success('Plan deleted');
      fetchPlans();
      fetchAnalytics();
    } catch { toast.error('Failed to delete'); }
  };

  const handleMarkCoverage = async (plan, topicNos, type) => {
    try {
      await syllabusAPI.markCoverage({
        plan_id: plan.id,
        topics_covered: type === 'theory' ? topicNos : [],
        practicals_covered: type === 'practical' ? topicNos : [],
        type,
        date: new Date().toISOString().split('T')[0],
      });
      toast.success('Coverage updated!');
      setCoveragePlan(null);
      fetchPlans();
      fetchAnalytics();
    } catch { toast.error('Failed to save coverage'); }
  };

  const handleDownloadReport = async () => {
    try {
      const params = {};
      if (hodYear) params.year = hodYear;
      if (hodDiv) params.division = hodDiv;
      const blob = await syllabusAPI.downloadReport(params);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'Syllabus_Completion_Report.xlsx';
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
      toast.success('Report downloaded');
    } catch { toast.error('Download failed'); }
  };

  const getStatusBadge = (status) => {
    if (status === 'on_track') return <Badge className="bg-emerald-100 text-emerald-700 border-emerald-200"><TrendingUp className="h-3 w-3 mr-1" />On Track</Badge>;
    if (status === 'slightly_behind') return <Badge className="bg-amber-100 text-amber-700 border-amber-200"><Minus className="h-3 w-3 mr-1" />Slightly Behind</Badge>;
    return <Badge className="bg-red-100 text-red-700 border-red-200"><TrendingDown className="h-3 w-3 mr-1" />Behind</Badge>;
  };

  return (
    <div className="space-y-6 animate-fade-in" data-testid="syllabus-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-heading text-2xl font-bold text-stone-800">
            {isHOD ? 'Syllabus Completion Tracking' : 'My Syllabus Plans'}
          </h1>
          <p className="text-stone-500">Manage lesson plans and track syllabus completion</p>
        </div>
        <div className="flex gap-2">
          {!isHOD && (
            <Button className="bg-[#A81818] hover:bg-[#8B1414]" onClick={() => setShowCreate(true)} data-testid="create-plan-btn">
              <Plus className="h-4 w-4 mr-2" /> New Plan
            </Button>
          )}
          {isHOD && (
            <Button variant="outline" onClick={handleDownloadReport} data-testid="download-report-btn">
              <FileSpreadsheet className="h-4 w-4 mr-2" /> Download Report
            </Button>
          )}
        </div>
      </div>

      {/* HOD Filters */}
      {isHOD && (
        <Card>
          <CardContent className="p-4">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <Label>Year</Label>
                <Select value={hodYear} onValueChange={setHodYear}>
                  <SelectTrigger><SelectValue placeholder="All Years" /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all_years">All Years</SelectItem>
                    {[1,2,3].map(y => <SelectItem key={y} value={String(y)}>Year {y}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label>Division</Label>
                <Select value={hodDiv} onValueChange={setHodDiv}>
                  <SelectTrigger><SelectValue placeholder="All Divisions" /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all_divs">All</SelectItem>
                    {['A','B','C','NA'].map(d => <SelectItem key={d} value={d}>{d}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList className="grid w-full grid-cols-2 max-w-md">
          <TabsTrigger value="plans" className="flex items-center gap-1.5" data-testid="tab-plans">
            <BookOpen className="h-4 w-4" /> Plans
          </TabsTrigger>
          <TabsTrigger value="analytics" className="flex items-center gap-1.5" data-testid="tab-analytics">
            <BarChart3 className="h-4 w-4" /> Analytics
          </TabsTrigger>
        </TabsList>

        {/* Plans Tab */}
        <TabsContent value="plans">
          {loading ? (
            <div className="flex items-center justify-center py-16"><Loader2 className="h-8 w-8 animate-spin text-[#A81818]" /></div>
          ) : plans.length > 0 ? (
            <div className="grid gap-4">
              {plans.map((plan) => {
                const theoryDone = plan.theory_topics?.filter(t => t.completed).length || 0;
                const theoryTotal = plan.theory_topics?.length || 0;
                const pracDone = plan.practical_topics?.filter(t => t.completed).length || 0;
                const pracTotal = plan.practical_topics?.length || 0;
                const theoryPct = theoryTotal ? Math.round((theoryDone / theoryTotal) * 100) : 0;
                const pracPct = pracTotal ? Math.round((pracDone / pracTotal) * 100) : 0;

                return (
                  <Card key={plan.id} className="border-l-4 border-l-[#A81818]" data-testid={`plan-${plan.id}`}>
                    <CardContent className="p-4">
                      <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-4">
                        <div className="flex-1 space-y-3">
                          <div className="flex items-center gap-3 flex-wrap">
                            <h3 className="font-semibold text-lg text-stone-800">{plan.subject_name}</h3>
                            {isHOD && <span className="text-sm text-stone-500">by {plan.lecturer_name}</span>}
                            <Badge variant="outline" className="text-xs">
                              Y{plan.year} {plan.division} | {plan.branch}
                            </Badge>
                          </div>
                          <div className="flex flex-wrap gap-4 text-sm text-stone-500">
                            <span className="flex items-center gap-1"><Clock className="h-3.5 w-3.5" /> {plan.term_start} to {plan.term_end}</span>
                            <span>{plan.total_weeks} weeks</span>
                            <span>{plan.weekly_theory_hours}h/wk theory</span>
                            <span>{plan.weekly_practical_hours}h/wk practical</span>
                          </div>

                          {/* Progress Bars */}
                          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-3">
                            <div>
                              <div className="flex justify-between text-xs mb-1">
                                <span className="text-stone-600 flex items-center gap-1"><GraduationCap className="h-3 w-3" /> Theory</span>
                                <span className="font-medium">{theoryDone}/{theoryTotal} ({theoryPct}%)</span>
                              </div>
                              <Progress value={theoryPct} className="h-2" />
                            </div>
                            <div>
                              <div className="flex justify-between text-xs mb-1">
                                <span className="text-stone-600 flex items-center gap-1"><Beaker className="h-3 w-3" /> Practical</span>
                                <span className="font-medium">{pracDone}/{pracTotal} ({pracPct}%)</span>
                              </div>
                              <Progress value={pracPct} className="h-2" />
                            </div>
                          </div>
                        </div>

                        {/* Actions */}
                        {!isHOD && (
                          <div className="flex flex-wrap gap-2">
                            <Button variant="outline" size="sm" onClick={() => handleDownloadTemplate(plan.id)} data-testid={`download-tmpl-${plan.id}`}>
                              <Download className="h-3.5 w-3.5 mr-1" /> Template
                            </Button>
                            <Button variant="outline" size="sm" onClick={() => setUploadPlanId(plan.id)} data-testid={`upload-tmpl-${plan.id}`}>
                              <Upload className="h-3.5 w-3.5 mr-1" /> Upload
                            </Button>
                            {(theoryTotal > 0 || pracTotal > 0) && (
                              <Button size="sm" className="bg-[#A81818] hover:bg-[#8B1414]" onClick={() => setCoveragePlan(plan)} data-testid={`mark-coverage-${plan.id}`}>
                                <CheckCircle className="h-3.5 w-3.5 mr-1" /> Mark Coverage
                              </Button>
                            )}
                            <Button variant="ghost" size="sm" onClick={() => handleDeletePlan(plan.id)} className="text-red-500 hover:text-red-700">
                              <Trash2 className="h-3.5 w-3.5" />
                            </Button>
                          </div>
                        )}
                      </div>

                      {/* Topic lists */}
                      {theoryTotal > 0 && (
                        <details className="mt-3">
                          <summary className="text-sm font-medium text-stone-600 cursor-pointer hover:text-[#A81818]">
                            View Theory Topics ({theoryDone}/{theoryTotal} completed)
                          </summary>
                          <div className="mt-2 max-h-48 overflow-y-auto">
                            <Table>
                              <TableHeader>
                                <TableRow>
                                  <TableHead className="text-xs w-12">#</TableHead>
                                  <TableHead className="text-xs">Unit</TableHead>
                                  <TableHead className="text-xs">Topic</TableHead>
                                  <TableHead className="text-xs w-16">Hrs</TableHead>
                                  <TableHead className="text-xs w-20">Status</TableHead>
                                </TableRow>
                              </TableHeader>
                              <TableBody>
                                {plan.theory_topics.map((t) => (
                                  <TableRow key={t.topic_no} className={t.completed ? 'bg-emerald-50/50' : ''}>
                                    <TableCell className="text-xs">{t.topic_no}</TableCell>
                                    <TableCell className="text-xs">{t.unit}</TableCell>
                                    <TableCell className="text-xs">{t.title}</TableCell>
                                    <TableCell className="text-xs text-center">{t.planned_hours}</TableCell>
                                    <TableCell>
                                      {t.completed
                                        ? <CheckCircle className="h-4 w-4 text-emerald-500" />
                                        : <XCircle className="h-4 w-4 text-stone-300" />}
                                    </TableCell>
                                  </TableRow>
                                ))}
                              </TableBody>
                            </Table>
                          </div>
                        </details>
                      )}
                      {pracTotal > 0 && (
                        <details className="mt-2">
                          <summary className="text-sm font-medium text-stone-600 cursor-pointer hover:text-[#A81818]">
                            View Practical Topics ({pracDone}/{pracTotal} completed)
                          </summary>
                          <div className="mt-2 max-h-48 overflow-y-auto">
                            <Table>
                              <TableHeader>
                                <TableRow>
                                  <TableHead className="text-xs w-12">#</TableHead>
                                  <TableHead className="text-xs">Practical</TableHead>
                                  <TableHead className="text-xs w-16">Hrs</TableHead>
                                  <TableHead className="text-xs w-20">Status</TableHead>
                                </TableRow>
                              </TableHeader>
                              <TableBody>
                                {plan.practical_topics.map((p) => (
                                  <TableRow key={p.practical_no} className={p.completed ? 'bg-emerald-50/50' : ''}>
                                    <TableCell className="text-xs">{p.practical_no}</TableCell>
                                    <TableCell className="text-xs">{p.title}</TableCell>
                                    <TableCell className="text-xs text-center">{p.planned_hours}</TableCell>
                                    <TableCell>
                                      {p.completed
                                        ? <CheckCircle className="h-4 w-4 text-emerald-500" />
                                        : <XCircle className="h-4 w-4 text-stone-300" />}
                                    </TableCell>
                                  </TableRow>
                                ))}
                              </TableBody>
                            </Table>
                          </div>
                        </details>
                      )}
                    </CardContent>
                  </Card>
                );
              })}
            </div>
          ) : (
            <div className="text-center py-16 text-stone-400">
              <BookOpen className="h-16 w-16 mx-auto mb-3 opacity-30" />
              <p className="text-lg">{isHOD ? 'No syllabus plans found for this filter' : 'No syllabus plans yet'}</p>
              {!isHOD && <p className="text-sm mt-1">Click "New Plan" to create your first lesson plan</p>}
            </div>
          )}
        </TabsContent>

        {/* Analytics Tab */}
        <TabsContent value="analytics">
          {analytics.length > 0 ? (
            <div className="space-y-4">
              {/* Summary cards */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <Card className="border-l-4 border-l-stone-400">
                  <CardContent className="p-3 text-center">
                    <p className="text-2xl font-bold">{analytics.length}</p>
                    <p className="text-xs text-stone-500">Total Subjects</p>
                  </CardContent>
                </Card>
                <Card className="border-l-4 border-l-emerald-500">
                  <CardContent className="p-3 text-center">
                    <p className="text-2xl font-bold text-emerald-600">{analytics.filter(a => a.status === 'on_track').length}</p>
                    <p className="text-xs text-stone-500">On Track</p>
                  </CardContent>
                </Card>
                <Card className="border-l-4 border-l-amber-500">
                  <CardContent className="p-3 text-center">
                    <p className="text-2xl font-bold text-amber-600">{analytics.filter(a => a.status === 'slightly_behind').length}</p>
                    <p className="text-xs text-stone-500">Slightly Behind</p>
                  </CardContent>
                </Card>
                <Card className="border-l-4 border-l-red-500">
                  <CardContent className="p-3 text-center">
                    <p className="text-2xl font-bold text-red-600">{analytics.filter(a => a.status === 'behind').length}</p>
                    <p className="text-xs text-stone-500">Behind</p>
                  </CardContent>
                </Card>
              </div>

              {/* Subject-wise analytics */}
              <div className="space-y-3">
                {analytics.map((a) => (
                  <Card key={a.plan_id} data-testid={`analytics-${a.plan_id}`}>
                    <CardContent className="p-4">
                      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-3">
                        <div>
                          <div className="flex items-center gap-2">
                            <h3 className="font-semibold text-stone-800">{a.subject_name}</h3>
                            {getStatusBadge(a.status)}
                          </div>
                          {isHOD && <p className="text-sm text-stone-500">{a.lecturer_name} | Y{a.year} {a.division}</p>}
                        </div>
                        <div className="flex items-center gap-3 text-sm">
                          <span className="flex items-center gap-1 text-stone-500">
                            <Target className="h-3.5 w-3.5" /> Time: {a.time_progress}%
                          </span>
                        </div>
                      </div>

                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                        {/* Theory */}
                        <div className="space-y-1.5">
                          <div className="flex justify-between text-xs">
                            <span className="font-medium text-stone-600">Theory Syllabus</span>
                            <span className={`font-bold ${a.theory_completion_pct >= a.time_progress ? 'text-emerald-600' : 'text-amber-600'}`}>
                              {a.theory_completion_pct}%
                            </span>
                          </div>
                          <Progress value={a.theory_completion_pct} className="h-2.5" />
                          <div className="flex justify-between text-[11px] text-stone-400">
                            <span>{a.theory_topics_completed}/{a.theory_topics_total} topics</span>
                            <span>Plan: {a.total_theory_planned}h</span>
                          </div>
                        </div>

                        {/* Practical */}
                        <div className="space-y-1.5">
                          <div className="flex justify-between text-xs">
                            <span className="font-medium text-stone-600">Practical Syllabus</span>
                            <span className={`font-bold ${a.practical_completion_pct >= a.time_progress ? 'text-emerald-600' : 'text-amber-600'}`}>
                              {a.practical_completion_pct}%
                            </span>
                          </div>
                          <Progress value={a.practical_completion_pct} className="h-2.5" />
                          <div className="flex justify-between text-[11px] text-stone-400">
                            <span>{a.practical_topics_completed}/{a.practical_topics_total} topics</span>
                            <span>Plan: {a.total_practical_planned}h</span>
                          </div>
                        </div>

                        {/* Overall */}
                        <div className="space-y-1.5">
                          <div className="flex justify-between text-xs">
                            <span className="font-medium text-stone-600">Overall Coverage</span>
                            <span className="font-bold text-[#A81818]">{a.coverage_of_marks}%</span>
                          </div>
                          <Progress value={a.coverage_of_marks} className="h-2.5" />
                          <div className="flex justify-between text-[11px] text-stone-400">
                            <span>Expected: {a.time_progress}%</span>
                            <span>{a.total_weeks} weeks term</span>
                          </div>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            </div>
          ) : (
            <div className="text-center py-16 text-stone-400">
              <BarChart3 className="h-16 w-16 mx-auto mb-3 opacity-30" />
              <p className="text-lg">No analytics data yet</p>
              <p className="text-sm mt-1">Create syllabus plans and upload topics to see analytics</p>
            </div>
          )}
        </TabsContent>
      </Tabs>

      {/* Create Plan Dialog */}
      <Dialog open={showCreate} onOpenChange={setShowCreate}>
        <DialogContent className="max-w-lg" data-testid="create-plan-dialog">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2"><Plus className="h-5 w-5 text-[#A81818]" /> Create Syllabus Plan</DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label>Branch</Label>
                <Select value={createForm.branch} onValueChange={(v) => setCreateForm(p => ({ ...p, branch: v, subject_id: '' }))}>
                  <SelectTrigger><SelectValue placeholder="Branch" /></SelectTrigger>
                  <SelectContent>
                    {dynamicBranches.map(b => <SelectItem key={b.value} value={b.value}>{b.label}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label>Year</Label>
                <Select value={createForm.year} onValueChange={(v) => setCreateForm(p => ({ ...p, year: v, subject_id: '' }))}>
                  <SelectTrigger><SelectValue placeholder="Year" /></SelectTrigger>
                  <SelectContent>
                    {[1,2,3].map(y => <SelectItem key={y} value={String(y)}>Year {y}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label>Division</Label>
                <Input value={createForm.division} onChange={(e) => setCreateForm(p => ({ ...p, division: e.target.value }))} placeholder="e.g. A, B, NA" />
              </div>
              <div>
                <Label>Subject</Label>
                <Select value={createForm.subject_id} onValueChange={(v) => setCreateForm(p => ({ ...p, subject_id: v }))}>
                  <SelectTrigger><SelectValue placeholder="Select" /></SelectTrigger>
                  <SelectContent>
                    {subjects.map(s => <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label>Term Start</Label>
                <Input type="date" value={createForm.term_start} onChange={(e) => setCreateForm(p => ({ ...p, term_start: e.target.value }))} />
              </div>
              <div>
                <Label>Term End</Label>
                <Input type="date" value={createForm.term_end} onChange={(e) => setCreateForm(p => ({ ...p, term_end: e.target.value }))} />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label>Weekly Theory Hours</Label>
                <Input type="number" min="0" value={createForm.weekly_theory_hours} onChange={(e) => setCreateForm(p => ({ ...p, weekly_theory_hours: e.target.value }))} />
              </div>
              <div>
                <Label>Weekly Practical Hours</Label>
                <Input type="number" min="0" value={createForm.weekly_practical_hours} onChange={(e) => setCreateForm(p => ({ ...p, weekly_practical_hours: e.target.value }))} />
              </div>
            </div>
            {createForm.term_start && createForm.term_end && (
              <div className="bg-stone-50 rounded p-3 text-sm text-stone-600">
                <p><strong>Calculated:</strong></p>
                <p>Weeks: {Math.ceil((new Date(createForm.term_end) - new Date(createForm.term_start)) / (7 * 24 * 60 * 60 * 1000))}</p>
                <p>Total Theory: {Math.ceil((new Date(createForm.term_end) - new Date(createForm.term_start)) / (7 * 24 * 60 * 60 * 1000)) * (parseInt(createForm.weekly_theory_hours) || 0)} hours</p>
                <p>Total Practical: {Math.ceil((new Date(createForm.term_end) - new Date(createForm.term_start)) / (7 * 24 * 60 * 60 * 1000)) * (parseInt(createForm.weekly_practical_hours) || 0)} hours</p>
              </div>
            )}
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowCreate(false)}>Cancel</Button>
            <Button className="bg-[#A81818] hover:bg-[#8B1414]" onClick={handleCreatePlan}
              disabled={!createForm.subject_id || !createForm.term_start || !createForm.term_end}>
              Create Plan
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Upload Template Dialog */}
      <Dialog open={!!uploadPlanId} onOpenChange={() => setUploadPlanId(null)}>
        <DialogContent data-testid="upload-dialog">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2"><Upload className="h-5 w-5 text-[#A81818]" /> Upload Lesson Plan</DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <p className="text-sm text-stone-500">Upload the filled Excel template with your theory and practical topics.</p>
            <Input type="file" accept=".xlsx,.xls" onChange={(e) => setUploadFile(e.target.files?.[0])} data-testid="upload-file-input" />
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setUploadPlanId(null)}>Cancel</Button>
            <Button className="bg-[#A81818] hover:bg-[#8B1414]" onClick={handleUploadTemplate} disabled={!uploadFile || uploading}>
              {uploading ? <><Loader2 className="h-4 w-4 mr-2 animate-spin" />Uploading...</> : 'Upload'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Mark Coverage Dialog */}
      <CoverageDialog plan={coveragePlan} onClose={() => setCoveragePlan(null)} onSave={handleMarkCoverage} />
    </div>
  );
}

function CoverageDialog({ plan, onClose, onSave }) {
  const [type, setType] = useState('theory');
  const [selected, setSelected] = useState([]);

  useEffect(() => {
    setSelected([]);
  }, [type, plan]);

  if (!plan) return null;

  const topics = type === 'theory' ? plan.theory_topics : plan.practical_topics;
  const pending = topics?.filter(t => !t.completed) || [];

  const toggleTopic = (no) => {
    setSelected(prev => prev.includes(no) ? prev.filter(n => n !== no) : [...prev, no]);
  };

  return (
    <Dialog open={!!plan} onOpenChange={onClose}>
      <DialogContent className="max-w-lg max-h-[80vh] overflow-y-auto" data-testid="coverage-dialog">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <CheckCircle className="h-5 w-5 text-[#A81818]" />
            Mark Coverage — {plan.subject_name}
          </DialogTitle>
        </DialogHeader>

        <Tabs value={type} onValueChange={setType}>
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="theory">Theory ({plan.theory_topics?.filter(t => !t.completed).length || 0} pending)</TabsTrigger>
            <TabsTrigger value="practical">Practical ({plan.practical_topics?.filter(t => !t.completed).length || 0} pending)</TabsTrigger>
          </TabsList>
        </Tabs>

        {pending.length > 0 ? (
          <div className="space-y-2 mt-2 max-h-60 overflow-y-auto">
            {pending.map((t) => {
              const no = type === 'theory' ? t.topic_no : t.practical_no;
              return (
                <label key={no} className={`flex items-center gap-3 p-2.5 rounded-lg border cursor-pointer transition-colors ${selected.includes(no) ? 'bg-emerald-50 border-emerald-300' : 'hover:bg-stone-50'}`}>
                  <Checkbox checked={selected.includes(no)} onCheckedChange={() => toggleTopic(no)} />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium truncate">
                      {no}. {type === 'theory' ? t.title : t.title}
                    </p>
                    {type === 'theory' && t.unit && <p className="text-xs text-stone-400">{t.unit}</p>}
                  </div>
                </label>
              );
            })}
          </div>
        ) : (
          <div className="text-center py-8 text-stone-400">
            <CheckCircle className="h-10 w-10 mx-auto mb-2 text-emerald-400" />
            <p>All {type} topics completed!</p>
          </div>
        )}

        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button className="bg-[#A81818] hover:bg-[#8B1414]" onClick={() => onSave(plan, selected, type)} disabled={selected.length === 0}>
            Mark {selected.length} as Covered
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
