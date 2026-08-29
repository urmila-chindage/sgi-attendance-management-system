import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { mentorAPI, userAPI, classBatchAPI, classAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Label } from '../components/ui/label';
import { Checkbox } from '../components/ui/checkbox';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '../components/ui/dialog';
import { BRANCHES } from '../lib/utils';
import { 
  Users, Plus, Trash2, Loader2, UserCheck,
  GraduationCap, Mail, Phone, Layers, AlertCircle, ListChecks
} from 'lucide-react';

const rollSort = (a, b) => (parseInt(a.roll_number) || 0) - (parseInt(b.roll_number) || 0);

export default function MentorManagement() {
  const { user } = useAuth();
  const [mentorAssignments, setMentorAssignments] = useState([]);
  const [lecturers, setLecturers] = useState([]);
  const [classes, setClasses] = useState([]);
  const [classBatches, setClassBatches] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [allocMode, setAllocMode] = useState('batch');

  // Custom selection state
  const [classStudents, setClassStudents] = useState([]);
  const [selectedStudentIds, setSelectedStudentIds] = useState([]);
  const [customName, setCustomName] = useState('');
  const [loadingStudents, setLoadingStudents] = useState(false);

  const canModify = user?.role !== 'principal';

  const [formData, setFormData] = useState({
    class_id: '',
    batch_id: '',
    mentor_id: '',
  });

  const [selectedClass, setSelectedClass] = useState(null);

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    try {
      const [batchesRes, lecturersRes, classesRes] = await Promise.all([
        mentorAPI.getBatches(),
        userAPI.getUsers({ role: 'lecturer' }),
        classAPI.getClasses(),
      ]);
      setMentorAssignments(batchesRes.data);
      setLecturers(lecturersRes.data);
      setClasses(classesRes.data);
    } catch { toast.error('Failed to fetch data'); }
    finally { setLoading(false); }
  };

  const fetchClassBatches = async (classId) => {
    if (!classId) { setClassBatches([]); return; }
    try {
      const response = await classBatchAPI.getAll({ class_id: classId });
      setClassBatches(response.data);
    } catch { setClassBatches([]); }
  };

  const fetchClassStudents = async (cls) => {
    if (!cls) { setClassStudents([]); return; }
    setLoadingStudents(true);
    try {
      const res = await userAPI.getUsers({
        role: 'student', department: cls.branch,
        year: cls.year, division: cls.division,
      });
      setClassStudents((res.data || []).sort(rollSort));
    } catch { setClassStudents([]); }
    finally { setLoadingStudents(false); }
  };

  const handleClassChange = (classId) => {
    const cls = classes.find(c => c.id === classId);
    setSelectedClass(cls);
    setFormData({ ...formData, class_id: classId, batch_id: '', mentor_id: '' });
    setSelectedStudentIds([]);
    fetchClassBatches(classId);
    if (allocMode === 'custom') fetchClassStudents(cls);
  };

  const handleAllocModeChange = (mode) => {
    setAllocMode(mode);
    setSelectedStudentIds([]);
    if (mode === 'custom' && selectedClass) fetchClassStudents(selectedClass);
  };

  const toggleStudent = (studentId) => {
    setSelectedStudentIds(prev =>
      prev.includes(studentId) ? prev.filter(id => id !== studentId) : [...prev, studentId]
    );
  };

  const handleSubmitBatch = async (e) => {
    e.preventDefault();
    if (!formData.batch_id || !formData.mentor_id) {
      toast.error('Please select both batch and mentor'); return;
    }
    setIsSubmitting(true);
    try {
      const batch = classBatches.find(b => b.id === formData.batch_id);
      await mentorAPI.createBatch({
        name: `${batch.name} - ${selectedClass.branch} Y${selectedClass.year} ${selectedClass.division}`,
        branch: selectedClass.branch, year: selectedClass.year,
        division: selectedClass.division, mentor_id: formData.mentor_id,
        student_ids: batch.students.map(s => s.id),
        class_batch_id: formData.batch_id,
      });
      toast.success('Mentor assigned via batch');
      closeDialog();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to assign mentor');
    } finally { setIsSubmitting(false); }
  };

  const handleSubmitCustom = async (e) => {
    e.preventDefault();
    if (selectedStudentIds.length === 0 || !formData.mentor_id) {
      toast.error('Please select students and a mentor'); return;
    }
    setIsSubmitting(true);
    try {
      const mentor = lecturers.find(l => l.id === formData.mentor_id);
      const label = customName.trim() || `Custom - ${selectedClass.branch} Y${selectedClass.year} ${selectedClass.division}`;
      await mentorAPI.createBatch({
        name: label,
        branch: selectedClass.branch, year: selectedClass.year,
        division: selectedClass.division, mentor_id: formData.mentor_id,
        student_ids: selectedStudentIds,
      });
      toast.success(`${mentor.name} assigned as mentor for ${selectedStudentIds.length} students`);
      closeDialog();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to assign mentor');
    } finally { setIsSubmitting(false); }
  };

  const closeDialog = () => {
    setIsDialogOpen(false);
    setFormData({ class_id: '', batch_id: '', mentor_id: '' });
    setSelectedClass(null); setClassBatches([]);
    setSelectedStudentIds([]); setCustomName(''); setAllocMode('batch');
    fetchData();
  };

  const handleDelete = async (batchId) => {
    if (!window.confirm('Remove this mentor assignment?')) return;
    try { await mentorAPI.deleteBatch(batchId); toast.success('Removed'); fetchData(); }
    catch { toast.error('Failed to remove'); }
  };

  const filteredClasses = user?.role === 'hod'
    ? classes.filter(c => c.branch === user.department) : classes;

  const filteredLecturers = selectedClass
    ? lecturers.filter(l => l.department === selectedClass.branch || l.additional_departments?.includes(selectedClass.branch))
    : lecturers;

  const assignedBatchIds = mentorAssignments.map(ma => ma.class_batch_id).filter(Boolean);
  const availableBatches = classBatches.filter(b => !assignedBatchIds.includes(b.id));

  // Students already assigned as mentees in this class
  const alreadyAssigned = new Set();
  mentorAssignments.forEach(ma => {
    if (ma.branch === selectedClass?.branch && ma.year === selectedClass?.year && ma.division === selectedClass?.division) {
      ma.students?.forEach(s => alreadyAssigned.add(s.id));
    }
  });
  const availableStudents = classStudents.filter(s => !alreadyAssigned.has(s.id));

  return (
    <div className="space-y-6 animate-fade-in" data-testid="mentor-management">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-heading text-2xl font-bold text-stone-800">Mentor Management</h1>
          <p className="text-stone-500">{canModify ? 'Assign lecturers as mentors to student batches' : 'View mentor assignments (Read-only)'}</p>
        </div>
        {canModify && (
          <Dialog open={isDialogOpen} onOpenChange={(open) => { if (!open) closeDialog(); else setIsDialogOpen(true); }}>
            <DialogTrigger asChild>
              <Button className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="assign-mentor-btn">
                <Plus className="h-4 w-4 mr-2" /> Assign Mentor
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-lg max-h-[85vh] overflow-y-auto">
              <DialogHeader>
                <DialogTitle className="font-heading">Assign Mentor</DialogTitle>
              </DialogHeader>

              <Tabs value={allocMode} onValueChange={handleAllocModeChange}>
                <TabsList className="grid w-full grid-cols-2">
                  <TabsTrigger value="batch" data-testid="tab-batch">
                    <Layers className="h-4 w-4 mr-1" /> By Batch
                  </TabsTrigger>
                  <TabsTrigger value="custom" data-testid="tab-custom">
                    <ListChecks className="h-4 w-4 mr-1" /> Custom Selection
                  </TabsTrigger>
                </TabsList>

                {/* Common: Class + Mentor selectors */}
                <div className="space-y-4 mt-4">
                  <div>
                    <Label>Select Class</Label>
                    <Select value={formData.class_id} onValueChange={handleClassChange}>
                      <SelectTrigger data-testid="mentor-class-select">
                        <SelectValue placeholder="Select a class" />
                      </SelectTrigger>
                      <SelectContent>
                        {filteredClasses.map(cls => (
                          <SelectItem key={cls.id} value={cls.id}>
                            {cls.branch} - Year {cls.year} - Div {cls.division} ({cls.student_count} students)
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>

                  {formData.class_id && (
                    <div>
                      <Label>Select Mentor (Lecturer / HOD)</Label>
                      <Select value={formData.mentor_id} onValueChange={v => setFormData({ ...formData, mentor_id: v })}>
                        <SelectTrigger data-testid="mentor-lecturer-select">
                          <SelectValue placeholder="Select a mentor" />
                        </SelectTrigger>
                        <SelectContent>
                          {filteredLecturers.map(l => (
                            <SelectItem key={l.id} value={l.id}>{l.name} {l.role === 'hod' ? '(HOD)' : ''}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                  )}
                </div>

                {/* Tab: By Batch */}
                <TabsContent value="batch">
                  {formData.class_id && (
                    <form onSubmit={handleSubmitBatch} className="space-y-4">
                      <div className="p-3 bg-blue-50 rounded-lg border border-blue-200 text-sm text-blue-700">
                        <p className="flex items-center gap-2">
                          <Layers className="h-4 w-4" />
                          Batches are created in <strong>Manage Classes</strong>.
                        </p>
                      </div>
                      <div>
                        <Label>Select Batch</Label>
                        {availableBatches.length > 0 ? (
                          <Select value={formData.batch_id} onValueChange={v => setFormData({ ...formData, batch_id: v })}>
                            <SelectTrigger data-testid="mentor-batch-select">
                              <SelectValue placeholder="Select a batch" />
                            </SelectTrigger>
                            <SelectContent>
                              {availableBatches.map(b => (
                                <SelectItem key={b.id} value={b.id}>{b.name} ({b.student_count} students)</SelectItem>
                              ))}
                            </SelectContent>
                          </Select>
                        ) : classBatches.length === 0 ? (
                          <div className="p-3 bg-amber-50 rounded-lg border border-amber-200 text-sm text-amber-700">
                            <AlertCircle className="inline h-4 w-4 mr-1" /> No batches found. Create batches first.
                          </div>
                        ) : (
                          <div className="p-3 bg-emerald-50 rounded-lg border border-emerald-200 text-sm text-emerald-700">
                            <UserCheck className="inline h-4 w-4 mr-1" /> All batches already assigned.
                          </div>
                        )}
                      </div>
                      <Button type="submit" className="w-full bg-[#A81818] hover:bg-[#8B1414]"
                        disabled={isSubmitting || !formData.batch_id || !formData.mentor_id} data-testid="submit-mentor-btn">
                        {isSubmitting ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" /> Assigning...</> :
                          <><UserCheck className="mr-2 h-4 w-4" /> Assign Mentor</>}
                      </Button>
                    </form>
                  )}
                </TabsContent>

                {/* Tab: Custom Selection */}
                <TabsContent value="custom">
                  {formData.class_id && (
                    <form onSubmit={handleSubmitCustom} className="space-y-4">
                      <div className="p-3 bg-violet-50 rounded-lg border border-violet-200 text-sm text-violet-700">
                        <p className="flex items-center gap-2">
                          <ListChecks className="h-4 w-4" />
                          Pick individual students. Useful when batch-based allocation is not suitable.
                        </p>
                      </div>

                      <div>
                        <Label>Group Name (optional)</Label>
                        <input
                          type="text"
                          value={customName}
                          onChange={e => setCustomName(e.target.value)}
                          placeholder={`e.g. Mentor Group - ${selectedClass?.branch || ''}`}
                          className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm transition-colors placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
                          data-testid="custom-group-name"
                        />
                      </div>

                      <div>
                        <div className="flex items-center justify-between mb-2">
                          <Label>Select Students ({selectedStudentIds.length} selected)</Label>
                          {availableStudents.length > 0 && (
                            <Button type="button" variant="ghost" size="sm"
                              onClick={() => setSelectedStudentIds(prev =>
                                prev.length === availableStudents.length ? [] : availableStudents.map(s => s.id)
                              )} data-testid="select-all-students">
                              {selectedStudentIds.length === availableStudents.length ? 'Deselect All' : 'Select All'}
                            </Button>
                          )}
                        </div>

                        {loadingStudents ? (
                          <div className="flex justify-center py-4"><Loader2 className="h-5 w-5 animate-spin text-stone-400" /></div>
                        ) : availableStudents.length > 0 ? (
                          <div className="max-h-48 overflow-y-auto border rounded-md divide-y">
                            {availableStudents.map(s => (
                              <label key={s.id}
                                className="flex items-center gap-3 px-3 py-2 hover:bg-stone-50 cursor-pointer text-sm">
                                <Checkbox
                                  checked={selectedStudentIds.includes(s.id)}
                                  onCheckedChange={() => toggleStudent(s.id)}
                                  data-testid={`student-check-${s.roll_number || s.id}`}
                                />
                                <span className="font-medium w-8 text-stone-500">{s.roll_number || '-'}</span>
                                <span className="flex-1">{s.name}</span>
                                {s.enrollment_no && <span className="text-xs text-stone-400">{s.enrollment_no}</span>}
                              </label>
                            ))}
                          </div>
                        ) : (
                          <div className="p-3 bg-emerald-50 rounded-lg text-sm text-emerald-700">
                            <UserCheck className="inline h-4 w-4 mr-1" />
                            {classStudents.length === 0 ? 'No students in this class.' : 'All students already assigned to mentors.'}
                          </div>
                        )}
                      </div>

                      <Button type="submit" className="w-full bg-[#A81818] hover:bg-[#8B1414]"
                        disabled={isSubmitting || selectedStudentIds.length === 0 || !formData.mentor_id} data-testid="submit-custom-mentor-btn">
                        {isSubmitting ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" /> Assigning...</> :
                          <><UserCheck className="mr-2 h-4 w-4" /> Assign {selectedStudentIds.length} Students</>}
                      </Button>
                    </form>
                  )}
                </TabsContent>
              </Tabs>
            </DialogContent>
          </Dialog>
        )}
      </div>

      {/* Mentor Assignments List */}
      {loading ? (
        <div className="flex items-center justify-center py-12"><div className="spinner"></div></div>
      ) : mentorAssignments.length > 0 ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {mentorAssignments.map(assignment => (
            <Card key={assignment.id} className="border-l-4 border-l-emerald-500">
              <CardHeader className="pb-2">
                <div className="flex items-start justify-between">
                  <CardTitle className="text-lg font-semibold">{assignment.name}</CardTitle>
                  {canModify && (
                    <Button variant="ghost" size="sm" onClick={() => handleDelete(assignment.id)}
                      className="text-red-600 hover:text-red-700 hover:bg-red-50"
                      data-testid={`delete-mentor-${assignment.id}`}>
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  )}
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="text-sm text-stone-500">
                  <span className="font-medium text-stone-700">{assignment.branch}</span> • Year {assignment.year} • Division {assignment.division}
                </div>
                <div className="p-3 bg-emerald-50 rounded-lg">
                  <div className="flex items-center gap-2 text-emerald-700 font-medium mb-1">
                    <UserCheck className="h-4 w-4" /> Mentor
                  </div>
                  <p className="font-semibold">{assignment.mentor_name}</p>
                  <div className="flex flex-wrap items-center gap-3 text-xs text-stone-500 mt-1">
                    {assignment.mentor_email && <span className="flex items-center gap-1"><Mail className="h-3 w-3" />{assignment.mentor_email}</span>}
                    {assignment.mentor_phone && <span className="flex items-center gap-1"><Phone className="h-3 w-3" />{assignment.mentor_phone}</span>}
                  </div>
                </div>
                <div>
                  <div className="flex items-center gap-2 text-stone-700 font-medium mb-2">
                    <GraduationCap className="h-4 w-4" /> Mentees ({assignment.student_count})
                  </div>
                  <div className="max-h-32 overflow-y-auto space-y-1">
                    {assignment.students?.sort(rollSort).slice(0, 5).map(student => (
                      <div key={student.id} className="text-sm text-stone-600 p-2 bg-stone-50 rounded">
                        <span className="font-medium text-stone-400 mr-2">{student.roll_number || '-'}</span>
                        {student.name}
                        {student.enrollment_no && <span className="text-xs text-stone-400 ml-2">({student.enrollment_no})</span>}
                      </div>
                    ))}
                    {assignment.students?.length > 5 && (
                      <p className="text-xs text-stone-400 text-center py-1">+{assignment.students.length - 5} more</p>
                    )}
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        <Card>
          <CardContent className="py-12">
            <div className="text-center text-stone-500">
              <UserCheck className="h-12 w-12 mx-auto mb-3 opacity-50" />
              <p>No mentor assignments yet</p>
              <p className="text-sm mt-1">Create batches or use custom selection to assign mentors</p>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
