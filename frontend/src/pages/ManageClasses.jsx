import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { classAPI, subjectAPI, userAPI, classBatchAPI, subjectBulkAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Label } from '../components/ui/label';
import { Input } from '../components/ui/input';
import { Checkbox } from '../components/ui/checkbox';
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
import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from '../components/ui/tabs';
import { BRANCHES, YEARS, DIVISIONS } from '../lib/utils';
import { useDepartments } from '../hooks/useDepartments';
import { 
  BookOpen, 
  Plus, 
  Trash2, 
  Loader2, 
  Users, 
  GraduationCap,
  FlaskConical,
  ChevronDown,
  ChevronUp,
  UserCog,
  Mail,
  Phone,
  Layers,
  Sparkles,
  Beaker,
  Upload,
  Download,
  FileSpreadsheet,
  CheckCircle,
  XCircle,
  AlertCircle
} from 'lucide-react';
import { Alert, AlertDescription } from '../components/ui/alert';

export default function ManageClasses() {
  const { user } = useAuth();
  const [classes, setClasses] = useState([]);
  const [lecturers, setLecturers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [expandedClass, setExpandedClass] = useState(null);
  const [addSubjectDialog, setAddSubjectDialog] = useState(null);
  const [isAddingSubject, setIsAddingSubject] = useState(false);
  const [coordinatorDialog, setCoordinatorDialog] = useState(null);
  
  // Check if user can modify (not view-only Principal)
  const canModify = user?.role !== 'principal';
  
  // Class batch state
  const [batchDialog, setBatchDialog] = useState(null);
  const [classBatches, setClassBatches] = useState([]);
  const [availableStudents, setAvailableStudents] = useState([]);
  const [selectedStudents, setSelectedStudents] = useState([]);
  const [loadingStudents, setLoadingStudents] = useState(false);
  const [creatingBatch, setCreatingBatch] = useState(false);
  const [batchForm, setBatchForm] = useState({
    name: '',
    batch_size: 20,
  });

  const [formData, setFormData] = useState({
    branch: '',
    year: '',
    division: '',
    coordinator_id: '',
    subjects: [],
    practical_batch_count: '3',
  });

  const [newSubject, setNewSubject] = useState({
    name: '',
    code: '',
    subject_type: 'theory',
    credits: 3,
  });

  const [subjectFormData, setSubjectFormData] = useState({
    name: '',
    code: '',
    subject_type: 'theory',
    credits: 3,
  });

  // Subject bulk upload state
  const [isSubjectUploadOpen, setIsSubjectUploadOpen] = useState(false);
  const [subjectUploadFile, setSubjectUploadFile] = useState(null);
  const [isSubjectUploading, setIsSubjectUploading] = useState(false);
  const [subjectUploadResult, setSubjectUploadResult] = useState(null);
  const subjectFileRef = React.useRef(null);

  const handleDownloadSubjectTemplate = async () => {
    try {
      const blob = await subjectBulkAPI.downloadTemplate();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'subject_upload_template.xlsx';
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
      toast.success('Template downloaded');
    } catch { toast.error('Failed to download template'); }
  };

  const handleSubjectFileSelect = (e) => {
    const file = e.target.files[0];
    if (file) {
      if (!file.name.endsWith('.xlsx') && !file.name.endsWith('.xls')) {
        toast.error('Please select an Excel file');
        return;
      }
      setSubjectUploadFile(file);
      setSubjectUploadResult(null);
    }
  };

  const handleSubjectBulkUpload = async () => {
    if (!subjectUploadFile) { toast.error('Please select a file first'); return; }
    setIsSubjectUploading(true);
    setSubjectUploadResult(null);
    try {
      const response = await subjectBulkAPI.bulkUpload(subjectUploadFile);
      setSubjectUploadResult(response.data);
      if (response.data.success_count > 0) {
        toast.success(`${response.data.success_count} subjects created`);
        fetchClasses();
      }
      if (response.data.failed_count > 0) toast.warning(`${response.data.failed_count} entries failed`);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Upload failed');
      setSubjectUploadResult({ success_count: 0, failed_count: 0, errors: [error.response?.data?.detail || 'Upload failed'] });
    } finally { setIsSubjectUploading(false); }
  };

  const resetSubjectUpload = () => {
    setSubjectUploadFile(null);
    setSubjectUploadResult(null);
    if (subjectFileRef.current) subjectFileRef.current.value = '';
  };

  useEffect(() => {
    fetchClasses();
    fetchLecturers();
  }, []);

  const fetchClasses = async () => {
    try {
      const response = await classAPI.getClasses();
      setClasses(response.data);
    } catch (error) {
      toast.error('Failed to fetch classes');
    } finally {
      setLoading(false);
    }
  };

  const fetchLecturers = async () => {
    try {
      const response = await userAPI.getUsers({ role: 'lecturer' });
      setLecturers(response.data);
    } catch (error) {
      console.error('Failed to fetch lecturers');
    }
  };

  const fetchClassBatches = async (classId) => {
    try {
      const response = await classBatchAPI.getAll({ class_id: classId });
      setClassBatches(response.data);
    } catch (error) {
      console.error('Failed to fetch batches');
    }
  };

  const fetchAvailableStudents = async (classId) => {
    if (!classId) return;
    setLoadingStudents(true);
    try {
      const response = await classBatchAPI.getAvailableStudents(classId);
      setAvailableStudents(response.data.available || []);
    } catch (error) {
      console.error('Failed to fetch students');
    } finally {
      setLoadingStudents(false);
    }
  };

  const addSubjectToForm = () => {
    if (!newSubject.name || !newSubject.code) {
      toast.error('Subject name and code are required');
      return;
    }
    setFormData({
      ...formData,
      subjects: [...formData.subjects, { ...newSubject }],
    });
    setNewSubject({ name: '', code: '', subject_type: 'theory', credits: 3 });
  };

  const removeSubjectFromForm = (index) => {
    setFormData({
      ...formData,
      subjects: formData.subjects.filter((_, i) => i !== index),
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);

    try {
      await classAPI.createClass({
        branch: formData.branch,
        year: parseInt(formData.year),
        division: formData.division,
        coordinator_id: formData.coordinator_id && formData.coordinator_id !== 'none' ? formData.coordinator_id : null,
        subjects: formData.subjects.length > 0 ? formData.subjects : undefined,
        practical_batch_count: parseInt(formData.practical_batch_count),
      });

      toast.success('Class created successfully');
      setIsDialogOpen(false);
      setFormData({ branch: '', year: '', division: '', coordinator_id: '', subjects: [], practical_batch_count: '3' });
      fetchClasses();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create class');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleUpdateBatchCount = async (classId, batchCount) => {
    try {
      await classAPI.updateBatchCount(classId, batchCount);
      toast.success('Practical batch count updated');
      fetchClasses();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to update batch count');
    }
  };

  const handleUpdateCoordinator = async (classId, coordinatorId) => {
    try {
      await classAPI.updateCoordinator(classId, coordinatorId === 'none' ? null : coordinatorId);
      toast.success('Coordinator updated successfully');
      setCoordinatorDialog(null);
      fetchClasses();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to update coordinator');
    }
  };

  const handleAddSubjectToClass = async (classId) => {
    if (!subjectFormData.name || !subjectFormData.code) {
      toast.error('Subject name and code are required');
      return;
    }
    setIsAddingSubject(true);

    try {
      await classAPI.addSubject(classId, subjectFormData);
      toast.success('Subject added successfully');
      setAddSubjectDialog(null);
      setSubjectFormData({ name: '', code: '', subject_type: 'theory', credits: 3 });
      fetchClasses();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to add subject');
    } finally {
      setIsAddingSubject(false);
    }
  };

  const handleDeleteSubject = async (subjectId) => {
    if (!window.confirm('Are you sure you want to delete this subject?')) return;

    try {
      await subjectAPI.deleteSubject(subjectId);
      toast.success('Subject deleted successfully');
      fetchClasses();
    } catch (error) {
      toast.error('Failed to delete subject');
    }
  };

  const handleDelete = async (classId) => {
    if (!window.confirm('Are you sure you want to delete this class?')) return;

    try {
      await classAPI.deleteClass(classId);
      toast.success('Class deleted successfully');
      fetchClasses();
    } catch (error) {
      toast.error('Failed to delete class');
    }
  };

  const handleCreateBatch = async (classId) => {
    if (!batchForm.name) {
      toast.error('Batch name is required');
      return;
    }
    if (selectedStudents.length === 0) {
      toast.error('Please select at least one student');
      return;
    }

    setCreatingBatch(true);
    try {
      await classBatchAPI.create({
        name: batchForm.name,
        class_id: classId,
        student_ids: selectedStudents,
      });
      toast.success('Batch created successfully');
      setBatchForm({ name: '', batch_size: 20 });
      setSelectedStudents([]);
      fetchClassBatches(classId);
      fetchAvailableStudents(classId);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create batch');
    } finally {
      setCreatingBatch(false);
    }
  };

  const handleAutoCreateBatches = async (classId) => {
    if (!window.confirm(`This will automatically divide all students into batches of ${batchForm.batch_size}. Continue?`)) return;

    try {
      const response = await classBatchAPI.autoCreate(classId, batchForm.batch_size);
      toast.success(response.data.message);
      fetchClassBatches(classId);
      fetchAvailableStudents(classId);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to auto-create batches');
    }
  };

  const handleDeleteBatch = async (batchId, classId) => {
    if (!window.confirm('Are you sure you want to delete this batch?')) return;

    try {
      await classBatchAPI.delete(batchId);
      toast.success('Batch deleted');
      fetchClassBatches(classId);
      fetchAvailableStudents(classId);
    } catch (error) {
      toast.error('Failed to delete batch');
    }
  };

  const openBatchDialog = (cls) => {
    setBatchDialog(cls.id);
    fetchClassBatches(cls.id);
    fetchAvailableStudents(cls.id);
    setBatchForm({ name: '', batch_size: 20 });
    setSelectedStudents([]);
  };

  const { departments: dynamicBranches } = useDepartments();

  const availableBranches = user?.role === 'hod' 
    ? dynamicBranches.filter(b => b.value === user.department)
    : dynamicBranches;

  const filteredLecturers = formData.branch 
    ? lecturers.filter(l => l.department === formData.branch)
    : lecturers;

  // Group classes by branch
  const classesByBranch = classes.reduce((acc, cls) => {
    if (!acc[cls.branch]) acc[cls.branch] = [];
    acc[cls.branch].push(cls);
    return acc;
  }, {});

  return (
    <div className="space-y-6 animate-fade-in" data-testid="manage-classes">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-heading text-2xl font-bold text-stone-800">Manage Classes</h1>
          <p className="text-stone-500">{canModify ? 'Create classes with subjects, coordinators & student batches' : 'View classes (Read-only)'}</p>
        </div>

        {canModify && (
          <div className="flex gap-2">
            <Dialog open={isSubjectUploadOpen} onOpenChange={(o) => { setIsSubjectUploadOpen(o); if (!o) resetSubjectUpload(); }}>
              <DialogTrigger asChild>
                <Button variant="outline" data-testid="bulk-upload-subjects-btn">
                  <Upload className="h-4 w-4 mr-2" /> Bulk Upload Subjects
                </Button>
              </DialogTrigger>
              <DialogContent className="max-w-lg">
                <DialogHeader>
                  <DialogTitle className="font-heading">Bulk Upload Subjects</DialogTitle>
                </DialogHeader>
                <div className="space-y-4">
                  <Card className="border-dashed">
                    <CardContent className="pt-4">
                      <div className="flex items-start gap-4">
                        <div className="p-2 rounded-lg bg-blue-50">
                          <FileSpreadsheet className="h-6 w-6 text-blue-600" />
                        </div>
                        <div className="flex-1">
                          <h4 className="font-medium text-stone-800">Step 1: Download Template</h4>
                          <p className="text-sm text-stone-500 mt-1">Download the Excel template</p>
                          <Button variant="outline" size="sm" onClick={handleDownloadSubjectTemplate} className="mt-2" data-testid="download-subject-template-btn">
                            <Download className="h-4 w-4 mr-2" /> Download Template
                          </Button>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                  <Card className="border-dashed">
                    <CardContent className="pt-4">
                      <div className="flex items-start gap-4">
                        <div className="p-2 rounded-lg bg-emerald-50">
                          <Upload className="h-6 w-6 text-emerald-600" />
                        </div>
                        <div className="flex-1">
                          <h4 className="font-medium text-stone-800">Step 2: Upload Excel File</h4>
                          <div className="mt-3">
                            <input type="file" ref={subjectFileRef} onChange={handleSubjectFileSelect} accept=".xlsx,.xls" className="hidden" />
                            {!subjectUploadFile ? (
                              <Button variant="outline" size="sm" onClick={() => subjectFileRef.current?.click()} data-testid="select-subject-file-btn">
                                <Upload className="h-4 w-4 mr-2" /> Select Excel File
                              </Button>
                            ) : (
                              <div className="flex items-center gap-3">
                                <div className="flex items-center gap-2 px-3 py-2 bg-stone-100 rounded-lg">
                                  <FileSpreadsheet className="h-4 w-4 text-emerald-600" />
                                  <span className="text-sm font-medium">{subjectUploadFile.name}</span>
                                </div>
                                <Button variant="ghost" size="sm" onClick={resetSubjectUpload}><XCircle className="h-4 w-4" /></Button>
                              </div>
                            )}
                          </div>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                  <Button onClick={handleSubjectBulkUpload} className="w-full bg-[#A81818] hover:bg-[#8B1414]" disabled={!subjectUploadFile || isSubjectUploading} data-testid="upload-subjects-btn">
                    {isSubjectUploading ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" />Uploading...</> : <><Upload className="mr-2 h-4 w-4" />Upload & Create Subjects</>}
                  </Button>
                  {subjectUploadResult && (
                    <div className="space-y-3">
                      {subjectUploadResult.success_count > 0 && (
                        <Alert className="border-emerald-200 bg-emerald-50">
                          <CheckCircle className="h-4 w-4 text-emerald-600" />
                          <AlertDescription className="text-emerald-700"><span className="font-semibold">{subjectUploadResult.success_count}</span> subjects created!</AlertDescription>
                        </Alert>
                      )}
                      {subjectUploadResult.errors?.length > 0 && (
                        <Alert className="border-red-200 bg-red-50">
                          <AlertCircle className="h-4 w-4 text-red-600" />
                          <AlertDescription className="text-red-700">
                            <span className="font-semibold">{subjectUploadResult.failed_count}</span> entries failed:
                            <ul className="mt-2 text-sm list-disc list-inside max-h-32 overflow-y-auto">
                              {subjectUploadResult.errors.map((err, i) => <li key={i}>{err}</li>)}
                            </ul>
                          </AlertDescription>
                        </Alert>
                      )}
                    </div>
                  )}
                </div>
              </DialogContent>
            </Dialog>
            <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
            <DialogTrigger asChild>
              <Button className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="add-class-btn">
                <Plus className="h-4 w-4 mr-2" />
                Add Class
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
              <DialogHeader>
                <DialogTitle className="font-heading">Create New Class</DialogTitle>
              </DialogHeader>
              <form onSubmit={handleSubmit} className="space-y-6">
                {/* Basic Class Info */}
                <div className="grid grid-cols-3 gap-4">
                  <div>
                    <Label>Branch</Label>
                    <Select
                      value={formData.branch}
                      onValueChange={(value) => setFormData({ ...formData, branch: value, coordinator_id: '' })}
                    >
                      <SelectTrigger data-testid="class-branch-select">
                        <SelectValue placeholder="Select Branch" />
                      </SelectTrigger>
                      <SelectContent>
                        {availableBranches.map((branch) => (
                          <SelectItem key={branch.value} value={branch.value}>
                            {branch.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div>
                  <Label>Year</Label>
                  <Select
                    value={formData.year}
                    onValueChange={(value) => setFormData({ ...formData, year: value })}
                  >
                    <SelectTrigger data-testid="class-year-select">
                      <SelectValue placeholder="Select Year" />
                    </SelectTrigger>
                    <SelectContent>
                      {YEARS.map((year) => (
                        <SelectItem key={year.value} value={year.value.toString()}>
                          {year.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <Label>Division</Label>
                  <Select
                    value={formData.division}
                    onValueChange={(value) => setFormData({ ...formData, division: value })}
                  >
                    <SelectTrigger data-testid="class-division-select">
                      <SelectValue placeholder="Select Division" />
                    </SelectTrigger>
                    <SelectContent>
                      {DIVISIONS.map((div) => (
                        <SelectItem key={div} value={div}>
                          Division {div}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>

              {/* Class Coordinator */}
              <div className="border-t pt-4">
                <Label className="text-base font-semibold flex items-center gap-2 mb-3">
                  <UserCog className="h-4 w-4 text-[#A81818]" />
                  Class Coordinator (Optional)
                </Label>
                <Select
                  value={formData.coordinator_id}
                  onValueChange={(value) => setFormData({ ...formData, coordinator_id: value })}
                >
                  <SelectTrigger data-testid="class-coordinator-select">
                    <SelectValue placeholder="Select a lecturer as coordinator" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="none">No Coordinator</SelectItem>
                    {filteredLecturers.map((lecturer) => (
                      <SelectItem key={lecturer.id} value={lecturer.id}>
                        {lecturer.name} ({lecturer.email})
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              {/* Practical Batch Count */}
              <div className="border-t pt-4">
                <Label className="text-base font-semibold flex items-center gap-2 mb-3">
                  <Layers className="h-4 w-4 text-amber-600" />
                  Practical Batches
                </Label>
                <p className="text-xs text-stone-500 mb-2">
                  Set the number of batches for practical lab sessions
                </p>
                <Select
                  value={formData.practical_batch_count}
                  onValueChange={(value) => setFormData({ ...formData, practical_batch_count: value })}
                >
                  <SelectTrigger data-testid="class-batch-count-select">
                    <SelectValue placeholder="Select batch count" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="1">1 Batch (All students together)</SelectItem>
                    <SelectItem value="2">2 Batches (A, B)</SelectItem>
                    <SelectItem value="3">3 Batches (A, B, C)</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              {/* Subject Management */}

              {/* Subjects Section */}
              <div className="border-t pt-4">
                <Label className="text-base font-semibold flex items-center gap-2 mb-3">
                  <BookOpen className="h-4 w-4 text-[#A81818]" />
                  Subjects (Optional)
                </Label>
                
                <div className="bg-stone-50 p-4 rounded-lg border border-stone-200 mb-4">
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                    <div>
                      <Label className="text-xs">Subject Name</Label>
                      <Input
                        placeholder="e.g., Data Structures"
                        value={newSubject.name}
                        onChange={(e) => setNewSubject({ ...newSubject, name: e.target.value })}
                      />
                    </div>
                    <div>
                      <Label className="text-xs">Subject Code</Label>
                      <Input
                        placeholder="e.g., CS301"
                        value={newSubject.code}
                        onChange={(e) => setNewSubject({ ...newSubject, code: e.target.value })}
                      />
                    </div>
                    <div>
                      <Label className="text-xs">Type</Label>
                      <Select
                        value={newSubject.subject_type}
                        onValueChange={(value) => setNewSubject({ ...newSubject, subject_type: value })}
                      >
                        <SelectTrigger>
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="theory">Theory (1 hr)</SelectItem>
                          <SelectItem value="practical">Practical (2 hr)</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    <div className="flex items-end">
                      <Button
                        type="button"
                        onClick={addSubjectToForm}
                        className="w-full bg-emerald-600 hover:bg-emerald-700"
                      >
                        <Plus className="h-4 w-4 mr-1" />
                        Add
                      </Button>
                    </div>
                  </div>
                </div>

                {formData.subjects.length > 0 && (
                  <div className="space-y-2">
                    {formData.subjects.map((subj, index) => (
                      <div key={index} className="flex items-center justify-between p-3 bg-white border border-stone-200 rounded-lg">
                        <div className="flex items-center gap-3">
                          {subj.subject_type === 'practical' ? (
                            <FlaskConical className="h-4 w-4 text-purple-600" />
                          ) : (
                            <GraduationCap className="h-4 w-4 text-blue-600" />
                          )}
                          <span className="font-medium">{subj.name}</span>
                          <span className="text-stone-500 text-sm">({subj.code})</span>
                        </div>
                        <Button type="button" variant="ghost" size="sm" onClick={() => removeSubjectFromForm(index)} className="text-red-600 hover:bg-red-50">
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <Button
                type="submit"
                className="w-full bg-[#A81818] hover:bg-[#8B1414]"
                disabled={isSubmitting || !formData.branch || !formData.year || !formData.division}
              >
                {isSubmitting ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" />Creating...</> : 'Create Class'}
              </Button>
            </form>
          </DialogContent>
        </Dialog>
          </div>
        )}
      </div>

      {/* Classes by Branch */}
      {loading ? (
        <div className="flex items-center justify-center py-12"><div className="spinner"></div></div>
      ) : Object.keys(classesByBranch).length > 0 ? (
        <div className="space-y-6">
          {Object.entries(classesByBranch).map(([branch, branchClasses]) => (
            <Card key={branch}>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <BookOpen className="h-5 w-5 text-[#A81818]" />
                  {branch} Engineering
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {branchClasses
                    .sort((a, b) => a.year - b.year || a.division.localeCompare(b.division))
                    .map((cls) => (
                      <div key={cls.id} className="border border-stone-200 rounded-lg overflow-hidden">
                        {/* Class Header */}
                        <div
                          className="p-4 bg-stone-50 flex items-center justify-between cursor-pointer hover:bg-stone-100 transition-colors"
                          onClick={() => setExpandedClass(expandedClass === cls.id ? null : cls.id)}
                        >
                          <div className="flex items-center gap-4">
                            <div>
                              <h3 className="font-semibold text-stone-800">Year {cls.year} - Division {cls.division}</h3>
                              <div className="flex flex-wrap items-center gap-3 mt-1 text-sm text-stone-500">
                                <span className="flex items-center gap-1"><Users className="h-4 w-4" />{cls.student_count} students</span>
                                <span className="flex items-center gap-1"><BookOpen className="h-4 w-4" />{cls.subjects?.length || 0} subjects</span>
                                <span className="flex items-center gap-1 text-amber-600"><Beaker className="h-4 w-4" />{cls.practical_batch_count || 3} batch{(cls.practical_batch_count || 3) > 1 ? 'es' : ''}</span>
                                {cls.coordinator_name && (
                                  <span className="flex items-center gap-1 text-emerald-600"><UserCog className="h-4 w-4" />{cls.coordinator_name}</span>
                                )}
                              </div>
                            </div>
                          </div>
                          <div className="flex items-center gap-2">
                            {canModify && (
                              <Button variant="ghost" size="sm" onClick={(e) => { e.stopPropagation(); handleDelete(cls.id); }} className="text-red-600 hover:bg-red-50">
                                <Trash2 className="h-4 w-4" />
                              </Button>
                            )}
                            {expandedClass === cls.id ? <ChevronUp className="h-5 w-5 text-stone-400" /> : <ChevronDown className="h-5 w-5 text-stone-400" />}
                          </div>
                        </div>

                        {/* Expanded Section */}
                        {expandedClass === cls.id && (
                          <div className="p-4 bg-white border-t border-stone-200">
                            <Tabs defaultValue="subjects" className="w-full">
                              <TabsList className="grid w-full grid-cols-4">
                                <TabsTrigger value="subjects">Subjects</TabsTrigger>
                                <TabsTrigger value="coordinator">Coordinator</TabsTrigger>
                                <TabsTrigger value="batches">Student Batches</TabsTrigger>
                                <TabsTrigger value="practical">Practical Config</TabsTrigger>
                              </TabsList>

                              {/* Subjects Tab */}
                              <TabsContent value="subjects" className="mt-4">
                                <div className="flex items-center justify-between mb-3">
                                  <Label className="text-sm font-semibold text-stone-700">Subjects</Label>
                                  {canModify && (
                                    <Dialog open={addSubjectDialog === cls.id} onOpenChange={(open) => setAddSubjectDialog(open ? cls.id : null)}>
                                      <DialogTrigger asChild>
                                        <Button size="sm" className="bg-[#A81818] hover:bg-[#8B1414]"><Plus className="h-3 w-3 mr-1" />Add Subject</Button>
                                      </DialogTrigger>
                                      <DialogContent>
                                        <DialogHeader><DialogTitle>Add Subject to Year {cls.year}</DialogTitle></DialogHeader>
                                        <div className="space-y-4">
                                          <div><Label>Subject Name</Label><Input placeholder="e.g., Data Structures" value={subjectFormData.name} onChange={(e) => setSubjectFormData({ ...subjectFormData, name: e.target.value })} /></div>
                                          <div><Label>Subject Code</Label><Input placeholder="e.g., CS301" value={subjectFormData.code} onChange={(e) => setSubjectFormData({ ...subjectFormData, code: e.target.value })} /></div>
                                          <div>
                                            <Label>Type</Label>
                                            <Select value={subjectFormData.subject_type} onValueChange={(value) => setSubjectFormData({ ...subjectFormData, subject_type: value })}>
                                              <SelectTrigger><SelectValue /></SelectTrigger>
                                            <SelectContent>
                                              <SelectItem value="theory">Theory (1 hour)</SelectItem>
                                              <SelectItem value="practical">Practical (2 hours)</SelectItem>
                                            </SelectContent>
                                          </Select>
                                        </div>
                                        <Button onClick={() => handleAddSubjectToClass(cls.id)} className="w-full bg-[#A81818] hover:bg-[#8B1414]" disabled={isAddingSubject}>
                                          {isAddingSubject ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" />Adding...</> : 'Add Subject'}
                                        </Button>
                                      </div>
                                    </DialogContent>
                                  </Dialog>
                                  )}
                                </div>

                                {cls.subjects && cls.subjects.length > 0 ? (
                                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                                    {cls.subjects.map((subj) => (
                                      <div key={subj.id} className="flex items-center justify-between p-3 bg-stone-50 rounded-lg border border-stone-200">
                                        <div className="flex items-center gap-2">
                                          {subj.subject_type === 'practical' ? <FlaskConical className="h-4 w-4 text-purple-600" /> : <GraduationCap className="h-4 w-4 text-blue-600" />}
                                          <div><span className="font-medium text-sm">{subj.name}</span><span className="text-xs text-stone-500 ml-2">({subj.code})</span></div>
                                        </div>
                                        <div className="flex items-center gap-2">
                                          <span className={`text-xs px-2 py-0.5 rounded-full ${subj.subject_type === 'practical' ? 'bg-purple-100 text-purple-700' : 'bg-blue-100 text-blue-700'}`}>
                                            {subj.subject_type === 'practical' ? '2 hr' : '1 hr'}
                                          </span>
                                          {canModify && (
                                            <Button variant="ghost" size="sm" onClick={() => handleDeleteSubject(subj.id)} className="text-red-600 hover:bg-red-50 h-7 w-7 p-0">
                                              <Trash2 className="h-3 w-3" />
                                            </Button>
                                          )}
                                        </div>
                                      </div>
                                    ))}
                                  </div>
                                ) : (
                                  <p className="text-sm text-stone-500 text-center py-4">No subjects added yet</p>
                                )}
                              </TabsContent>

                              {/* Coordinator Tab */}
                              <TabsContent value="coordinator" className="mt-4">
                                <Card className="border-emerald-200">
                                  <CardContent className="pt-4">
                                    {cls.coordinator_name ? (
                                      <div className="flex items-start justify-between">
                                        <div>
                                          <div className="flex items-center gap-2 text-emerald-700 font-medium mb-2"><UserCog className="h-5 w-5" />Class Coordinator</div>
                                          <p className="font-semibold text-lg">{cls.coordinator_name}</p>
                                          <div className="flex flex-wrap items-center gap-4 text-sm text-stone-500 mt-2">
                                            <span className="flex items-center gap-1"><Mail className="h-4 w-4" />{cls.coordinator_email}</span>
                                            {cls.coordinator_phone && <span className="flex items-center gap-1"><Phone className="h-4 w-4" />{cls.coordinator_phone}</span>}
                                          </div>
                                        </div>
                                        {canModify && (
                                          <Dialog open={coordinatorDialog === cls.id} onOpenChange={(open) => setCoordinatorDialog(open ? cls.id : null)}>
                                            <DialogTrigger asChild><Button variant="outline" size="sm">Change</Button></DialogTrigger>
                                            <DialogContent>
                                              <DialogHeader><DialogTitle>Update Class Coordinator</DialogTitle></DialogHeader>
                                              <Select defaultValue={cls.coordinator_id || ''} onValueChange={(value) => handleUpdateCoordinator(cls.id, value)}>
                                                <SelectTrigger><SelectValue placeholder="Select coordinator" /></SelectTrigger>
                                                <SelectContent>
                                                  <SelectItem value="none">Remove Coordinator</SelectItem>
                                                  {lecturers.filter(l => l.department === cls.branch).map((lecturer) => (
                                                    <SelectItem key={lecturer.id} value={lecturer.id}>{lecturer.name}</SelectItem>
                                                  ))}
                                                </SelectContent>
                                              </Select>
                                            </DialogContent>
                                        </Dialog>
                                        )}
                                      </div>
                                    ) : (
                                      <div className="text-center py-4">
                                        <UserCog className="h-12 w-12 mx-auto mb-3 text-stone-300" />
                                        <p className="text-stone-500 mb-3">No coordinator assigned</p>
                                        {canModify && (
                                          <Dialog open={coordinatorDialog === cls.id} onOpenChange={(open) => setCoordinatorDialog(open ? cls.id : null)}>
                                            <DialogTrigger asChild><Button className="bg-[#A81818] hover:bg-[#8B1414]"><Plus className="h-4 w-4 mr-2" />Assign Coordinator</Button></DialogTrigger>
                                            <DialogContent>
                                              <DialogHeader><DialogTitle>Assign Class Coordinator</DialogTitle></DialogHeader>
                                              <Select onValueChange={(value) => handleUpdateCoordinator(cls.id, value)}>
                                                <SelectTrigger><SelectValue placeholder="Select a lecturer" /></SelectTrigger>
                                                <SelectContent>
                                                  {lecturers.filter(l => l.department === cls.branch).map((lecturer) => (
                                                    <SelectItem key={lecturer.id} value={lecturer.id}>{lecturer.name} ({lecturer.email})</SelectItem>
                                                  ))}
                                                </SelectContent>
                                              </Select>
                                            </DialogContent>
                                          </Dialog>
                                        )}
                                      </div>
                                    )}
                                  </CardContent>
                                </Card>
                              </TabsContent>

                              {/* Student Batches Tab */}
                              <TabsContent value="batches" className="mt-4">
                                <div className="flex items-center justify-between mb-3">
                                  <Label className="text-sm font-semibold text-stone-700 flex items-center gap-2">
                                    <Layers className="h-4 w-4 text-purple-600" />
                                    Student Batches
                                  </Label>
                                  {canModify && (
                                    <Button size="sm" className="bg-purple-600 hover:bg-purple-700" onClick={() => openBatchDialog(cls)}>
                                      <Plus className="h-3 w-3 mr-1" />Manage Batches
                                    </Button>
                                  )}
                                </div>

                                {/* Batch Management Dialog */}
                                <Dialog open={batchDialog === cls.id} onOpenChange={(open) => !open && setBatchDialog(null)}>
                                  <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
                                    <DialogHeader>
                                      <DialogTitle className="font-heading">Manage Batches - {cls.branch} Y{cls.year} {cls.division}</DialogTitle>
                                    </DialogHeader>

                                    <p className="text-sm text-stone-500 mb-4">
                                      Batches created here apply to <strong>all subjects</strong> and <strong>mentor assignment</strong> for this class.
                                    </p>

                                    {/* Existing Batches */}
                                    {classBatches.length > 0 && (
                                      <div className="mb-6">
                                        <Label className="text-sm font-semibold mb-2 block">Existing Batches ({classBatches.length})</Label>
                                        <div className="space-y-2">
                                          {classBatches.map((batch) => (
                                            <div key={batch.id} className="flex items-center justify-between p-3 bg-purple-50 rounded-lg border border-purple-200">
                                              <div>
                                                <p className="font-medium">{batch.name}</p>
                                                <p className="text-xs text-stone-500">{batch.student_count} students</p>
                                              </div>
                                              <Button variant="ghost" size="sm" onClick={() => handleDeleteBatch(batch.id, cls.id)} className="text-red-600 hover:bg-red-50">
                                                <Trash2 className="h-4 w-4" />
                                              </Button>
                                            </div>
                                          ))}
                                        </div>
                                      </div>
                                    )}

                                    {/* Create New Batch */}
                                    <div className="space-y-4 border-t pt-4">
                                      <Label className="text-sm font-semibold">Create New Batch</Label>
                                      
                                      <div className="grid grid-cols-2 gap-4">
                                        <div>
                                          <Label className="text-xs">Batch Name</Label>
                                          <Input placeholder="e.g., Batch A" value={batchForm.name} onChange={(e) => setBatchForm({ ...batchForm, name: e.target.value })} />
                                        </div>
                                        <div>
                                          <Label className="text-xs">Batch Size (for auto-create)</Label>
                                          <Input type="number" min="5" max="50" value={batchForm.batch_size} onChange={(e) => setBatchForm({ ...batchForm, batch_size: parseInt(e.target.value) || 20 })} />
                                        </div>
                                      </div>

                                      <div className="flex items-center justify-between">
                                        <Label className="text-xs">Select Students ({selectedStudents.length} selected)</Label>
                                        <div className="flex gap-2">
                                          <Button type="button" variant="outline" size="sm" onClick={() => setSelectedStudents(availableStudents.map(s => s.id))}>Select All</Button>
                                          <Button type="button" variant="outline" size="sm" onClick={() => handleAutoCreateBatches(cls.id)}>
                                            <Sparkles className="h-3 w-3 mr-1" />Auto-Create All
                                          </Button>
                                        </div>
                                      </div>

                                      {loadingStudents ? (
                                        <div className="flex items-center justify-center py-6"><Loader2 className="h-6 w-6 animate-spin text-purple-600" /></div>
                                      ) : availableStudents.length > 0 ? (
                                        <div className="max-h-48 overflow-y-auto border border-stone-200 rounded-lg p-2 space-y-1">
                                          {availableStudents.map((student) => (
                                            <div
                                              key={student.id}
                                              className={`flex items-center gap-3 p-2 rounded-lg cursor-pointer transition-colors ${
                                                selectedStudents.includes(student.id) ? 'bg-purple-100 border border-purple-300' : 'hover:bg-stone-50 border border-transparent'
                                              }`}
                                              onClick={() => setSelectedStudents(prev => prev.includes(student.id) ? prev.filter(id => id !== student.id) : [...prev, student.id])}
                                            >
                                              <Checkbox checked={selectedStudents.includes(student.id)} />
                                              <span className="text-sm">{student.name}</span>
                                              <span className="text-xs text-stone-500">({student.enrollment_no})</span>
                                            </div>
                                          ))}
                                        </div>
                                      ) : (
                                        <p className="text-sm text-stone-500 text-center py-4 bg-stone-50 rounded-lg">All students are assigned to batches</p>
                                      )}

                                      <Button onClick={() => handleCreateBatch(cls.id)} className="w-full bg-purple-600 hover:bg-purple-700" disabled={creatingBatch || !batchForm.name || selectedStudents.length === 0}>
                                        {creatingBatch ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" />Creating...</> : `Create Batch with ${selectedStudents.length} Students`}
                                      </Button>
                                    </div>
                                  </DialogContent>
                                </Dialog>

                                <p className="text-sm text-stone-500 text-center py-4 bg-stone-50 rounded-lg">
                                  Click "Manage Batches" to create batches for practicals & mentor assignment
                                </p>
                              </TabsContent>

                              {/* Practical Config Tab */}
                              <TabsContent value="practical" className="mt-4">
                                <div className="space-y-4">
                                  <div className="flex items-center gap-2 mb-2">
                                    <Beaker className="h-5 w-5 text-amber-600" />
                                    <Label className="text-sm font-semibold text-stone-700">Practical Session Configuration</Label>
                                  </div>
                                  
                                  <div className="p-4 bg-amber-50 rounded-lg border border-amber-200">
                                    <p className="text-sm text-amber-800 mb-3">
                                      Configure how many batches this class has for practical lab sessions. 
                                      The 2-hour practical slot will be divided accordingly.
                                    </p>
                                    
                                    <div className="flex items-center gap-4">
                                      <Label className="whitespace-nowrap">Practical Batches:</Label>
                                      {canModify ? (
                                        <Select
                                          value={String(cls.practical_batch_count || 3)}
                                          onValueChange={(value) => handleUpdateBatchCount(cls.id, parseInt(value))}
                                        >
                                          <SelectTrigger className="w-48" data-testid={`batch-count-${cls.id}`}>
                                            <SelectValue />
                                          </SelectTrigger>
                                          <SelectContent>
                                            <SelectItem value="1">1 Batch (All together)</SelectItem>
                                            <SelectItem value="2">2 Batches (A, B)</SelectItem>
                                            <SelectItem value="3">3 Batches (A, B, C)</SelectItem>
                                          </SelectContent>
                                        </Select>
                                      ) : (
                                        <span className="font-medium">{cls.practical_batch_count || 3} Batch{(cls.practical_batch_count || 3) > 1 ? 'es' : ''}</span>
                                      )}
                                    </div>
                                    
                                    <div className="mt-3 text-xs text-amber-700">
                                      <p><strong>Current:</strong> {cls.practical_batch_count || 3} batch{(cls.practical_batch_count || 3) > 1 ? 'es' : ''}</p>
                                      <p className="mt-1">
                                        {cls.practical_batch_count === 1 && "All students attend practical together"}
                                        {cls.practical_batch_count === 2 && "Batches: A, B (2 lecturers can be assigned)"}
                                        {(cls.practical_batch_count === 3 || !cls.practical_batch_count) && "Batches: A, B, C (3 lecturers can be assigned)"}
                                      </p>
                                    </div>
                                  </div>
                                </div>
                              </TabsContent>
                            </Tabs>
                          </div>
                        )}
                      </div>
                    ))}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        <Card>
          <CardContent className="py-12">
            <div className="text-center text-stone-500">
              <BookOpen className="h-12 w-12 mx-auto mb-3 opacity-50" />
              <p>No classes found</p>
              <p className="text-sm mt-1">Create a class to get started</p>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
