import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { iamAPI, userAPI } from '../lib/api';
import { useDepartments } from '../hooks/useDepartments';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Badge } from '../components/ui/badge';
import { Textarea } from '../components/ui/textarea';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '../components/ui/dialog';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../components/ui/table';
import {
  Loader2, ClipboardList, Users, FileCheck2, Plus, Trash2, Edit3,
  Eye, CheckCircle2, XCircle, Clock, Save, Send, ShieldCheck,
} from 'lucide-react';

const ROUNDS = [{ v: 1, label: 'Ist Round' }, { v: 2, label: 'IInd Round' }, { v: 3, label: 'IIIrd Round' }];
const STATUS_META = {
  completed: { label: 'Completed', cls: 'bg-emerald-100 text-emerald-700', icon: CheckCircle2 },
  not_completed: { label: 'Not Completed', cls: 'bg-red-100 text-red-700', icon: XCircle },
  pending: { label: 'Pending', cls: 'bg-amber-100 text-amber-700', icon: Clock },
};

const pctColor = (p) => p >= 80 ? 'text-emerald-600' : p >= 50 ? 'text-amber-600' : 'text-red-600';

export default function AcademicMonitoringPage() {
  const { user } = useAuth();
  const [myRole, setMyRole] = useState(null);

  useEffect(() => {
    iamAPI.getMyRole().then(res => setMyRole(res.data)).catch(() => setMyRole({}));
  }, []);

  if (!myRole) return <div className="flex justify-center py-16"><Loader2 className="h-8 w-8 animate-spin text-[#A81818]" /></div>;

  const isCoordinator = myRole.is_coordinator;
  const canManage = myRole.can_manage;

  return (
    <div className="space-y-5 animate-fade-in" data-testid="academic-monitoring-page">
      <div className="bg-gradient-to-r from-[#A81818] to-[#7a1010] rounded-xl p-5 text-white">
        <h1 className="font-heading text-xl sm:text-2xl font-bold flex items-center gap-2">
          <ShieldCheck className="h-6 w-6" /> Internal Academic Monitoring
        </h1>
        <div className="text-white/70 text-sm mt-0.5 flex items-center flex-wrap gap-2">
          Course file & attendance diary monitoring by the IAM committee
          {isCoordinator && (
            <Badge className="bg-white/20 text-white text-[10px]">
              {myRole.coordinator_type === 'institute' ? 'Institute Academic Coordinator' : `Dept Coordinator — ${myRole.coordinator_department}`}
            </Badge>
          )}
        </div>
      </div>

      <Tabs defaultValue={isCoordinator ? 'review' : 'reports'}>
        <TabsList className={`grid w-full max-w-xl ${isCoordinator ? 'grid-cols-4' : 'grid-cols-3'}`}>
          {isCoordinator && <TabsTrigger value="review" data-testid="tab-conduct-review">Conduct Review</TabsTrigger>}
          <TabsTrigger value="reports" data-testid="tab-reports">Reports</TabsTrigger>
          <TabsTrigger value="checklist" data-testid="tab-checklist">Checklist</TabsTrigger>
          <TabsTrigger value="committee" data-testid="tab-committee">Committee</TabsTrigger>
        </TabsList>

        {isCoordinator && (
          <TabsContent value="review" className="mt-4">
            <ConductReviewTab myRole={myRole} />
          </TabsContent>
        )}
        <TabsContent value="reports" className="mt-4">
          <ReportsTab user={user} myRole={myRole} />
        </TabsContent>
        <TabsContent value="checklist" className="mt-4">
          <ChecklistTab canManage={canManage} />
        </TabsContent>
        <TabsContent value="committee" className="mt-4">
          <CommitteeTab canManage={canManage} />
        </TabsContent>
      </Tabs>
    </div>
  );
}


