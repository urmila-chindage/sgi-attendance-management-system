import React, { useState, useEffect, useRef } from 'react';
import { useAuth } from '../context/AuthContext';
import { userAPI, studentAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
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
import { Alert, AlertDescription } from '../components/ui/alert';
import { Checkbox } from '../components/ui/checkbox';
import { BRANCHES, YEARS, DIVISIONS } from '../lib/utils';
import { useDepartments } from '../hooks/useDepartments';
import { 
  GraduationCap, 
  Plus, 
  Search, 
  Trash2, 
  Pencil,
  Users,
  Loader2, 
  Upload, 
  Download, 
  FileSpreadsheet,
  CheckCircle,
  XCircle,
  AlertCircle
} from 'lucide-react';

export default function ManageStudents() {
  const { user } = useAuth();
  const [students, setStudents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterBranch, setFilterBranch] = useState('');
  const [filterYear, setFilterYear] = useState('');
  const [filterDivision, setFilterDivision] = useState('');
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [activeTab, setActiveTab] = useState('single');
  
  // Check if user can modify (not view-only Principal)
  const canModify = user?.role !== 'principal';
  
  // Bulk upload state
  const [uploadFile, setUploadFile] = useState(null);
  const [overwriteExisting, setOverwriteExisting] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const [editingStudent, setEditingStudent] = useState(null);
  const [editForm, setEditForm] = useState({});
  const [editSaving, setEditSaving] = useState(false);
  const [batchDialogOpen, setBatchDialogOpen] = useState(false);
  const [batchEdits, setBatchEdits] = useState({});
  const [batchSaving, setBatchSaving] = useState(false);
  const fileInputRef = useRef(null);

  // Form state for single student
  const [formData, setFormData] = useState({
    name: '',
    email: '',
    password: '',
    department: '',
    year: '',
    division: '',
    roll_number: '',
    batch: '',
    enrollment_no: '',
    phone: '',
    parent_email: '',
  });

  useEffect(() => {
    fetchStudents();
  }, [filterBranch, filterYear, filterDivision]);

  const fetchStudents = async () => {
    try {
      const params = { role: 'student' };
      if (filterBranch && filterBranch !== 'all') params.department = filterBranch;
      if (filterYear && filterYear !== 'all') params.year = parseInt(filterYear);
      if (filterDivision && filterDivision !== 'all') params.division = filterDivision;
      
      const response = await userAPI.getUsers(params);
      setStudents(response.data);
    } catch (error) {
      toast.error('Failed to fetch students');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);

    try {
      const response = await fetch(`${process.env.REACT_APP_BACKEND_URL}/api/auth/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...formData,
          role: 'student',
          year: parseInt(formData.year),
        }),
      });

      if (!response.ok) {
        const data = await response.json();
        throw new Error(data.detail || 'Failed to add student');
      }

      toast.success('Student added successfully');
      setIsDialogOpen(false);
      setFormData({
        name: '',
        email: '',
        password: '',
        department: '',
        year: '',
        division: '',
        roll_number: '',
        batch: '',
        enrollment_no: '',
        phone: '',
        parent_email: '',
      });
      fetchStudents();
    } catch (error) {
      toast.error(error.message);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handlePurgeAll = async () => {
    if (!filterBranch || filterBranch === 'all') {
      toast.error('Select a branch filter first to delete all its students');
      return;
    }
    const scope = `${filterBranch}${filterYear && filterYear !== 'all' ? ` - Year ${filterYear}` : ''}${filterDivision && filterDivision !== 'all' ? ` - Div ${filterDivision}` : ''}`;
    const typed = window.prompt(
      `⚠️ This will PERMANENTLY delete ALL students in:\n${scope}\n\nIncluding their parent accounts, attendance records and old hidden records. This CANNOT be undone.\n\nType DELETE to confirm:`
    );
    if (typed !== 'DELETE') return;
    try {
      const payload = { department: filterBranch };
      if (filterYear && filterYear !== 'all') payload.year = parseInt(filterYear);
      if (filterDivision && filterDivision !== 'all') payload.division = filterDivision;
      const res = await userAPI.purgeStudents(payload);
      toast.success(res.data.message);
      fetchStudents();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to delete students');
    }
  };

  const openBatchDialog = () => {
    if (!filterBranch || filterBranch === 'all') {
      toast.error('Select a branch filter first (year & division recommended) to manage batches');
      return;
    }
    setBatchEdits({});
    setBatchDialogOpen(true);
  };

  const handleBatchSave = async () => {
    const updates = Object.entries(batchEdits).map(([student_id, batch]) => ({ student_id, batch }));
    if (updates.length === 0) { toast.info('No batch changes made'); return; }
    setBatchSaving(true);
    try {
      const res = await userAPI.bulkUpdateBatches({ updates });
      toast.success(res.data.message);
      setBatchDialogOpen(false);
      setBatchEdits({});
      fetchStudents();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to update batches');
    } finally { setBatchSaving(false); }
  };

  const openEdit = (student) => {
    setEditingStudent(student);
    setEditForm({
      name: student.name || '',
      roll_number: student.roll_number || '',
      enrollment_no: student.enrollment_no || '',
      email: student.email || '',
      phone: student.phone || '',
      parent_phone: student.parent_phone || '',
      year: String(student.year || ''),
      division: student.division || '',
      batch: student.batch || '',
    });
  };

  const handleEditSave = async (e) => {
    e.preventDefault();
    setEditSaving(true);
    try {
      const payload = { ...editForm, year: parseInt(editForm.year) };
      await userAPI.updateUser(editingStudent.id, payload);
      toast.success('Student updated successfully');
      setEditingStudent(null);
      fetchStudents();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to update student');
    } finally { setEditSaving(false); }
  };

  const handleDelete = async (studentId) => {
    if (!window.confirm('Are you sure you want to delete this student?')) return;

    try {
      await userAPI.deleteUser(studentId);
      toast.success('Student deleted successfully');
      fetchStudents();
    } catch (error) {
      toast.error('Failed to delete student');
    }
  };

  // Bulk Upload Functions
  const handleDownloadTemplate = async () => {
    try {
      const blob = await studentAPI.downloadTemplate();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `student_upload_template_${user?.department || 'All'}.xlsx`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
      toast.success('Template downloaded successfully');
    } catch (error) {
      toast.error('Failed to download template');
    }
  };

  const handleFileSelect = (e) => {
    const file = e.target.files[0];
    if (file) {
      if (!file.name.endsWith('.xlsx') && !file.name.endsWith('.xls')) {
        toast.error('Please select an Excel file (.xlsx or .xls)');
        return;
      }
      setUploadFile(file);
      setUploadResult(null);
    }
  };

  const handleBulkUpload = async () => {
    if (!uploadFile) {
      toast.error('Please select a file first');
      return;
    }

    setIsUploading(true);
    setUploadResult(null);

    try {
      const response = await studentAPI.bulkUpload(uploadFile, overwriteExisting);
      setUploadResult(response.data);
      
      if (response.data.success_count > 0) {
        const replaced = response.data.replaced_count > 0 ? ` (${response.data.replaced_count} old records replaced)` : '';
        toast.success(`${response.data.success_count} students created successfully${replaced}`);
        fetchStudents();
      }
      
      if (response.data.failed_count > 0) {
        toast.warning(`${response.data.failed_count} entries failed`);
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to upload file');
      setUploadResult({
        success_count: 0,
        failed_count: 0,
        errors: [error.response?.data?.detail || 'Upload failed'],
      });
    } finally {
      setIsUploading(false);
    }
  };

  const resetUpload = () => {
    setUploadFile(null);
    setUploadResult(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const filteredStudents = students.filter(student =>
    student.name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    student.enrollment_no?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    student.email?.toLowerCase().includes(searchTerm.toLowerCase())
  ).sort((a, b) => {
    const ra = parseInt(a.roll_number) || 0;
    const rb = parseInt(b.roll_number) || 0;
    return ra - rb;
  });

  const { departments: dynamicBranches } = useDepartments();

  const availableBranches = user?.role === 'hod' 
    ? dynamicBranches.filter(b => b.value === user.department)
    : dynamicBranches;

  return (
    <div className="space-y-4 sm:space-y-6 animate-fade-in" data-testid="manage-students">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 sm:gap-4">
        <div>
          <h1 className="font-heading text-xl sm:text-2xl font-bold text-stone-800">Manage Students</h1>
          <p className="text-sm sm:text-base text-stone-500">
            {canModify ? 'View and manage student records' : 'View student records (Read-only)'}
          </p>
        </div>

        {canModify && (
        <div className="flex flex-col sm:flex-row gap-2">
          <Button
            variant="outline"
            className="border-indigo-300 text-indigo-700 hover:bg-indigo-50 w-full sm:w-auto"
            onClick={openBatchDialog}
            data-testid="manage-batches-btn"
          >
            <Users className="h-4 w-4 mr-2" />
            Manage Batches
          </Button>
          <Button
            variant="outline"
            className="border-red-300 text-red-600 hover:bg-red-50 hover:text-red-700 w-full sm:w-auto"
            onClick={handlePurgeAll}
            data-testid="delete-all-students-btn"
          >
            <Trash2 className="h-4 w-4 mr-2" />
            Delete All
          </Button>
          <Dialog open={isDialogOpen} onOpenChange={(open) => {
            setIsDialogOpen(open);
            if (!open) {
              resetUpload();
              setActiveTab('single');
            }
          }}>
            <DialogTrigger asChild>
              <Button className="bg-[#A81818] hover:bg-[#8B1414] w-full sm:w-auto" data-testid="add-student-btn">
                <Plus className="h-4 w-4 mr-2" />
                Add Students
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-lg">
              <DialogHeader>
                <DialogTitle className="font-heading">Add Students</DialogTitle>
              </DialogHeader>
              
              <Tabs value={activeTab} onValueChange={setActiveTab}>
                <TabsList className="grid w-full grid-cols-2">
                  <TabsTrigger value="single" data-testid="tab-single">
                    <Plus className="h-4 w-4 mr-2" />
                    Single Student
                  </TabsTrigger>
                  <TabsTrigger value="bulk" data-testid="tab-bulk">
                    <Upload className="h-4 w-4 mr-2" />
                    Bulk Upload
                  </TabsTrigger>
                </TabsList>

                {/* Single Student Tab */}
                <TabsContent value="single" className="mt-4">
                <form onSubmit={handleSubmit} className="space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div className="col-span-2">
                      <Label>Full Name</Label>
                      <Input
                        value={formData.name}
                        onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                        required
                        data-testid="student-name-input"
                      />
                    </div>
                    <div className="col-span-2">
                      <Label>Email</Label>
                      <Input
                        type="email"
                        value={formData.email}
                        onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                        required
                        data-testid="student-email-input"
                      />
                    </div>
                    <div className="col-span-2">
                      <Label>Password</Label>
                      <Input
                        type="password"
                        value={formData.password}
                        onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                        required
                        data-testid="student-password-input"
                      />
                    </div>
                    <div>
                      <Label>Branch</Label>
                      <Select
                        value={formData.department}
                        onValueChange={(value) => setFormData({ ...formData, department: value })}
                      >
                        <SelectTrigger data-testid="student-branch-select">
                          <SelectValue placeholder="Select" />
                        </SelectTrigger>
                        <SelectContent>
                          {availableBranches.map((branch) => (
                            <SelectItem key={branch.value} value={branch.value}>
                              {branch.value}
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
                        <SelectTrigger data-testid="student-year-select">
                          <SelectValue placeholder="Select" />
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
                        <SelectTrigger data-testid="student-division-select">
                          <SelectValue placeholder="Select" />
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
                    <div>
                      <Label>Enrollment No</Label>
                      <Input
                        value={formData.enrollment_no}
                        onChange={(e) => setFormData({ ...formData, enrollment_no: e.target.value })}
                        required
                        data-testid="student-enrollment-input"
                      />
                    </div>
                    <div>
                      <Label>Phone</Label>
                      <Input
                        value={formData.phone}
                        onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                        data-testid="student-phone-input"
                      />
                    </div>
                    <div>
                      <Label>Parent Email</Label>
                      <Input
                        type="email"
                        value={formData.parent_email}
                        onChange={(e) => setFormData({ ...formData, parent_email: e.target.value })}
                        data-testid="student-parent-email-input"
                      />
                    </div>
                  </div>
                  <Button
                    type="submit"
                    className="w-full bg-[#A81818] hover:bg-[#8B1414]"
                    disabled={isSubmitting}
                    data-testid="submit-student-btn"
                  >
                    {isSubmitting ? (
                      <>
                        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                        Adding...
                      </>
                    ) : (
                      'Add Student'
                    )}
                  </Button>
                </form>
              </TabsContent>

              {/* Bulk Upload Tab */}
              <TabsContent value="bulk" className="mt-4 space-y-4">
                {/* Step 1: Download Template */}
                <Card className="border-dashed">
                  <CardContent className="pt-4">
                    <div className="flex items-start gap-4">
                      <div className="p-2 rounded-lg bg-blue-50">
                        <FileSpreadsheet className="h-6 w-6 text-blue-600" />
                      </div>
                      <div className="flex-1">
                        <h4 className="font-medium text-stone-800">Step 1: Download Template</h4>
                        <p className="text-sm text-stone-500 mt-1">
                          Download the Excel template with sample data and instructions
                        </p>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={handleDownloadTemplate}
                          className="mt-2"
                          data-testid="download-template-btn"
                        >
                          <Download className="h-4 w-4 mr-2" />
                          Download Template
                        </Button>
                      </div>
                    </div>
                  </CardContent>
                </Card>

                {/* Step 2: Upload File */}
                <Card className="border-dashed">
                  <CardContent className="pt-4">
                    <div className="flex items-start gap-4">
                      <div className="p-2 rounded-lg bg-emerald-50">
                        <Upload className="h-6 w-6 text-emerald-600" />
                      </div>
                      <div className="flex-1">
                        <h4 className="font-medium text-stone-800">Step 2: Upload Excel File</h4>
                        <p className="text-sm text-stone-500 mt-1">
                          Fill in the template and upload the completed Excel file
                        </p>
                        
                        <div className="mt-3">
                          <input
                            type="file"
                            ref={fileInputRef}
                            onChange={handleFileSelect}
                            accept=".xlsx,.xls"
                            className="hidden"
                            data-testid="file-input"
                          />
                          
                          {!uploadFile ? (
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => fileInputRef.current?.click()}
                              data-testid="select-file-btn"
                            >
                              <Upload className="h-4 w-4 mr-2" />
                              Select Excel File
                            </Button>
                          ) : (
                            <div className="flex items-center gap-3">
                              <div className="flex items-center gap-2 px-3 py-2 bg-stone-100 rounded-lg">
                                <FileSpreadsheet className="h-4 w-4 text-emerald-600" />
                                <span className="text-sm font-medium">{uploadFile.name}</span>
                              </div>
                              <Button
                                variant="ghost"
                                size="sm"
                                onClick={resetUpload}
                              >
                                <XCircle className="h-4 w-4" />
                              </Button>
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  </CardContent>
                </Card>

                {/* Overwrite option */}
                <label className="flex items-start gap-2.5 p-3 rounded-lg border border-amber-200 bg-amber-50 cursor-pointer">
                  <Checkbox
                    checked={overwriteExisting}
                    onCheckedChange={(v) => setOverwriteExisting(!!v)}
                    className="mt-0.5"
                    data-testid="overwrite-existing-checkbox"
                  />
                  <span className="text-xs text-amber-800">
                    <span className="font-semibold">Replace existing records</span> — if an enrollment no, email or roll number already exists (including old/hidden data), the old student will be <span className="font-semibold">permanently deleted</span> along with their parent account and attendance, then re-created from this sheet.
                  </span>
                </label>

                {/* Upload Button */}
                <Button
                  onClick={handleBulkUpload}
                  className="w-full bg-[#A81818] hover:bg-[#8B1414]"
                  disabled={!uploadFile || isUploading}
                  data-testid="upload-btn"
                >
                  {isUploading ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Uploading...
                    </>
                  ) : (
                    <>
                      <Upload className="mr-2 h-4 w-4" />
                      Upload & Create Students
                    </>
                  )}
                </Button>

                {/* Upload Results */}
                {uploadResult && (
                  <div className="space-y-3">
                    {/* Success Message */}
                    {uploadResult.success_count > 0 && (
                      <Alert className="border-emerald-200 bg-emerald-50">
                        <CheckCircle className="h-4 w-4 text-emerald-600" />
                        <AlertDescription className="text-emerald-700">
                          <span className="font-semibold">{uploadResult.success_count}</span> students created successfully!
                        </AlertDescription>
                      </Alert>
                    )}

                    {/* Error Messages */}
                    {uploadResult.errors && uploadResult.errors.length > 0 && (
                      <Alert className="border-red-200 bg-red-50">
                        <AlertCircle className="h-4 w-4 text-red-600" />
                        <AlertDescription className="text-red-700">
                          <span className="font-semibold">{uploadResult.failed_count}</span> entries failed:
                          <ul className="mt-2 text-sm list-disc list-inside max-h-32 overflow-y-auto">
                            {uploadResult.errors.map((error, idx) => (
                              <li key={idx}>{error}</li>
                            ))}
                          </ul>
                        </AlertDescription>
                      </Alert>
                    )}
                  </div>
                )}

                {/* Help Text */}
                <p className="text-xs text-stone-500 text-center">
                  Default password for all uploaded students: <code className="bg-stone-100 px-1 rounded">Sgi@123</code>
                </p>
              </TabsContent>
            </Tabs>
          </DialogContent>
        </Dialog>
        </div>
        )}
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-3 sm:p-4">
          <div className="flex flex-col gap-3 sm:grid sm:grid-cols-2 lg:grid-cols-5 sm:gap-4">
            <div className="lg:col-span-2 relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-stone-400" />
              <Input
                placeholder="Search by name, email or enrollment..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-10 text-sm sm:text-base"
                data-testid="search-students-input"
              />
            </div>
            <Select value={filterBranch} onValueChange={setFilterBranch}>
              <SelectTrigger data-testid="filter-branch-select" className="text-sm sm:text-base">
                <SelectValue placeholder="All Branches" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Branches</SelectItem>
                {availableBranches.map((branch) => (
                  <SelectItem key={branch.value} value={branch.value}>
                    {branch.value}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Select value={filterYear} onValueChange={setFilterYear}>
              <SelectTrigger data-testid="filter-year-select" className="text-sm sm:text-base">
                <SelectValue placeholder="All Years" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Years</SelectItem>
                {YEARS.map((year) => (
                  <SelectItem key={year.value} value={year.value.toString()}>
                    {year.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Select value={filterDivision} onValueChange={setFilterDivision}>
              <SelectTrigger data-testid="filter-division-select" className="text-sm sm:text-base">
                <SelectValue placeholder="All Divisions" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Divisions</SelectItem>
                {DIVISIONS.map((div) => (
                  <SelectItem key={div} value={div}>
                    Division {div}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* Manage Batches Dialog */}
      <Dialog open={batchDialogOpen} onOpenChange={setBatchDialogOpen}>
        <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto" data-testid="manage-batches-dialog">
          <DialogHeader>
            <DialogTitle className="font-heading flex items-center gap-2">
              <Users className="h-5 w-5 text-indigo-600" /> Manage Practical Batches
            </DialogTitle>
          </DialogHeader>
          <div className="p-2.5 bg-emerald-50 rounded-lg border border-emerald-200">
            <p className="text-xs text-emerald-700">✓ Safe to rearrange anytime — already marked attendance will NOT change. New batches apply only to future attendance.</p>
          </div>
          <p className="text-xs text-stone-500">
            {filterBranch}{filterYear && filterYear !== 'all' ? ` • Year ${filterYear}` : ''}{filterDivision && filterDivision !== 'all' ? ` • Div ${filterDivision}` : ''} — {filteredStudents.length} students
          </p>
          <div className="max-h-96 overflow-y-auto divide-y">
            {filteredStudents.map((student) => {
              const current = batchEdits[student.id] ?? student.batch ?? '';
              const options = Array.from(new Set(['A', 'B', 'C', student.batch].filter(Boolean)));
              return (
                <div key={student.id} className="flex items-center justify-between gap-3 py-2" data-testid={`batch-row-${student.id}`}>
                  <div className="flex items-center gap-3 min-w-0">
                    <span className="w-8 text-sm font-semibold text-stone-600 shrink-0">{student.roll_number || '-'}</span>
                    <span className="text-sm truncate">{student.name}</span>
                  </div>
                  <div className="flex gap-1 shrink-0">
                    {options.map((b) => (
                      <button
                        key={b}
                        type="button"
                        onClick={() => setBatchEdits(prev => ({ ...prev, [student.id]: b }))}
                        className={`px-3 py-1 rounded-md text-xs font-semibold border transition-colors ${current === b ? 'bg-indigo-600 text-white border-indigo-600' : 'bg-white text-stone-600 border-stone-300 hover:border-indigo-400'}`}
                        data-testid={`batch-${b}-${student.id}`}
                      >
                        {b}
                      </button>
                    ))}
                  </div>
                </div>
              );
            })}
            {filteredStudents.length === 0 && <p className="py-6 text-center text-sm text-stone-400">No students match the current filters</p>}
          </div>
          <div className="flex gap-3 pt-1">
            <Button type="button" variant="outline" className="flex-1" onClick={() => setBatchDialogOpen(false)}>Cancel</Button>
            <Button className="flex-1 bg-indigo-600 hover:bg-indigo-700" onClick={handleBatchSave} disabled={batchSaving} data-testid="save-batches-btn">
              {batchSaving ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" />Saving...</> : `Save ${Object.keys(batchEdits).length} Change(s)`}
            </Button>
          </div>
        </DialogContent>
      </Dialog>

      {/* Edit Student Dialog */}
      <Dialog open={!!editingStudent} onOpenChange={(open) => !open && setEditingStudent(null)}>
        <DialogContent className="max-w-lg max-h-[90vh] overflow-y-auto" data-testid="edit-student-dialog">
          <DialogHeader>
            <DialogTitle className="font-heading flex items-center gap-2">
              <Pencil className="h-5 w-5 text-blue-600" /> Edit Student
            </DialogTitle>
          </DialogHeader>
          <form onSubmit={handleEditSave} className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <div className="col-span-2">
                <Label>Full Name</Label>
                <Input value={editForm.name || ''} onChange={(e) => setEditForm(p => ({ ...p, name: e.target.value }))} required data-testid="edit-student-name" />
              </div>
              <div>
                <Label>Roll Number</Label>
                <Input value={editForm.roll_number || ''} onChange={(e) => setEditForm(p => ({ ...p, roll_number: e.target.value }))} required data-testid="edit-student-roll" />
              </div>
              <div>
                <Label>Enrollment (PRN)</Label>
                <Input value={editForm.enrollment_no || ''} onChange={(e) => setEditForm(p => ({ ...p, enrollment_no: e.target.value }))} required data-testid="edit-student-enrollment" />
              </div>
              <div>
                <Label>Year</Label>
                <Select value={editForm.year || ''} onValueChange={(v) => setEditForm(p => ({ ...p, year: v }))}>
                  <SelectTrigger data-testid="edit-student-year"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {[1, 2, 3, 4].map(y => <SelectItem key={y} value={String(y)}>Year {y}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <div>
                <Label>Division</Label>
                <Input value={editForm.division || ''} onChange={(e) => setEditForm(p => ({ ...p, division: e.target.value.toUpperCase() }))} required data-testid="edit-student-division" />
              </div>
              <div>
                <Label>Batch</Label>
                <Input value={editForm.batch || ''} onChange={(e) => setEditForm(p => ({ ...p, batch: e.target.value.toUpperCase() }))} placeholder="A / B / C" data-testid="edit-student-batch" />
              </div>
              <div>
                <Label>Mobile No (login ID)</Label>
                <Input value={editForm.phone || ''} onChange={(e) => setEditForm(p => ({ ...p, phone: e.target.value }))} data-testid="edit-student-phone" />
              </div>
              <div>
                <Label>Parent Mobile No</Label>
                <Input value={editForm.parent_phone || ''} onChange={(e) => setEditForm(p => ({ ...p, parent_phone: e.target.value }))} data-testid="edit-student-parent-phone" />
              </div>
              <div>
                <Label>Email</Label>
                <Input value={editForm.email || ''} onChange={(e) => setEditForm(p => ({ ...p, email: e.target.value }))} data-testid="edit-student-email" />
              </div>
            </div>
            <div className="flex gap-3 pt-1">
              <Button type="button" variant="outline" className="flex-1" onClick={() => setEditingStudent(null)}>Cancel</Button>
              <Button type="submit" className="flex-1 bg-blue-600 hover:bg-blue-700" disabled={editSaving} data-testid="edit-student-save-btn">
                {editSaving ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" />Saving...</> : 'Save Changes'}
              </Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>

      {/* Students Table */}
      <Card>
        <CardHeader className="p-3 sm:p-4 lg:p-6">
          <CardTitle className="flex items-center gap-2 text-base sm:text-lg">
            <GraduationCap className="h-4 w-4 sm:h-5 sm:w-5 text-[#A81818]" />
            Students ({filteredStudents.length})
          </CardTitle>
        </CardHeader>
        <CardContent className="p-0 sm:p-4 lg:p-6 sm:pt-0">
          {loading ? (
            <div className="flex items-center justify-center py-12">
              <div className="spinner"></div>
            </div>
          ) : filteredStudents.length > 0 ? (
            <>
              {/* Desktop Table View */}
              <div className="hidden sm:block overflow-x-auto">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead className="text-xs sm:text-sm">Roll</TableHead>
                      <TableHead className="text-xs sm:text-sm">Enrollment</TableHead>
                      <TableHead className="text-xs sm:text-sm">Name</TableHead>
                      <TableHead className="text-xs sm:text-sm hidden md:table-cell">Email</TableHead>
                      <TableHead className="text-xs sm:text-sm hidden lg:table-cell">Phone</TableHead>
                      <TableHead className="text-xs sm:text-sm">Branch</TableHead>
                      <TableHead className="text-xs sm:text-sm">Year</TableHead>
                      <TableHead className="text-xs sm:text-sm hidden md:table-cell">Division</TableHead>
                      {canModify && <TableHead className="text-right text-xs sm:text-sm">Actions</TableHead>}
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {filteredStudents.map((student) => (
                      <TableRow key={student.id} className="table-row-hover">
                        <TableCell className="font-semibold text-xs sm:text-sm">{student.roll_number || '-'}</TableCell>
                        <TableCell className="font-medium text-xs sm:text-sm">{student.enrollment_no}</TableCell>
                        <TableCell className="text-xs sm:text-sm">{student.name}</TableCell>
                        <TableCell className="text-stone-500 text-xs sm:text-sm hidden md:table-cell">{student.email}</TableCell>
                        <TableCell className="text-xs sm:text-sm hidden lg:table-cell">{student.phone || <span className="text-stone-400">-</span>}</TableCell>
                        <TableCell className="text-xs sm:text-sm">{student.department}</TableCell>
                        <TableCell className="text-xs sm:text-sm">Y{student.year}</TableCell>
                        <TableCell className="text-xs sm:text-sm hidden md:table-cell">Div {student.division}</TableCell>
                        {canModify && (
                          <TableCell className="text-right">
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => openEdit(student)}
                              className="text-blue-600 hover:text-blue-700 hover:bg-blue-50 h-8 w-8 p-0"
                              data-testid={`edit-student-${student.id}`}
                            >
                              <Pencil className="h-4 w-4" />
                            </Button>
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => handleDelete(student.id)}
                              className="text-red-600 hover:text-red-700 hover:bg-red-50 h-8 w-8 p-0"
                              data-testid={`delete-student-${student.id}`}
                            >
                              <Trash2 className="h-4 w-4" />
                            </Button>
                          </TableCell>
                        )}
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>

              {/* Mobile Card View */}
              <div className="sm:hidden space-y-3 p-3">
                {filteredStudents.map((student) => (
                  <div key={student.id} className="bg-white rounded-lg border border-stone-200 p-3 space-y-2">
                    <div className="flex items-start justify-between">
                      <div>
                        <p className="font-medium text-sm text-stone-800">{student.name}</p>
                        <p className="text-xs text-stone-500">Roll {student.roll_number || '-'} • {student.enrollment_no}</p>
                      </div>
                      {canModify && (
                        <div className="flex">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => openEdit(student)}
                          className="text-blue-600 hover:text-blue-700 hover:bg-blue-50 h-8 w-8 p-0"
                          data-testid={`edit-student-mobile-${student.id}`}
                        >
                          <Pencil className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleDelete(student.id)}
                          className="text-red-600 hover:text-red-700 hover:bg-red-50 h-8 w-8 p-0"
                          data-testid={`delete-student-mobile-${student.id}`}
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                        </div>
                      )}
                    </div>
                    <div className="flex flex-wrap gap-2 text-xs">
                      <span className="bg-stone-100 px-2 py-0.5 rounded">{student.department}</span>
                      <span className="bg-stone-100 px-2 py-0.5 rounded">Year {student.year}</span>
                      <span className="bg-stone-100 px-2 py-0.5 rounded">Div {student.division}</span>
                    </div>
                    <p className="text-xs text-stone-500 truncate">{student.email}</p>
                    {student.phone && <p className="text-xs text-stone-500">{student.phone}</p>}
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="text-center py-12 text-stone-500">
              <GraduationCap className="h-12 w-12 mx-auto mb-3 opacity-50" />
              <p>No students found</p>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
