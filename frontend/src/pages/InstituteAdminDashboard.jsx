import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { instituteAdminAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Badge } from '../components/ui/badge';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '../components/ui/dialog';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '../components/ui/table';
import {
  Loader2, Plus, Edit3, Trash2, Building2, Users, Calendar, Save, UserPlus,
} from 'lucide-react';
import StaffAccountability from '../components/StaffAccountability';

export default function InstituteAdminDashboard() {
  const { user } = useAuth();
  const [departments, setDepartments] = useState([]);
  const [hods, setHods] = useState([]);
  const [loading, setLoading] = useState(true);

  // Department form
  const [showDeptDialog, setShowDeptDialog] = useState(false);
  const [editingDept, setEditingDept] = useState(null);
  const [deptName, setDeptName] = useState('');
  const [deptSaving, setDeptSaving] = useState(false);

  // HOD form
  const [showHodDialog, setShowHodDialog] = useState(false);
  const [editingHod, setEditingHod] = useState(null);
  const [hodForm, setHodForm] = useState({ name: '', email: '', password: '', department: '', phone: '' });
  const [hodSaving, setHodSaving] = useState(false);

  const fetchData = useCallback(async () => {
    try {
      const [dRes, hRes] = await Promise.all([instituteAdminAPI.getDepartments(), instituteAdminAPI.getHods()]);
      setDepartments(dRes.data);
      setHods(hRes.data);
    } catch { toast.error('Failed to load data'); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  // Department handlers
  const handleSaveDept = async () => {
    if (!deptName.trim()) { toast.error('Name required'); return; }
    setDeptSaving(true);
    try {
      if (editingDept) {
        await instituteAdminAPI.updateDepartment(editingDept.id, { name: deptName });
        toast.success('Department updated');
      } else {
        await instituteAdminAPI.createDepartment({ name: deptName });
        toast.success('Department created');
      }
      setShowDeptDialog(false);
      fetchData();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
    finally { setDeptSaving(false); }
  };

  const handleDeleteDept = async (d) => {
    if (!window.confirm(`Delete "${d.name}"?`)) return;
    try { await instituteAdminAPI.deleteDepartment(d.id); toast.success('Deleted'); fetchData(); }
    catch (e) { toast.error('Failed'); }
  };

  // HOD handlers
  const handleCreateHod = async () => {
    if (!hodForm.name || !hodForm.email || !hodForm.department) {
      toast.error('Name, email and department required'); return;
    }
    if (!editingHod && !hodForm.password) { toast.error('Password required for new HOD'); return; }
    setHodSaving(true);
    try {
      if (editingHod) {
        const updateData = { name: hodForm.name, email: hodForm.email, department: hodForm.department, phone: hodForm.phone };
        if (hodForm.password) updateData.password = hodForm.password;
        await instituteAdminAPI.updateHod(editingHod.id, updateData);
        toast.success('HOD updated');
      } else {
        const res = await instituteAdminAPI.createHod(hodForm);
        toast.success(res.data.message);
      }
      setShowHodDialog(false);
      setEditingHod(null);
      fetchData();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
    finally { setHodSaving(false); }
  };

  const handleDeleteHod = async (h) => {
    if (!window.confirm(`Delete HOD "${h.name}"? This cannot be undone.`)) return;
    try { await instituteAdminAPI.deleteHod(h.id); toast.success('HOD deleted'); fetchData(); }
    catch (e) { toast.error('Failed'); }
  };

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="h-8 w-8 animate-spin text-[#A81818]" /></div>;

  return (
    <div className="space-y-6 animate-fade-in" data-testid="institute-admin-dashboard">
      {/* Welcome */}
      <div className="bg-gradient-to-r from-[#A81818] to-[#7a1010] rounded-xl p-5 sm:p-6 text-white">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <h1 className="font-heading text-xl sm:text-2xl font-bold">Institute Admin</h1>
            <p className="text-white/70 text-sm mt-0.5">{user?.vertical_name || 'Institute'} &middot; Manage departments and HODs</p>
          </div>
          <div className="flex items-center gap-2 bg-white/10 rounded-lg px-3 py-1.5 text-xs sm:text-sm w-fit">
            <Calendar className="h-4 w-4" />
            {new Date().toLocaleDateString('en-IN', { weekday: 'short', day: '2-digit', month: 'short', year: 'numeric' })}
          </div>
        </div>
      </div>

      {/* Stat Cards */}
      <div className="grid grid-cols-2 gap-4">
        <Card>
          <CardContent className="p-4 flex items-center gap-4">
            <div className="p-3 rounded-xl bg-blue-50"><Building2 className="h-6 w-6 text-blue-600" /></div>
            <div><p className="text-xs text-stone-500">Departments</p><p className="text-2xl font-bold text-stone-800">{departments.length}</p></div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4 flex items-center gap-4">
            <div className="p-3 rounded-xl bg-emerald-50"><Users className="h-6 w-6 text-emerald-600" /></div>
            <div><p className="text-xs text-stone-500">HODs</p><p className="text-2xl font-bold text-stone-800">{hods.length}</p></div>
          </CardContent>
        </Card>
      </div>

      {/* Staff Accountability — dept & class wise */}
      <StaffAccountability />

      {/* Departments */}
      <Card data-testid="departments-card">
        <CardHeader className="p-4 pb-2 flex flex-row items-center justify-between">
          <CardTitle className="text-base flex items-center gap-2"><Building2 className="h-4 w-4 text-[#A81818]" /> Departments</CardTitle>
          <Button onClick={() => { setEditingDept(null); setDeptName(''); setShowDeptDialog(true); }} size="sm" className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="add-dept-btn">
            <Plus className="h-4 w-4 mr-1" /> Add Department
          </Button>
        </CardHeader>
        <CardContent className="p-4 pt-2">
          {departments.length > 0 ? (
            <Table>
              <TableHeader>
                <TableRow className="bg-stone-50">
                  <TableHead className="text-xs">#</TableHead>
                  <TableHead className="text-xs">Department Name</TableHead>
                  <TableHead className="text-xs text-center">HOD</TableHead>
                  <TableHead className="text-xs text-center">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {departments.map((d, i) => {
                  const deptHod = hods.find(h => h.department === d.name);
                  return (
                    <TableRow key={d.id}>
                      <TableCell className="text-sm">{i + 1}</TableCell>
                      <TableCell className="text-sm font-medium">{d.name}</TableCell>
                      <TableCell className="text-center">
                        {deptHod ? <Badge className="bg-emerald-50 text-emerald-700 text-xs">{deptHod.name}</Badge> : <span className="text-xs text-stone-400">Not assigned</span>}
                      </TableCell>
                      <TableCell className="text-center">
                        <div className="flex gap-1 justify-center">
                          <Button variant="ghost" size="sm" onClick={() => { setEditingDept(d); setDeptName(d.name); setShowDeptDialog(true); }}>
                            <Edit3 className="h-3.5 w-3.5" />
                          </Button>
                          <Button variant="ghost" size="sm" className="text-red-500" onClick={() => handleDeleteDept(d)}>
                            <Trash2 className="h-3.5 w-3.5" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          ) : (
            <div className="text-center py-8 text-stone-400">
              <Building2 className="h-12 w-12 mx-auto mb-2 opacity-30" />
              <p>No departments yet. Create your first department.</p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* HODs */}
      <Card data-testid="hods-card">
        <CardHeader className="p-4 pb-2 flex flex-row items-center justify-between">
          <CardTitle className="text-base flex items-center gap-2"><Users className="h-4 w-4 text-[#A81818]" /> HODs</CardTitle>
          <Button onClick={() => { setEditingHod(null); setHodForm({ name: '', email: '', password: '', department: '', phone: '' }); setShowHodDialog(true); }} size="sm" className="bg-[#A81818] hover:bg-[#8B1414]" disabled={departments.length === 0} data-testid="add-hod-btn">
            <UserPlus className="h-4 w-4 mr-1" /> Add HOD
          </Button>
        </CardHeader>
        <CardContent className="p-4 pt-2">
          {hods.length > 0 ? (
            <Table>
              <TableHeader>
                <TableRow className="bg-stone-50">
                  <TableHead className="text-xs">Name</TableHead>
                  <TableHead className="text-xs">Email</TableHead>
                  <TableHead className="text-xs">Department</TableHead>
                  <TableHead className="text-xs">Phone</TableHead>
                  <TableHead className="text-xs text-center">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {hods.map((h) => (
                  <TableRow key={h.id}>
                    <TableCell className="text-sm font-medium">{h.name}</TableCell>
                    <TableCell className="text-sm">{h.email}</TableCell>
                    <TableCell><Badge variant="outline" className="text-xs">{h.department}</Badge></TableCell>
                    <TableCell className="text-sm text-stone-500">{h.phone || '-'}</TableCell>
                    <TableCell className="text-center">
                      <div className="flex gap-1 justify-center">
                        <Button variant="ghost" size="sm" onClick={() => { setEditingHod(h); setHodForm({ name: h.name, email: h.email, password: '', department: h.department, phone: h.phone || '' }); setShowHodDialog(true); }} data-testid={`edit-hod-${h.id}`}>
                          <Edit3 className="h-3.5 w-3.5" />
                        </Button>
                        <Button variant="ghost" size="sm" className="text-red-500 hover:text-red-700" onClick={() => handleDeleteHod(h)} data-testid={`delete-hod-${h.id}`}>
                          <Trash2 className="h-3.5 w-3.5" />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          ) : (
            <div className="text-center py-8 text-stone-400">
              <Users className="h-12 w-12 mx-auto mb-2 opacity-30" />
              <p>{departments.length === 0 ? 'Create departments first, then add HODs' : 'No HODs created yet'}</p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Department Dialog */}
      <Dialog open={showDeptDialog} onOpenChange={setShowDeptDialog}>
        <DialogContent>
          <DialogHeader><DialogTitle>{editingDept ? 'Edit Department' : 'Add Department'}</DialogTitle></DialogHeader>
          <div className="py-2">
            <Label>Department Name *</Label>
            <Input value={deptName} onChange={(e) => setDeptName(e.target.value)} placeholder="e.g. Computer Engineering" data-testid="dept-name-input" />
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowDeptDialog(false)}>Cancel</Button>
            <Button onClick={handleSaveDept} disabled={deptSaving} className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="save-dept-btn">
              {deptSaving ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Save className="h-4 w-4 mr-2" />}
              {editingDept ? 'Update' : 'Create'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* HOD Dialog */}
      <Dialog open={showHodDialog} onOpenChange={setShowHodDialog}>
        <DialogContent>
          <DialogHeader><DialogTitle>{editingHod ? 'Edit HOD' : 'Create HOD'}</DialogTitle></DialogHeader>
          <div className="space-y-4 py-2">
            <div><Label>Name *</Label><Input value={hodForm.name} onChange={(e) => setHodForm(p => ({ ...p, name: e.target.value }))} placeholder="Full name" data-testid="hod-name-input" /></div>
            <div><Label>Email *</Label><Input type="email" value={hodForm.email} onChange={(e) => setHodForm(p => ({ ...p, email: e.target.value }))} placeholder="hod@institute.in" data-testid="hod-email-input" /></div>
            <div><Label>{editingHod ? 'New Password (leave blank to keep)' : 'Password *'}</Label><Input value={hodForm.password} onChange={(e) => setHodForm(p => ({ ...p, password: e.target.value }))} placeholder={editingHod ? 'Leave blank to keep current' : 'Set password'} data-testid="hod-password-input" /></div>
            <div>
              <Label>Department *</Label>
              <select className="w-full border rounded-md px-3 py-2 text-sm" value={hodForm.department} onChange={(e) => setHodForm(p => ({ ...p, department: e.target.value }))} data-testid="hod-dept-select">
                <option value="">Select Department</option>
                {departments.map(d => <option key={d.id} value={d.name}>{d.name}</option>)}
              </select>
            </div>
            <div><Label>Phone</Label><Input value={hodForm.phone} onChange={(e) => setHodForm(p => ({ ...p, phone: e.target.value }))} placeholder="Phone" data-testid="hod-phone-input" /></div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowHodDialog(false)}>Cancel</Button>
            <Button onClick={handleCreateHod} disabled={hodSaving} className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="save-hod-btn">
              {hodSaving ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <UserPlus className="h-4 w-4 mr-2" />}
              {editingHod ? 'Update HOD' : 'Create HOD'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