/* =============== CONDUCT REVIEW TAB =============== */
function ConductReviewTab({ myRole }) {
  const { departments } = useDepartments();
  const isIAC = myRole.coordinator_type === 'institute';
  const [dept, setDept] = useState(isIAC ? '' : myRole.coordinator_department);
  const [round, setRound] = useState('1');
  const [assignment, setAssignment] = useState(null);
  const [staffData, setStaffData] = useState(null);
  const [reviews, setReviews] = useState([]);
  const [loading, setLoading] = useState(false);
  const [reviewTarget, setReviewTarget] = useState(null);

  // Fetch my cross-dept assignment for the selected round
  useEffect(() => {
    if (isIAC) return;
    iamAPI.getAssignments({ round: parseInt(round) })
      .then(res => {
        const a = res.data?.[0] || null;
        setAssignment(a);
        setDept(a ? a.department : myRole.coordinator_department);
      })
      .catch(() => { setAssignment(null); setDept(myRole.coordinator_department); });
  }, [round, isIAC, myRole.coordinator_department]);

  const today = new Date().toISOString().split('T')[0];
  const windowOpen = !assignment || (today >= assignment.start_date && today <= assignment.end_date);

  const load = useCallback(async () => {
    if (!dept) return;
    setLoading(true);
    try {
      const [sRes, rRes] = await Promise.all([
        iamAPI.getStaffSubjects(dept),
        iamAPI.getReviews({ department: dept, round: parseInt(round) }),
      ]);
      setStaffData(sRes.data);
      setReviews(rRes.data);
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to load staff'); }
    finally { setLoading(false); }
  }, [dept, round]);

  useEffect(() => { load(); }, [load]);

  const reviewFor = (staffId, subjectId) =>
    reviews.find(r => r.staff_id === staffId && r.subject_id === subjectId && r.round === parseInt(round));

  return (
    <div className="space-y-4">
      <Card>
        <CardContent className="p-4 flex flex-wrap items-end gap-3">
          {isIAC ? (
            <div>
              <Label className="text-xs">Department</Label>
              <Select value={dept} onValueChange={setDept}>
                <SelectTrigger className="w-64 text-sm" data-testid="review-dept-select"><SelectValue placeholder="Select department" /></SelectTrigger>
                <SelectContent>
                  {departments.map(d => <SelectItem key={d.value} value={d.value}>{d.value}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
          ) : (
            <div><Label className="text-xs">Department</Label><p className="text-sm font-medium py-2">{dept}</p></div>
          )}
          <div>
            <Label className="text-xs">IAM Round</Label>
            <Select value={round} onValueChange={setRound}>
              <SelectTrigger className="w-36 text-sm" data-testid="review-round-select"><SelectValue /></SelectTrigger>
              <SelectContent>
                {ROUNDS.map(r => <SelectItem key={r.v} value={String(r.v)}>{r.label}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {assignment && (
        <div className={`p-3 rounded-lg border text-xs flex items-center gap-2 flex-wrap ${windowOpen ? 'bg-blue-50 border-blue-200 text-blue-800' : 'bg-amber-50 border-amber-200 text-amber-800'}`}
          data-testid="assignment-banner">
          <ShieldCheck className="h-4 w-4 shrink-0" />
          <span>
            For {ROUNDS.find(r => r.v === parseInt(round))?.label}, you are assigned to monitor <strong>{assignment.department}</strong>
            {' '}(window: <strong>{assignment.start_date}</strong> to <strong>{assignment.end_date}</strong>).
            {!windowOpen && ' The monitoring window is currently closed — reviews cannot be submitted.'}
          </span>
        </div>
      )}

      {loading ? (
        <div className="flex justify-center py-10"><Loader2 className="h-6 w-6 animate-spin text-stone-400" /></div>
      ) : !dept ? (
        <p className="text-center text-stone-400 py-8 text-sm">Select a department to begin</p>
      ) : staffData?.staff?.length === 0 ? (
        <p className="text-center text-stone-400 py-8 text-sm">No staff with allotted subjects (timetable) found in {dept}</p>
      ) : (
        <div className="space-y-3">
          {staffData?.staff?.map(st => (
            <Card key={st.staff_id} data-testid={`review-staff-${st.staff_id}`}>
              <CardHeader className="p-4 pb-2">
                <CardTitle className="text-sm flex items-center gap-2">
                  <Users className="h-4 w-4 text-stone-400" /> {st.staff_name}
                  {st.staff_role === 'hod' && <Badge className="bg-violet-100 text-violet-700 text-[10px]">HOD</Badge>}
                </CardTitle>
              </CardHeader>
              <CardContent className="p-4 pt-1">
                <div className="space-y-2">
                  {st.subjects.map(sub => {
                    const rev = reviewFor(st.staff_id, sub.subject_id);
                    return (
                      <div key={sub.subject_id} className="flex items-center justify-between gap-3 p-2.5 bg-stone-50 rounded-lg flex-wrap">
                        <div className="min-w-0">
                          <p className="text-sm font-medium text-stone-800">
                            {sub.subject_name}
                            {sub.subject_type === 'practical' && <Badge className="ml-1.5 bg-blue-100 text-blue-700 text-[9px]">Prac</Badge>}
                          </p>
                          <p className="text-[11px] text-stone-500">{sub.subject_code || ''}{sub.year ? ` · Year ${sub.year}` : ''}</p>
                        </div>
                        <div className="flex items-center gap-2">
                          {rev ? (
                            <>
                              <span className={`text-sm font-bold ${pctColor(rev.completion_pct)}`}>{rev.completion_pct}%</span>
                              <Badge className={rev.status === 'submitted' ? 'bg-emerald-100 text-emerald-700 text-[10px]' : 'bg-stone-200 text-stone-600 text-[10px]'}>
                                {rev.status === 'submitted' ? 'Submitted' : 'Draft'}
                              </Badge>
                            </>
                          ) : (
                            <Badge variant="outline" className="text-[10px] text-stone-400">Not reviewed</Badge>
                          )}
                          <Button size="sm" variant="outline" className="h-8 text-xs"
                            onClick={() => setReviewTarget({ staff: st, subject: sub, existing: rev })}
                            data-testid={`review-btn-${st.staff_id}-${sub.subject_id}`}>
                            <Edit3 className="h-3 w-3 mr-1" /> {rev ? 'Edit Review' : 'Review'}
                          </Button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {reviewTarget && (
        <ReviewDialog
          target={reviewTarget}
          department={dept}
          round={parseInt(round)}
          onClose={(saved) => { setReviewTarget(null); if (saved) load(); }}
        />
      )}
    </div>
  );
}


/* =============== REVIEW DIALOG (edit) =============== */
function ReviewDialog({ target, department, round, onClose }) {
  const [checklist, setChecklist] = useState([]);
  const [itemStates, setItemStates] = useState({});
  const [overallRemark, setOverallRemark] = useState(target.existing?.overall_remark || '');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const res = await iamAPI.getChecklist();
        setChecklist(res.data);
        const init = {};
        res.data.forEach(item => {
          const ex = target.existing?.items?.find(i => i.checklist_id === item.id);
          init[item.id] = { status: ex?.status || '', remark: ex?.remark || '' };
        });
        setItemStates(init);
      } catch { toast.error('Failed to load checklist'); }
      finally { setLoading(false); }
    })();
  }, [target]);

  const setItem = (id, field, value) => setItemStates(p => ({ ...p, [id]: { ...p[id], [field]: value } }));
  const markAll = (status) => setItemStates(p => {
    const n = {};
    Object.keys(p).forEach(k => { n[k] = { ...p[k], status }; });
    return n;
  });

  const save = async (submit) => {
    const items = checklist.map(c => ({
      checklist_id: c.id,
      sr_no: c.sr_no,
      title: c.title,
      status: itemStates[c.id]?.status || 'pending',
      remark: itemStates[c.id]?.remark || '',
    }));
    if (submit && items.some(i => !itemStates[i.checklist_id]?.status)) {
      const proceed = window.confirm('Some items have no status selected — they will be marked as Pending. Submit anyway?');
      if (!proceed) return;
    }
    setSaving(true);
    try {
      const res = await iamAPI.saveReview({
        staff_id: target.staff.staff_id,
        subject_id: target.subject.subject_id,
        department,
        round,
        items,
        overall_remark: overallRemark,
        submit,
      });
      toast.success(res.data.message);
      onClose(true);
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to save'); }
    finally { setSaving(false); }
  };

  const counts = Object.values(itemStates).reduce((a, s) => {
    if (s.status === 'completed') a.c += 1;
    else if (s.status === 'not_completed') a.n += 1;
    else if (s.status === 'pending') a.p += 1;
    return a;
  }, { c: 0, n: 0, p: 0 });

  return (
    <Dialog open onOpenChange={() => onClose(false)}>
      <DialogContent className="max-w-3xl max-h-[90vh] overflow-hidden flex flex-col">
        <DialogHeader>
          <DialogTitle className="text-base">
            Review: {target.staff.staff_name} — {target.subject.subject_name}
          </DialogTitle>
          <DialogDescription className="text-xs">
            {department} · {ROUNDS.find(r => r.v === round)?.label} · Course File Checklist
          </DialogDescription>
        </DialogHeader>

        {loading ? (
          <div className="flex justify-center py-10"><Loader2 className="h-6 w-6 animate-spin text-stone-400" /></div>
        ) : (
          <>
            <div className="flex items-center gap-2 flex-wrap text-xs">
              <Badge className="bg-emerald-100 text-emerald-700">{counts.c} Completed</Badge>
              <Badge className="bg-red-100 text-red-700">{counts.n} Not Completed</Badge>
              <Badge className="bg-amber-100 text-amber-700">{counts.p} Pending</Badge>
              <span className="flex-1" />
              <Button size="sm" variant="outline" className="h-7 text-[11px]" onClick={() => markAll('completed')} data-testid="mark-all-completed">All Completed</Button>
              <Button size="sm" variant="outline" className="h-7 text-[11px]" onClick={() => markAll('pending')}>All Pending</Button>
            </div>

            <div className="overflow-y-auto flex-1 border rounded-lg">
              <Table>
                <TableHeader>
                  <TableRow className="bg-stone-50 sticky top-0">
                    <TableHead className="text-xs w-8">#</TableHead>
                    <TableHead className="text-xs">Document</TableHead>
                    <TableHead className="text-xs w-40">Status</TableHead>
                    <TableHead className="text-xs w-44">Remark</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {checklist.map(item => (
                    <TableRow key={item.id}>
                      <TableCell className="text-xs text-stone-400">{item.sr_no}</TableCell>
                      <TableCell className="text-xs">{item.title}</TableCell>
                      <TableCell>
                        <Select value={itemStates[item.id]?.status || ''} onValueChange={(v) => setItem(item.id, 'status', v)}>
                          <SelectTrigger className="h-8 text-xs" data-testid={`item-status-${item.sr_no}`}><SelectValue placeholder="Select" /></SelectTrigger>
                          <SelectContent>
                            <SelectItem value="completed">✅ Completed</SelectItem>
                            <SelectItem value="not_completed">❌ Not Completed</SelectItem>
                            <SelectItem value="pending">⏳ Pending</SelectItem>
                          </SelectContent>
                        </Select>
                      </TableCell>
                      <TableCell>
                        <Input className="h-8 text-xs" placeholder="Remark" value={itemStates[item.id]?.remark || ''}
                          onChange={(e) => setItem(item.id, 'remark', e.target.value)} />
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>

            <div>
              <Label className="text-xs">Overall Remark</Label>
              <Textarea rows={2} value={overallRemark} onChange={(e) => setOverallRemark(e.target.value)}
                placeholder="Final remark for this staff & subject" data-testid="overall-remark" />
            </div>

            <DialogFooter className="gap-2">
              <Button variant="outline" onClick={() => onClose(false)}>Cancel</Button>
              <Button variant="outline" disabled={saving} onClick={() => save(false)} data-testid="save-draft-btn">
                <Save className="h-4 w-4 mr-1" /> Save Draft
              </Button>
              <Button className="bg-[#A81818] hover:bg-[#8B1414]" disabled={saving} onClick={() => save(true)} data-testid="submit-review-btn">
                {saving ? <Loader2 className="h-4 w-4 animate-spin mr-1" /> : <Send className="h-4 w-4 mr-1" />} Submit Report
              </Button>
            </DialogFooter>
          </>
        )}
      </DialogContent>
    </Dialog>
  );
}


/* =============== REPORTS TAB =============== */
function ReportsTab({ user, myRole }) {
  const { departments } = useDepartments();
  const [reviews, setReviews] = useState(null);
  const [dept, setDept] = useState('all');
  const [round, setRound] = useState('all');
  const [viewReport, setViewReport] = useState(null);

  const canFilterDept = user.role !== 'lecturer' && user.role !== 'hod' && (myRole.can_manage || myRole.coordinator_type === 'institute');

  const load = useCallback(async () => {
    try {
      const params = {};
      if (dept !== 'all') params.department = dept;
      if (round !== 'all') params.round = parseInt(round);
      const res = await iamAPI.getReviews(params);
      setReviews(res.data);
    } catch { toast.error('Failed to load reports'); }
  }, [dept, round]);

  useEffect(() => { load(); }, [load]);

  if (!reviews) return <div className="flex justify-center py-10"><Loader2 className="h-6 w-6 animate-spin text-stone-400" /></div>;

  return (
    <div className="space-y-4">
      <Card>
        <CardContent className="p-4 flex flex-wrap items-end gap-3">
          {canFilterDept && (
            <div>
              <Label className="text-xs">Department</Label>
              <Select value={dept} onValueChange={setDept}>
                <SelectTrigger className="w-56 text-sm" data-testid="reports-dept-filter"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Departments</SelectItem>
                  {departments.map(d => <SelectItem key={d.value} value={d.value}>{d.value}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
          )}
          <div>
            <Label className="text-xs">Round</Label>
            <Select value={round} onValueChange={setRound}>
              <SelectTrigger className="w-36 text-sm" data-testid="reports-round-filter"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Rounds</SelectItem>
                {ROUNDS.map(r => <SelectItem key={r.v} value={String(r.v)}>{r.label}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {reviews.length === 0 ? (
        <div className="text-center py-10 text-stone-400">
          <FileCheck2 className="h-12 w-12 mx-auto mb-2 opacity-30" />
          <p className="text-sm">No monitoring reports yet</p>
        </div>
      ) : (
        <Card>
          <CardContent className="p-4">
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow className="bg-stone-50">
                    <TableHead className="text-xs">Staff</TableHead>
                    <TableHead className="text-xs">Subject</TableHead>
                    <TableHead className="text-xs">Department</TableHead>
                    <TableHead className="text-xs text-center">Round</TableHead>
                    <TableHead className="text-xs text-center">Completed</TableHead>
                    <TableHead className="text-xs text-center">%</TableHead>
                    <TableHead className="text-xs text-center">Status</TableHead>
                    <TableHead className="text-xs text-center">Checked By</TableHead>
                    <TableHead className="text-xs text-center">View</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {reviews.map(r => (
                    <TableRow key={r.id} data-testid={`report-row-${r.id}`}>
                      <TableCell className="text-sm font-medium">{r.staff_name}</TableCell>
                      <TableCell className="text-xs">{r.subject_name}</TableCell>
                      <TableCell className="text-xs text-stone-500">{r.department}</TableCell>
                      <TableCell className="text-xs text-center">{ROUNDS.find(x => x.v === r.round)?.label || r.round}</TableCell>
                      <TableCell className="text-xs text-center">{r.completed_count}/{r.total_items}</TableCell>
                      <TableCell className="text-center"><span className={`text-sm font-bold ${pctColor(r.completion_pct)}`}>{r.completion_pct}%</span></TableCell>
                      <TableCell className="text-center">
                        <Badge className={r.status === 'submitted' ? 'bg-emerald-100 text-emerald-700 text-[10px]' : 'bg-stone-200 text-stone-600 text-[10px]'}>
                          {r.status === 'submitted' ? 'Submitted' : 'Draft'}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-xs text-center text-stone-500">{r.reviewed_by_name}</TableCell>
                      <TableCell className="text-center">
                        <Button variant="ghost" size="sm" onClick={() => setViewReport(r)} data-testid={`view-report-${r.id}`}>
                          <Eye className="h-4 w-4" />
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          </CardContent>
        </Card>
      )}

      {viewReport && <ReportViewDialog report={viewReport} onClose={() => setViewReport(null)} />}
    </div>
  );
}


/* =============== REPORT VIEW DIALOG (read-only) =============== */
function ReportViewDialog({ report, onClose }) {
  return (
    <Dialog open onOpenChange={onClose}>
      <DialogContent className="max-w-3xl max-h-[90vh] overflow-hidden flex flex-col">
        <DialogHeader>
          <DialogTitle className="text-base">IAM Report: {report.staff_name} — {report.subject_name}</DialogTitle>
          <DialogDescription className="text-xs">
            {report.department} · {ROUNDS.find(r => r.v === report.round)?.label} · Checked by {report.reviewed_by_name}
            {report.submitted_at && ` · ${new Date(report.submitted_at).toLocaleDateString('en-IN')}`}
          </DialogDescription>
        </DialogHeader>
        <div className="flex items-center gap-2 text-xs">
          <Badge className="bg-emerald-100 text-emerald-700">{report.completed_count} Completed</Badge>
          <Badge className="bg-red-100 text-red-700">{report.not_completed_count} Not Completed</Badge>
          <Badge className="bg-amber-100 text-amber-700">{report.pending_count} Pending</Badge>
          <span className={`ml-auto text-sm font-bold ${pctColor(report.completion_pct)}`}>{report.completion_pct}%</span>
        </div>
        <div className="overflow-y-auto flex-1 border rounded-lg">
          <Table>
            <TableHeader>
              <TableRow className="bg-stone-50">
                <TableHead className="text-xs w-8">#</TableHead>
                <TableHead className="text-xs">Document</TableHead>
                <TableHead className="text-xs w-36">Status</TableHead>
                <TableHead className="text-xs">Remark</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {(report.items || []).map((it, i) => {
                const meta = STATUS_META[it.status] || STATUS_META.pending;
                return (
                  <TableRow key={i}>
                    <TableCell className="text-xs text-stone-400">{it.sr_no}</TableCell>
                    <TableCell className="text-xs">{it.title}</TableCell>
                    <TableCell><Badge className={`${meta.cls} text-[10px]`}>{meta.label}</Badge></TableCell>
                    <TableCell className="text-xs text-stone-500">{it.remark || '-'}</TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        </div>
        {report.overall_remark && (
          <div className="p-3 bg-stone-50 rounded-lg text-xs"><span className="font-semibold">Overall Remark: </span>{report.overall_remark}</div>
        )}
      </DialogContent>
    </Dialog>
  );
}


/* =============== CHECKLIST TAB =============== */
function ChecklistTab({ canManage }) {
  const [items, setItems] = useState(null);
  const [newTitle, setNewTitle] = useState('');
  const [editing, setEditing] = useState(null);
  const [editTitle, setEditTitle] = useState('');

  const load = useCallback(async () => {
    try { setItems((await iamAPI.getChecklist()).data); }
    catch { toast.error('Failed to load checklist'); }
  }, []);
  useEffect(() => { load(); }, [load]);

  const add = async () => {
    if (!newTitle.trim()) return;
    try { await iamAPI.addChecklistItem({ title: newTitle }); setNewTitle(''); toast.success('Item added'); load(); }
    catch { toast.error('Failed'); }
  };
  const saveEdit = async () => {
    try { await iamAPI.updateChecklistItem(editing, { title: editTitle }); setEditing(null); toast.success('Updated'); load(); }
    catch { toast.error('Failed'); }
  };
  const remove = async (id) => {
    if (!window.confirm('Delete this checklist item?')) return;
    try { await iamAPI.deleteChecklistItem(id); toast.success('Deleted'); load(); }
    catch { toast.error('Failed'); }
  };

  if (!items) return <div className="flex justify-center py-10"><Loader2 className="h-6 w-6 animate-spin text-stone-400" /></div>;

  return (
    <Card>
      <CardHeader className="p-4 pb-2">
        <CardTitle className="text-sm flex items-center gap-2">
          <ClipboardList className="h-4 w-4 text-[#A81818]" /> Course File Checklist / Rubrics ({items.length} items)
        </CardTitle>
      </CardHeader>
      <CardContent className="p-4 pt-2 space-y-3">
        {canManage && (
          <div className="flex gap-2">
            <Input placeholder="Add new checklist item" value={newTitle} onChange={(e) => setNewTitle(e.target.value)} data-testid="new-checklist-input" />
            <Button onClick={add} className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="add-checklist-btn"><Plus className="h-4 w-4" /></Button>
          </div>
        )}
        <div className="border rounded-lg divide-y max-h-[60vh] overflow-y-auto">
          {items.map(item => (
            <div key={item.id} className="flex items-center gap-2 px-3 py-2 hover:bg-stone-50" data-testid={`checklist-item-${item.sr_no}`}>
              <span className="text-xs text-stone-400 w-6 shrink-0">{item.sr_no}</span>
              {editing === item.id ? (
                <>
                  <Input className="h-8 text-xs flex-1" value={editTitle} onChange={(e) => setEditTitle(e.target.value)} />
                  <Button size="sm" className="h-8 text-xs bg-[#A81818] hover:bg-[#8B1414]" onClick={saveEdit}>Save</Button>
                  <Button size="sm" variant="ghost" className="h-8 text-xs" onClick={() => setEditing(null)}>Cancel</Button>
                </>
              ) : (
                <>
                  <span className="text-xs flex-1">{item.title}</span>
                  {canManage && (
                    <>
                      <Button variant="ghost" size="sm" className="h-7 w-7 p-0" onClick={() => { setEditing(item.id); setEditTitle(item.title); }}>
                        <Edit3 className="h-3.5 w-3.5" />
                      </Button>
                      <Button variant="ghost" size="sm" className="h-7 w-7 p-0 text-red-500" onClick={() => remove(item.id)}>
                        <Trash2 className="h-3.5 w-3.5" />
                      </Button>
                    </>
                  )}
                </>
              )}
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}


/* =============== COMMITTEE TAB =============== */
function CommitteeTab({ canManage }) {
  const { departments } = useDepartments();
  const [coords, setCoords] = useState(null);
  const [staff, setStaff] = useState([]);
  const [form, setForm] = useState({ user_id: '', type: 'department', department: '' });
  const [saving, setSaving] = useState(false);
  const [assignments, setAssignments] = useState([]);
  const [aForm, setAForm] = useState({ coordinator_user_id: '', round: '1', department: '', start_date: '', end_date: '' });
  const [aSaving, setASaving] = useState(false);

  const load = useCallback(async () => {
    try {
      const [cRes, aRes] = await Promise.all([iamAPI.getCoordinators(), iamAPI.getAssignments()]);
      setCoords(cRes.data);
      setAssignments(aRes.data);
    }
    catch { toast.error('Failed to load committee'); }
  }, []);

  useEffect(() => {
    load();
    if (canManage) {
      Promise.all([userAPI.getUsers({ role: 'lecturer' }), userAPI.getUsers({ role: 'hod' })])
        .then(([l, h]) => setStaff([...l.data, ...h.data].sort((a, b) => (a.name || '').localeCompare(b.name || ''))))
        .catch(() => {});
    }
  }, [load, canManage]);

  const assign = async () => {
    if (!form.user_id) { toast.error('Select a staff member'); return; }
    if (form.type === 'department' && !form.department) { toast.error('Select a department'); return; }
    setSaving(true);
    try {
      await iamAPI.assignCoordinator(form);
      toast.success('Coordinator assigned');
      setForm({ user_id: '', type: 'department', department: '' });
      load();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
    finally { setSaving(false); }
  };

  const remove = async (c) => {
    if (!window.confirm(`Remove ${c.name} from the IAM committee?`)) return;
    try { await iamAPI.removeCoordinator(c.id); toast.success('Removed'); load(); }
    catch { toast.error('Failed'); }
  };

  const saveAssignment = async () => {
    if (!aForm.coordinator_user_id || !aForm.department || !aForm.start_date || !aForm.end_date) {
      toast.error('Select coordinator, department and date range'); return;
    }
    setASaving(true);
    try {
      await iamAPI.saveAssignment({ ...aForm, round: parseInt(aForm.round) });
      toast.success('Round assignment saved');
      setAForm({ coordinator_user_id: '', round: '1', department: '', start_date: '', end_date: '' });
      load();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
    finally { setASaving(false); }
  };

  const removeAssignment = async (a) => {
    if (!window.confirm(`Remove ${a.coordinator_name}'s assignment for round ${a.round}?`)) return;
    try { await iamAPI.deleteAssignment(a.id); toast.success('Removed'); load(); }
    catch { toast.error('Failed'); }
  };

  if (!coords) return <div className="flex justify-center py-10"><Loader2 className="h-6 w-6 animate-spin text-stone-400" /></div>;

  return (
    <div className="space-y-4">
      {canManage && (
        <Card>
          <CardHeader className="p-4 pb-2"><CardTitle className="text-sm">Assign Coordinator</CardTitle></CardHeader>
          <CardContent className="p-4 pt-2 flex flex-wrap items-end gap-3">
            <div>
              <Label className="text-xs">Staff Member</Label>
              <Select value={form.user_id} onValueChange={(v) => setForm(p => ({ ...p, user_id: v }))}>
                <SelectTrigger className="w-64 text-sm" data-testid="coord-staff-select"><SelectValue placeholder="Select staff" /></SelectTrigger>
                <SelectContent>
                  {staff.map(s => (
                    <SelectItem key={s.id} value={s.id}>{s.name} ({s.department}{s.role === 'hod' ? ' · HOD' : ''})</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label className="text-xs">Role</Label>
              <Select value={form.type} onValueChange={(v) => setForm(p => ({ ...p, type: v }))}>
                <SelectTrigger className="w-64 text-sm" data-testid="coord-type-select"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="institute">Institute Academic Coordinator (Central)</SelectItem>
                  <SelectItem value="department">Department Coordinator</SelectItem>
                </SelectContent>
              </Select>
            </div>
            {form.type === 'department' && (
              <div>
                <Label className="text-xs">Department</Label>
                <Select value={form.department} onValueChange={(v) => setForm(p => ({ ...p, department: v }))}>
                  <SelectTrigger className="w-56 text-sm" data-testid="coord-dept-select"><SelectValue placeholder="Select department" /></SelectTrigger>
                  <SelectContent>
                    {departments.map(d => <SelectItem key={d.value} value={d.value}>{d.value}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
            )}
            <Button onClick={assign} disabled={saving} className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="assign-coord-btn">
              {saving ? <Loader2 className="h-4 w-4 animate-spin mr-1" /> : <Plus className="h-4 w-4 mr-1" />} Assign
            </Button>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader className="p-4 pb-2"><CardTitle className="text-sm flex items-center gap-2"><Users className="h-4 w-4 text-[#A81818]" /> IAM Committee</CardTitle></CardHeader>
        <CardContent className="p-4 pt-2">
          {coords.length === 0 ? (
            <p className="text-center text-stone-400 py-6 text-sm">No coordinators assigned yet</p>
          ) : (
            <div className="space-y-2">
              {coords.map(c => (
                <div key={c.id} className="flex items-center justify-between p-3 bg-stone-50 rounded-lg" data-testid={`coord-${c.id}`}>
                  <div>
                    <p className="text-sm font-medium text-stone-800">
                      {c.name}
                      {c.staff_role === 'hod' && <span className="ml-1 text-[10px] text-violet-600">(HOD)</span>}
                    </p>
                    <p className="text-xs text-stone-500">{c.email}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge className={c.type === 'institute' ? 'bg-[#A81818] text-white text-[10px]' : 'bg-blue-100 text-blue-700 text-[10px]'}>
                      {c.type === 'institute' ? 'Institute Academic Coordinator' : `Dept Coordinator · ${c.department}`}
                    </Badge>
                    {canManage && (
                      <Button variant="ghost" size="sm" className="h-7 w-7 p-0 text-red-500" onClick={() => remove(c)} data-testid={`remove-coord-${c.id}`}>
                        <Trash2 className="h-3.5 w-3.5" />
                      </Button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="p-4 pb-2">
          <CardTitle className="text-sm flex items-center gap-2">
            <ClipboardList className="h-4 w-4 text-[#A81818]" /> Round Assignments — Cross-Department Monitoring
          </CardTitle>
          <p className="text-xs text-stone-400">Assign which department each coordinator monitors per IAM round, with the monitoring date window.</p>
        </CardHeader>
        <CardContent className="p-4 pt-2 space-y-3">
          {canManage && (
            <div className="flex flex-wrap items-end gap-3 p-3 bg-stone-50 rounded-lg">
              <div>
                <Label className="text-xs">Coordinator</Label>
                <Select value={aForm.coordinator_user_id} onValueChange={(v) => setAForm(p => ({ ...p, coordinator_user_id: v }))}>
                  <SelectTrigger className="w-52 text-sm" data-testid="assign-coord-user-select"><SelectValue placeholder="Select coordinator" /></SelectTrigger>
                  <SelectContent>
                    {(coords || []).map(c => (
                      <SelectItem key={c.user_id} value={c.user_id}>{c.name} ({c.type === 'institute' ? 'IAC' : c.department})</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label className="text-xs">Round</Label>
                <Select value={aForm.round} onValueChange={(v) => setAForm(p => ({ ...p, round: v }))}>
                  <SelectTrigger className="w-32 text-sm" data-testid="assign-round-select"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="1">Ist Round</SelectItem>
                    <SelectItem value="2">IInd Round</SelectItem>
                    <SelectItem value="3">IIIrd Round</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label className="text-xs">Department to Monitor</Label>
                <Select value={aForm.department} onValueChange={(v) => setAForm(p => ({ ...p, department: v }))}>
                  <SelectTrigger className="w-52 text-sm" data-testid="assign-dept-select"><SelectValue placeholder="Select department" /></SelectTrigger>
                  <SelectContent>
                    {departments.map(d => <SelectItem key={d.value} value={d.value}>{d.value}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label className="text-xs">Start Date</Label>
                <Input type="date" className="w-40 text-sm" value={aForm.start_date}
                  onChange={(e) => setAForm(p => ({ ...p, start_date: e.target.value }))} data-testid="assign-start-date" />
              </div>
              <div>
                <Label className="text-xs">End Date</Label>
                <Input type="date" className="w-40 text-sm" value={aForm.end_date}
                  onChange={(e) => setAForm(p => ({ ...p, end_date: e.target.value }))} data-testid="assign-end-date" />
              </div>
              <Button onClick={saveAssignment} disabled={aSaving} className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="save-assignment-btn">
                {aSaving ? <Loader2 className="h-4 w-4 animate-spin mr-1" /> : <Plus className="h-4 w-4 mr-1" />} Assign
              </Button>
            </div>
          )}

          {assignments.length === 0 ? (
            <p className="text-center text-stone-400 py-4 text-sm">No round assignments yet — coordinators monitor their own department by default</p>
          ) : (
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow className="bg-stone-50">
                    <TableHead className="text-xs">Coordinator</TableHead>
                    <TableHead className="text-xs">Home Dept</TableHead>
                    <TableHead className="text-xs text-center">Round</TableHead>
                    <TableHead className="text-xs">Monitors Department</TableHead>
                    <TableHead className="text-xs text-center">Window</TableHead>
                    {canManage && <TableHead className="text-xs text-center">Remove</TableHead>}
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {assignments.map(a => (
                    <TableRow key={a.id} data-testid={`assignment-row-${a.id}`}>
                      <TableCell className="text-sm font-medium">{a.coordinator_name}</TableCell>
                      <TableCell className="text-xs text-stone-500">{a.coordinator_home_department || 'IAC'}</TableCell>
                      <TableCell className="text-xs text-center">{ROUNDS.find(r => r.v === a.round)?.label || a.round}</TableCell>
                      <TableCell className="text-xs"><Badge className="bg-blue-100 text-blue-700 text-[10px]">{a.department}</Badge></TableCell>
                      <TableCell className="text-xs text-center text-stone-500">{a.start_date} → {a.end_date}</TableCell>
                      {canManage && (
                        <TableCell className="text-center">
                          <Button variant="ghost" size="sm" className="h-7 w-7 p-0 text-red-500" onClick={() => removeAssignment(a)} data-testid={`remove-assignment-${a.id}`}>
                            <Trash2 className="h-3.5 w-3.5" />
                          </Button>
                        </TableCell>
                      )}
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
