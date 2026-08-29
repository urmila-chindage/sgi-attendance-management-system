import React, { useState, useEffect, useRef } from 'react';
import { useAuth } from '../context/AuthContext';
import { userAPI, lecturerBulkAPI, hodStaffAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '../components/ui/select';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '../components/ui/table';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger,
} from '../components/ui/dialog';
import {
  Tabs, TabsContent, TabsList, TabsTrigger,
} from '../components/ui/tabs';
import { Alert, AlertDescription } from '../components/ui/alert';
import { BRANCHES } from '../lib/utils';
import { useDepartments } from '../hooks/useDepartments';
import {
  Users, Plus, Search, Trash2, Loader2, Upload, Download,
  FileSpreadsheet, CheckCircle, XCircle, AlertCircle,
  KeyRound, Edit, Copy, Save, UserPlus, UserMinus,
} from 'lucide-react';

export default function ManageLecturers() {
  const { user } = useAuth();
  const [lecturers, setLecturers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterBranch, setFilterBranch] = useState('');
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [activeTab, setActiveTab] = useState('single');

  // Bulk upload state
  const [uploadFile, setUploadFile] = useState(null);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const fileInputRef = useRef(null);

  // Edit & Reset state
  const [editingLecturer, setEditingLecturer] = useState(null);
  const [editFormData, setEditFormData] = useState({ name: '', email: '', phone: '', department: '' });
  const [isEditDialogOpen, setIsEditDialogOpen] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [resetResult, setResetResult] = useState(null);
  const [sharedDialogOpen, setSharedDialogOpen] = useState(false);
  const [sharedEmail, setSharedEmail] = useState('');
  const [isSharing, setIsSharing] = useState(false);

  const canModify = user?.role !== 'principal';

  const [formData, setFormData] = useState({
    name: '', email: '', password: '', department: '', phone: '',
  });

  useEffect(() => { fetchLecturers(); }, [filterBranch]);

  const fetchLecturers = async () => {
    try {
      const params = { role: 'lecturer' };
      if (filterBranch && filterBranch !== 'all') params.department = filterBranch;
      const response = await userAPI.getUsers(params);
      setLecturers(response.data);
    } catch { toast.error('Failed to fetch lecturers'); }
    finally { setLoading(false); }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);
    try {
      const response = await fetch(`${process.env.REACT_APP_BACKEND_URL}/api/auth/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...formData, role: 'lecturer' }),
      });
      if (!response.ok) {
        const data = await response.json();
        throw new Error(data.detail || 'Failed to add lecturer');
      }
      toast.success('Lecturer added successfully');
      setIsDialogOpen(false);
      setFormData({ name: '', email: '', password: '', department: '', phone: '' });
      fetchLecturers();
    } catch (error) { toast.error(error.message); }
    finally { setIsSubmitting(false); }
  };

  const handleDelete = async (lecturerId) => {
    if (!window.confirm('Are you sure you want to delete this lecturer?')) return;
    try {
      await userAPI.deleteUser(lecturerId);
      toast.success('Lecturer deleted successfully');
      fetchLecturers();
    } catch { toast.error('Failed to delete lecturer'); }
  };

  const handleAddShared = async (e) => {
    e.preventDefault();
    if (!sharedEmail.trim()) return;
    setIsSharing(true);
    try {
      const res = await hodStaffAPI.addSharedStaff(sharedEmail.trim());
      toast.success(res.data.message);
      setSharedDialogOpen(false);
      setSharedEmail('');
      fetchLecturers();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to add shared staff');
    } finally { setIsSharing(false); }
  };

  const handleRemoveShared = async (lecturer) => {
    if (!window.confirm(`Remove ${lecturer.name} from your department? Their account stays in ${lecturer.department}.`)) return;
    try {
      const res = await hodStaffAPI.removeSharedStaff(lecturer.id);
      toast.success(res.data.message);
      fetchLecturers();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to remove shared staff');
    }
  };

  // Bulk Upload Functions
  const handleDownloadTemplate = async () => {
    try {
      const blob = await lecturerBulkAPI.downloadTemplate();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'lecturer_upload_template.xlsx';
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
      toast.success('Template downloaded');
    } catch { toast.error('Failed to download template'); }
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
    if (!uploadFile) { toast.error('Please select a file first'); return; }
    setIsUploading(true);
    setUploadResult(null);
    try {
      const response = await lecturerBulkAPI.bulkUpload(uploadFile);
      setUploadResult(response.data);
      if (response.data.success_count > 0) {
        toast.success(`${response.data.success_count} lecturers created`);
        fetchLecturers();
      }
      if (response.data.failed_count > 0) toast.warning(`${response.data.failed_count} entries failed`);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Upload failed');
      setUploadResult({ success_count: 0, failed_count: 0, errors: [error.response?.data?.detail || 'Upload failed'] });
    } finally { setIsUploading(false); }
  };

  const resetUpload = () => {
    setUploadFile(null);
    setUploadResult(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const handleResetPassword = async (lecturerId) => {
    if (!window.confirm('Reset this lecturer\'s password?')) return;
    try {
      const res = await hodStaffAPI.resetStaffPassword(lecturerId);
      setResetResult(res.data);
      toast.success('Password reset successfully');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to reset password');
    }
  };

  const openEditDialog = (lecturer) => {
    setEditingLecturer(lecturer);
    setEditFormData({
      name: lecturer.name || '',
      email: lecturer.email || '',
      phone: lecturer.phone || '',
      department: lecturer.department || '',
    });
    setIsEditDialogOpen(true);
  };

  const handleEditSubmit = async (e) => {
    e.preventDefault();
    if (!editingLecturer) return;
    setIsSaving(true);
    try {
      await hodStaffAPI.updateStaff(editingLecturer.id, editFormData);
      toast.success('Lecturer details updated');
      setIsEditDialogOpen(false);
      setEditingLecturer(null);
      fetchLecturers();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to update');
    } finally { setIsSaving(false); }
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
    toast.success('Copied to clipboard');
  };

  const filteredLecturers = lecturers.filter(l =>
    l.name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    l.email?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const { departments: dynamicBranches } = useDepartments();

  const availableBranches = user?.role === 'hod'
    ? dynamicBranches.filter(b => b.value === user.department)
    : dynamicBranches;

  return (
    <div className="space-y-6 animate-fade-in" data-testid="manage-lecturers">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-heading text-2xl font-bold text-stone-800">Manage Lecturers</h1>
          <p className="text-stone-500">{canModify ? 'View and manage faculty members' : 'View faculty members (Read-only)'}</p>
        </div>
        {canModify && (
          <div className="flex flex-col sm:flex-row gap-2">
            {user?.role === 'hod' && (
              <Button
                variant="outline"
                className="border-purple-300 text-purple-700 hover:bg-purple-50"
                onClick={() => setSharedDialogOpen(true)}
                data-testid="add-shared-staff-btn"
              >
                <UserPlus className="h-4 w-4 mr-2" /> Add Shared Staff
              </Button>
            )}
            <Dialog open={isDialogOpen} onOpenChange={(open) => { setIsDialogOpen(open); if (!open) { resetUpload(); setActiveTab('single'); } }}>
            <DialogTrigger asChild>
              <Button className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="add-lecturer-btn">
                <Plus className="h-4 w-4 mr-2" /> Add Lecturers
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-lg">
              <DialogHeader>
                <DialogTitle className="font-heading">Add Lecturers</DialogTitle>
              </DialogHeader>
              <Tabs value={activeTab} onValueChange={setActiveTab}>
                <TabsList className="grid w-full grid-cols-2">
                  <TabsTrigger value="single" data-testid="tab-single-lecturer">
                    <Plus className="h-4 w-4 mr-2" /> Single
                  </TabsTrigger>
                  <TabsTrigger value="bulk" data-testid="tab-bulk-lecturer">
                    <Upload className="h-4 w-4 mr-2" /> Bulk Upload
                  </TabsTrigger>
                </TabsList>

                <TabsContent value="single" className="mt-4">
                  <form onSubmit={handleSubmit} className="space-y-4">
                    <div>
                      <Label>Full Name</Label>
                      <Input value={formData.name} onChange={(e) => setFormData({ ...formData, name: e.target.value })} required data-testid="lecturer-name-input" />
                    </div>
                    <div>
                      <Label>Email</Label>
                      <Input type="email" value={formData.email} onChange={(e) => setFormData({ ...formData, email: e.target.value })} required data-testid="lecturer-email-input" />
                    </div>
                    <div>
                      <Label>Password</Label>
                      <Input type="password" value={formData.password} onChange={(e) => setFormData({ ...formData, password: e.target.value })} required data-testid="lecturer-password-input" />
                    </div>
                    <div>
                      <Label>Department</Label>
                      <Select value={formData.department} onValueChange={(v) => setFormData({ ...formData, department: v })}>
                        <SelectTrigger data-testid="lecturer-department-select"><SelectValue placeholder="Select Department" /></SelectTrigger>
                        <SelectContent>
                          {availableBranches.map((b) => (
                            <SelectItem key={b.value} value={b.value}>{b.label}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    <div>
                      <Label>Phone</Label>
                      <Input value={formData.phone} onChange={(e) => setFormData({ ...formData, phone: e.target.value })} data-testid="lecturer-phone-input" />
                    </div>
                    <Button type="submit" className="w-full bg-[#A81818] hover:bg-[#8B1414]" disabled={isSubmitting} data-testid="submit-lecturer-btn">
                      {isSubmitting ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" />Adding...</> : 'Add Lecturer'}
                    </Button>
                  </form>
                </TabsContent>

                <TabsContent value="bulk" className="mt-4 space-y-4">
                  <Card className="border-dashed">
                    <CardContent className="pt-4">
                      <div className="flex items-start gap-4">
                        <div className="p-2 rounded-lg bg-blue-50">
                          <FileSpreadsheet className="h-6 w-6 text-blue-600" />
                        </div>
                        <div className="flex-1">
                          <h4 className="font-medium text-stone-800">Step 1: Download Template</h4>
                          <p className="text-sm text-stone-500 mt-1">Download the Excel template with instructions</p>
                          <Button variant="outline" size="sm" onClick={handleDownloadTemplate} className="mt-2" data-testid="download-lecturer-template-btn">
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
                          <p className="text-sm text-stone-500 mt-1">Fill in the template and upload</p>
                          <div className="mt-3">
                            <input type="file" ref={fileInputRef} onChange={handleFileSelect} accept=".xlsx,.xls" className="hidden" data-testid="lecturer-file-input" />
                            {!uploadFile ? (
                              <Button variant="outline" size="sm" onClick={() => fileInputRef.current?.click()} data-testid="select-lecturer-file-btn">
                                <Upload className="h-4 w-4 mr-2" /> Select Excel File
                              </Button>
                            ) : (
                              <div className="flex items-center gap-3">
                                <div className="flex items-center gap-2 px-3 py-2 bg-stone-100 rounded-lg">
                                  <FileSpreadsheet className="h-4 w-4 text-emerald-600" />
                                  <span className="text-sm font-medium">{uploadFile.name}</span>
                                </div>
                                <Button variant="ghost" size="sm" onClick={resetUpload}><XCircle className="h-4 w-4" /></Button>
                              </div>
                            )}
                          </div>
                        </div>
                      </div>
                    </CardContent>
                  </Card>

                  <Button onClick={handleBulkUpload} className="w-full bg-[#A81818] hover:bg-[#8B1414]" disabled={!uploadFile || isUploading} data-testid="upload-lecturers-btn">
                    {isUploading ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" />Uploading...</> : <><Upload className="mr-2 h-4 w-4" />Upload & Create Lecturers</>}
                  </Button>

                  {uploadResult && (
                    <div className="space-y-3">
                      {uploadResult.success_count > 0 && (
                        <Alert className="border-emerald-200 bg-emerald-50">
                          <CheckCircle className="h-4 w-4 text-emerald-600" />
                          <AlertDescription className="text-emerald-700">
                            <span className="font-semibold">{uploadResult.success_count}</span> lecturers created!
                          </AlertDescription>
                        </Alert>
                      )}
                      {uploadResult.errors && uploadResult.errors.length > 0 && (
                        <Alert className="border-red-200 bg-red-50">
                          <AlertCircle className="h-4 w-4 text-red-600" />
                          <AlertDescription className="text-red-700">
                            <span className="font-semibold">{uploadResult.failed_count}</span> entries failed:
                            <ul className="mt-2 text-sm list-disc list-inside max-h-32 overflow-y-auto">
                              {uploadResult.errors.map((err, i) => <li key={i}>{err}</li>)}
                            </ul>
                          </AlertDescription>
                        </Alert>
                      )}
                    </div>
                  )}
                  <p className="text-xs text-stone-500 text-center">
                    Default password for all uploaded lecturers: <code className="bg-stone-100 px-1 rounded">lecturer123</code>
                  </p>
                </TabsContent>
              </Tabs>
            </DialogContent>
          </Dialog>
          </div>
        )}
      </div>

      {/* Add Shared Staff Dialog */}
      <Dialog open={sharedDialogOpen} onOpenChange={setSharedDialogOpen}>
        <DialogContent className="max-w-md" data-testid="shared-staff-dialog">
          <DialogHeader>
            <DialogTitle className="font-heading flex items-center gap-2">
              <UserPlus className="h-5 w-5 text-purple-600" /> Add Shared Staff
            </DialogTitle>
          </DialogHeader>
          <form onSubmit={handleAddShared} className="space-y-4">
            <p className="text-sm text-stone-500">
              Link a lecturer from another department so they can be assigned to your department's timetable slots. Their account must already exist.
            </p>
            <div>
              <Label>Lecturer's Email</Label>
              <Input
                type="email"
                value={sharedEmail}
                onChange={(e) => setSharedEmail(e.target.value)}
                placeholder="lecturer@sginstitute.in"
                required
                data-testid="shared-staff-email-input"
              />
            </div>
            <div className="flex gap-3">
              <Button type="button" variant="outline" className="flex-1" onClick={() => setSharedDialogOpen(false)}>Cancel</Button>
              <Button type="submit" className="flex-1 bg-purple-600 hover:bg-purple-700" disabled={isSharing} data-testid="shared-staff-submit-btn">
                {isSharing ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" />Linking...</> : 'Link to My Department'}
              </Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>

      {/* Filters */}
      <Card>
        <CardContent className="p-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-stone-400" />
              <Input placeholder="Search by name or email..." value={searchTerm} onChange={(e) => setSearchTerm(e.target.value)} className="pl-10" data-testid="search-lecturers-input" />
            </div>
            <Select value={filterBranch} onValueChange={setFilterBranch}>
              <SelectTrigger data-testid="filter-department-select"><SelectValue placeholder="All Departments" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Departments</SelectItem>
                {availableBranches.map((b) => (
                  <SelectItem key={b.value} value={b.value}>{b.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* Reset Password Result Banner */}
      {resetResult && (
        <Alert className="border-amber-200 bg-amber-50">
          <KeyRound className="h-4 w-4 text-amber-600" />
          <AlertDescription className="text-amber-700">
            Password reset for <strong>{resetResult.name}</strong> ({resetResult.email}). New password:{' '}
            <code className="bg-amber-100 px-2 py-0.5 rounded font-mono">{resetResult.new_password}</code>
            <Button variant="ghost" size="sm" onClick={() => copyToClipboard(resetResult.new_password)} className="ml-2 h-7">
              <Copy className="h-3 w-3 mr-1" /> Copy
            </Button>
            <Button variant="ghost" size="sm" onClick={() => setResetResult(null)} className="ml-1 h-7 text-stone-400">Dismiss</Button>
          </AlertDescription>
        </Alert>
      )}

      {/* Edit Lecturer Dialog */}
      <Dialog open={isEditDialogOpen} onOpenChange={setIsEditDialogOpen}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle className="font-heading">Edit Lecturer Details</DialogTitle>
          </DialogHeader>
          <form onSubmit={handleEditSubmit} className="space-y-4">
            <div>
              <Label>Full Name</Label>
              <Input value={editFormData.name} onChange={(e) => setEditFormData({ ...editFormData, name: e.target.value })} required data-testid="edit-lecturer-name" />
            </div>
            <div>
              <Label>Email</Label>
              <Input type="email" value={editFormData.email} onChange={(e) => setEditFormData({ ...editFormData, email: e.target.value })} required data-testid="edit-lecturer-email" />
            </div>
            <div>
              <Label>Department</Label>
              <Select value={editFormData.department} onValueChange={(v) => setEditFormData({ ...editFormData, department: v })}>
                <SelectTrigger data-testid="edit-lecturer-department"><SelectValue placeholder="Select Department" /></SelectTrigger>
                <SelectContent>
                  {dynamicBranches.map((b) => (
                    <SelectItem key={b.value} value={b.value}>{b.label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label>Phone</Label>
              <Input value={editFormData.phone} onChange={(e) => setEditFormData({ ...editFormData, phone: e.target.value })} data-testid="edit-lecturer-phone" />
            </div>
            <div className="flex gap-3">
              <Button type="button" variant="outline" className="flex-1" onClick={() => setIsEditDialogOpen(false)}>Cancel</Button>
              <Button type="submit" className="flex-1 bg-[#A81818] hover:bg-[#8B1414]" disabled={isSaving} data-testid="save-edit-btn">
                {isSaving ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" />Saving...</> : <><Save className="mr-2 h-4 w-4" />Save Changes</>}
              </Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>

      {/* Lecturers Table */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Users className="h-5 w-5 text-[#A81818]" />
            Lecturers ({filteredLecturers.length})
          </CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="flex items-center justify-center py-12"><div className="spinner"></div></div>
          ) : filteredLecturers.length > 0 ? (
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Name</TableHead>
                    <TableHead>Email</TableHead>
                    <TableHead>Department(s)</TableHead>
                    <TableHead>Phone</TableHead>
                    <TableHead>Last Login</TableHead>
                    {canModify && <TableHead className="text-right">Actions</TableHead>}
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {filteredLecturers.map((l) => (
                    <TableRow key={l.id} className="table-row-hover">
                      <TableCell className="font-medium">{l.name}</TableCell>
                      <TableCell className="text-stone-500">{l.email}</TableCell>
                      <TableCell>
                        <div className="flex flex-wrap gap-1">
                          <span className="px-1.5 py-0.5 bg-stone-100 rounded text-xs font-medium">{l.department}</span>
                          {l.additional_departments?.map((dept) => (
                            <span key={dept} className="px-1.5 py-0.5 bg-purple-100 text-purple-700 rounded text-xs font-medium">{dept}</span>
                          ))}
                          {user?.role === 'hod' && l.department !== user.department && (
                            <span className="px-1.5 py-0.5 bg-purple-600 text-white rounded text-xs font-medium" data-testid={`shared-badge-${l.id}`}>Shared</span>
                          )}
                        </div>
                      </TableCell>
                      <TableCell>{l.phone || '-'}</TableCell>
                      <TableCell data-testid={`last-login-${l.id}`}>
                        {l.last_login_at ? (
                          <span className="text-xs text-stone-600">{new Date(l.last_login_at).toLocaleString('en-IN', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })}</span>
                        ) : (
                          <span className="px-1.5 py-0.5 bg-red-100 text-red-600 rounded text-xs font-medium">Never</span>
                        )}
                      </TableCell>
                      {canModify && (
                        <TableCell className="text-right">
                          <div className="flex justify-end gap-1">
                            <Button variant="ghost" size="sm" onClick={() => openEditDialog(l)} title="Edit Details" data-testid={`edit-lecturer-${l.id}`}>
                              <Edit className="h-4 w-4 text-blue-600" />
                            </Button>
                            <Button variant="ghost" size="sm" onClick={() => handleResetPassword(l.id)} title="Reset Password" data-testid={`reset-pw-lecturer-${l.id}`}>
                              <KeyRound className="h-4 w-4 text-amber-600" />
                            </Button>
                            {user?.role === 'hod' && l.department !== user.department ? (
                              <Button variant="ghost" size="sm" onClick={() => handleRemoveShared(l)} className="text-purple-600 hover:text-purple-700 hover:bg-purple-50" data-testid={`unlink-lecturer-${l.id}`} title="Remove from my department">
                                <UserMinus className="h-4 w-4" />
                              </Button>
                            ) : (
                              <Button variant="ghost" size="sm" onClick={() => handleDelete(l.id)} className="text-red-600 hover:text-red-700 hover:bg-red-50" data-testid={`delete-lecturer-${l.id}`} title="Delete">
                                <Trash2 className="h-4 w-4" />
                              </Button>
                            )}
                          </div>
                        </TableCell>
                      )}
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          ) : (
            <div className="text-center py-12 text-stone-500">
              <Users className="h-12 w-12 mx-auto mb-3 opacity-50" />
              <p>No lecturers found</p>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
