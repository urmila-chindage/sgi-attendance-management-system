import React, { useState, useEffect, useCallback } from 'react';
import { verticalsAPI, academicConfigAPI, instituteAdminAPI, executiveAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Badge } from '../components/ui/badge';
import { Switch } from '../components/ui/switch';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '../components/ui/dialog';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '../components/ui/table';
import {
  Loader2, Plus, Edit3, Trash2, Building2, Calendar, Save, GraduationCap, BookOpen, Wrench, UserPlus, Shield, Database, AlertTriangle,
} from 'lucide-react';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '../components/ui/select';

export default function InstituteSettingsPage() {
  const [verticals, setVerticals] = useState([]);
  const [academicConfig, setAcademicConfig] = useState({});
  const [loading, setLoading] = useState(true);
  const [showDialog, setShowDialog] = useState(false);
  const [editingVertical, setEditingVertical] = useState(null);
  const [form, setForm] = useState({ name: '', short_name: '', description: '' });
  const [saving, setSaving] = useState(false);

  // Academic year form
  const [acForm, setAcForm] = useState({ academic_year_start: '', academic_year_end: '', academic_year_label: '' });
  const [acSaving, setAcSaving] = useState(false);

  // Institute Admins
  const [admins, setAdmins] = useState([]);
  const [showAdminDialog, setShowAdminDialog] = useState(false);
  const [editingAdmin, setEditingAdmin] = useState(null);
  const [adminForm, setAdminForm] = useState({ name: '', email: '', password: '', vertical_id: '', phone: '' });
  const [adminSaving, setAdminSaving] = useState(false);

  // Database Cleanup
  const [orphanedData, setOrphanedData] = useState(null);
  const [scanLoading, setScanLoading] = useState(false);
  const [cleanupLoading, setCleanupLoading] = useState(false);
  const [orphanDetails, setOrphanDetails] = useState(null);
  const [detailsLoading, setDetailsLoading] = useState(false);
  const [relinkTargets, setRelinkTargets] = useState({});
  const [relinking, setRelinking] = useState('');

  const scanOrphanedData = async () => {
    setScanLoading(true);
    try {
      const res = await executiveAPI.getOrphanedData();
      setOrphanedData(res.data);
      setOrphanDetails(null);
    } catch { toast.error('Failed to scan'); }
    finally { setScanLoading(false); }
  };

  const loadOrphanDetails = async () => {
    setDetailsLoading(true);
    try {
      const res = await executiveAPI.getOrphanedDataDetails();
      setOrphanDetails(res.data);
    } catch { toast.error('Failed to load details'); }
    finally { setDetailsLoading(false); }
  };

  const relinkDepartment = async (department) => {
    const verticalId = relinkTargets[department];
    if (!verticalId) { toast.error('Select an institute to re-link this department to'); return; }
    const vName = verticals.find(v => v.id === verticalId)?.name || '';
    if (!window.confirm(`Re-link ALL orphaned "${department}" data to "${vName}"?\n\nThis is SAFE — nothing is deleted. The data will be tagged to that institute and become visible again.`)) return;
    setRelinking(department);
    try {
      const res = await executiveAPI.relinkOrphanedData({ department, vertical_id: verticalId });
      toast.success(res.data.message);
      await loadOrphanDetails();
      const scanRes = await executiveAPI.getOrphanedData();
      setOrphanedData(scanRes.data);
    } catch (e) { toast.error(e.response?.data?.detail || 'Re-link failed'); }
    finally { setRelinking(''); }
  };

  const cleanupOrphaned = async () => {
    const typed = window.prompt(
      `⚠️ DANGER: This permanently deletes ALL ${orphanedData?.total_orphaned_records || ''} orphaned records.\n\nIf any of this data belongs to an institute you are still using (check "View Details" first, and use "Re-link" to rescue it), it will be LOST FOREVER.\n\nType DELETE_ORPHANED to confirm:`
    );
    if (typed !== 'DELETE_ORPHANED') return;
    setCleanupLoading(true);
    try {
      const res = await executiveAPI.cleanupOrphanedData({ confirm: 'DELETE_ORPHANED' });
      toast.success(`Cleaned up ${res.data.total_deleted} orphaned records`);
      setOrphanedData(null);
      setOrphanDetails(null);
      scanOrphanedData();
    } catch (e) { toast.error(e.response?.data?.detail || 'Cleanup failed'); }
    finally { setCleanupLoading(false); }
  };

  const fetchData = useCallback(async () => {
    try {
      const [vRes, aRes, admRes] = await Promise.all([verticalsAPI.getAll(), academicConfigAPI.get(), instituteAdminAPI.getAdmins()]);
      setVerticals(vRes.data);
      setAcademicConfig(aRes.data);
      setAdmins(admRes.data);
      if (aRes.data.is_configured) {
        setAcForm({
          academic_year_start: aRes.data.academic_year_start || '',
          academic_year_end: aRes.data.academic_year_end || '',
          academic_year_label: aRes.data.academic_year_label || '',
        });
      }
    } catch { toast.error('Failed to load settings'); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  const handleSaveAcademic = async () => {
    if (!acForm.academic_year_start || !acForm.academic_year_end) {
      toast.error('Both start and end dates are required');
      return;
    }
    setAcSaving(true);
    try {
      await academicConfigAPI.update(acForm);
      toast.success('Academic year updated');
      fetchData();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
    finally { setAcSaving(false); }
  };

  const openCreate = () => {
    setEditingVertical(null);
    setForm({ name: '', short_name: '', description: '' });
    setShowDialog(true);
  };

  const openEdit = (v) => {
    setEditingVertical(v);
    setForm({ name: v.name, short_name: v.short_name, description: v.description || '' });
    setShowDialog(true);
  };

  const handleSaveVertical = async () => {
    if (!form.name.trim()) { toast.error('Name is required'); return; }
    setSaving(true);
    try {
      if (editingVertical) {
        await verticalsAPI.update(editingVertical.id, form);
        toast.success('Vertical updated');
      } else {
        await verticalsAPI.create(form);
        toast.success('Vertical created');
      }
      setShowDialog(false);
      fetchData();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
    finally { setSaving(false); }
  };

  const handleToggleActive = async (v) => {
    try {
      await verticalsAPI.update(v.id, { is_active: !v.is_active });
      toast.success(`${v.name} ${v.is_active ? 'deactivated' : 'activated'}`);
      fetchData();
    } catch (e) { toast.error('Failed'); }
  };

  const handleDelete = async (v) => {
    if (!window.confirm(`Delete "${v.name}"? This cannot be undone.`)) return;
    try {
      await verticalsAPI.delete(v.id);
      toast.success('Vertical deleted');
      fetchData();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
  };

  const handleCreateAdmin = async () => {
    if (!adminForm.name || !adminForm.email || !adminForm.vertical_id) {
      toast.error('Name, email and vertical are required'); return;
    }
    if (!editingAdmin && !adminForm.password) { toast.error('Password required for new admin'); return; }
    setAdminSaving(true);
    try {
      if (editingAdmin) {
        const updateData = { name: adminForm.name, email: adminForm.email, vertical_id: adminForm.vertical_id, phone: adminForm.phone };
        if (adminForm.password) updateData.password = adminForm.password;
        await instituteAdminAPI.updateAdmin(editingAdmin.id, updateData);
        toast.success('Institute Admin updated');
      } else {
        const res = await instituteAdminAPI.createAdmin(adminForm);
        toast.success(res.data.message);
      }
      setShowAdminDialog(false);
      setEditingAdmin(null);
      fetchData();
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed'); }
    finally { setAdminSaving(false); }
  };

  const handleDeleteAdmin = async (a) => {
    if (!window.confirm(`Delete Institute Admin "${a.name}"?`)) return;
    try {
      await instituteAdminAPI.deleteAdmin(a.id);
      toast.success('Deleted');
      fetchData();
    } catch (e) { toast.error('Failed'); }
  };

  const ICON_MAP = { 'Engineering College': GraduationCap, 'Diploma College': BookOpen, 'ITI College': Wrench };

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="h-8 w-8 animate-spin text-[#A81818]" /></div>;

  return (
    <div className="space-y-6 animate-fade-in" data-testid="institute-settings-page">
      <h1 className="font-heading text-2xl font-bold text-stone-800">Institute Settings</h1>

      {/* Academic Year Config */}
      <Card data-testid="academic-year-card">
        <CardHeader className="p-4 pb-2">
          <CardTitle className="text-base flex items-center gap-2">
            <Calendar className="h-4 w-4 text-[#A81818]" /> Academic Year Configuration
          </CardTitle>
        </CardHeader>
        <CardContent className="p-4 pt-2">
          <div className="grid gap-4 sm:grid-cols-4 items-end">
            <div>
              <Label className="text-xs">Start Date</Label>
              <Input
                type="date"
                value={acForm.academic_year_start}
                onChange={(e) => setAcForm(p => ({ ...p, academic_year_start: e.target.value }))}
                data-testid="ac-start-date"
              />
            </div>
            <div>
              <Label className="text-xs">End Date</Label>
              <Input
                type="date"
                value={acForm.academic_year_end}
                onChange={(e) => setAcForm(p => ({ ...p, academic_year_end: e.target.value }))}
                data-testid="ac-end-date"
              />
            </div>
            <div>
              <Label className="text-xs">Label (e.g. 2025-26)</Label>
              <Input
                value={acForm.academic_year_label}
                onChange={(e) => setAcForm(p => ({ ...p, academic_year_label: e.target.value }))}
                placeholder="2025-26"
                data-testid="ac-label"
              />
            </div>
            <Button onClick={handleSaveAcademic} disabled={acSaving} className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="save-academic-btn">
              {acSaving ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Save className="h-4 w-4 mr-2" />}
              Save
            </Button>
          </div>
          {academicConfig.is_configured && (
            <p className="text-xs text-stone-500 mt-2">
              Current: <strong>{academicConfig.academic_year_label}</strong> ({academicConfig.academic_year_start} to {academicConfig.academic_year_end})
            </p>
          )}
        </CardContent>
      </Card>

      {/* Verticals Management */}
      <Card data-testid="verticals-card">
        <CardHeader className="p-4 pb-2 flex flex-row items-center justify-between">
          <CardTitle className="text-base flex items-center gap-2">
            <Building2 className="h-4 w-4 text-[#A81818]" /> Institute Verticals
          </CardTitle>
          <Button onClick={openCreate} size="sm" className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="add-vertical-btn">
            <Plus className="h-4 w-4 mr-1" /> Add Vertical
          </Button>
        </CardHeader>
        <CardContent className="p-4 pt-2">
          {verticals.length > 0 ? (
            <Table>
              <TableHeader>
                <TableRow className="bg-stone-50">
                  <TableHead className="text-xs">#</TableHead>
                  <TableHead className="text-xs">Name</TableHead>
                  <TableHead className="text-xs">Short Name</TableHead>
                  <TableHead className="text-xs">Description</TableHead>
                  <TableHead className="text-xs text-center">Active</TableHead>
                  <TableHead className="text-xs text-center">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {verticals.map((v, i) => {
                  const Icon = ICON_MAP[v.name] || Building2;
                  return (
                    <TableRow key={v.id} data-testid={`vertical-row-${v.id}`}>
                      <TableCell className="text-sm">{i + 1}</TableCell>
                      <TableCell className="text-sm font-medium">
                        <div className="flex items-center gap-2">
                          <Icon className="h-4 w-4 text-[#A81818]" />
                          {v.name}
                        </div>
                      </TableCell>
                      <TableCell><Badge variant="outline" className="text-xs">{v.short_name}</Badge></TableCell>
                      <TableCell className="text-sm text-stone-500 max-w-xs truncate">{v.description || '-'}</TableCell>
                      <TableCell className="text-center">
                        <Switch
                          checked={v.is_active}
                          onCheckedChange={() => handleToggleActive(v)}
                          data-testid={`toggle-active-${v.id}`}
                        />
                      </TableCell>
                      <TableCell className="text-center">
                        <div className="flex gap-1 justify-center">
                          <Button variant="ghost" size="sm" onClick={() => openEdit(v)} data-testid={`edit-vertical-${v.id}`}>
                            <Edit3 className="h-3.5 w-3.5" />
                          </Button>
                          <Button variant="ghost" size="sm" className="text-red-500 hover:text-red-700" onClick={() => handleDelete(v)} data-testid={`delete-vertical-${v.id}`}>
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
              <p>No verticals created yet. Add your first institute vertical.</p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Create/Edit Vertical Dialog */}
      <Dialog open={showDialog} onOpenChange={setShowDialog}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{editingVertical ? 'Edit Vertical' : 'Add New Vertical'}</DialogTitle>
          </DialogHeader>
          <div className="space-y-4 py-2">
            <div>
              <Label>Name *</Label>
              <Input value={form.name} onChange={(e) => setForm(p => ({ ...p, name: e.target.value }))} placeholder="e.g. Engineering College" data-testid="vertical-name-input" />
            </div>
            <div>
              <Label>Short Name</Label>
              <Input value={form.short_name} onChange={(e) => setForm(p => ({ ...p, short_name: e.target.value }))} placeholder="e.g. ENG" data-testid="vertical-short-name-input" />
            </div>
            <div>
              <Label>Description</Label>
              <Input value={form.description} onChange={(e) => setForm(p => ({ ...p, description: e.target.value }))} placeholder="Brief description" data-testid="vertical-desc-input" />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowDialog(false)}>Cancel</Button>
            <Button onClick={handleSaveVertical} disabled={saving} className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="save-vertical-btn">
              {saving ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Save className="h-4 w-4 mr-2" />}
              {editingVertical ? 'Update' : 'Create'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Institute Admins */}
      <Card data-testid="institute-admins-card">
        <CardHeader className="p-4 pb-2 flex flex-row items-center justify-between">
          <CardTitle className="text-base flex items-center gap-2">
            <Shield className="h-4 w-4 text-[#A81818]" /> Institute Admins
          </CardTitle>
          <Button onClick={() => { setEditingAdmin(null); setAdminForm({ name: '', email: '', password: '', vertical_id: '', phone: '' }); setShowAdminDialog(true); }} size="sm" className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="add-admin-btn">
            <UserPlus className="h-4 w-4 mr-1" /> Add Admin
          </Button>
        </CardHeader>
        <CardContent className="p-4 pt-2">
          {admins.length > 0 ? (
            <Table>
              <TableHeader>
                <TableRow className="bg-stone-50">
                  <TableHead className="text-xs">Name</TableHead>
                  <TableHead className="text-xs">Email</TableHead>
                  <TableHead className="text-xs">Assigned Vertical</TableHead>
                  <TableHead className="text-xs">Phone</TableHead>
                  <TableHead className="text-xs text-center">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {admins.map((a) => (
                  <TableRow key={a.id} data-testid={`admin-row-${a.id}`}>
                    <TableCell className="text-sm font-medium">{a.name}</TableCell>
                    <TableCell className="text-sm">{a.email}</TableCell>
                    <TableCell><Badge className="bg-red-50 text-[#A81818] text-xs">{a.vertical_name}</Badge></TableCell>
                    <TableCell className="text-sm text-stone-500">{a.phone || '-'}</TableCell>
                    <TableCell className="text-center">
                      <div className="flex gap-1 justify-center">
                        <Button variant="ghost" size="sm" onClick={() => {
                          setAdminForm({ name: a.name, email: a.email, password: '', vertical_id: a.vertical_id || '', phone: a.phone || '' });
                          setEditingAdmin(a);
                          setShowAdminDialog(true);
                        }} data-testid={`edit-admin-${a.id}`}>
                          <Edit3 className="h-3.5 w-3.5" />
                        </Button>
                        <Button variant="ghost" size="sm" className="text-red-500 hover:text-red-700" onClick={() => handleDeleteAdmin(a)} data-testid={`delete-admin-${a.id}`}>
                          <Trash2 className="h-3.5 w-3.5" />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          ) : (
            <div className="text-center py-6 text-stone-400">
              <Shield className="h-10 w-10 mx-auto mb-2 opacity-30" />
              <p className="text-sm">No Institute Admins created yet</p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* ====== DATABASE CLEANUP ====== */}
      <Card>
        <CardHeader className="p-4 pb-2">
          <CardTitle className="text-base flex items-center gap-2">
            <Database className="h-4 w-4 text-[#A81818]" /> Database Cleanup
          </CardTitle>
        </CardHeader>
        <CardContent className="p-4 pt-2 space-y-3">
          <p className="text-xs text-stone-500">Scan and remove orphaned data (records from deleted institutes or without proper mapping).</p>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" className="text-xs" onClick={scanOrphanedData} disabled={scanLoading} data-testid="scan-orphaned-btn">
              {scanLoading ? <Loader2 className="h-3.5 w-3.5 animate-spin mr-1" /> : <Database className="h-3.5 w-3.5 mr-1" />}
              Scan for Orphaned Data
            </Button>
            {orphanedData && orphanedData.total_orphaned_records > 0 && (
              <>
                <Button variant="outline" size="sm" className="text-xs border-blue-300 text-blue-700" onClick={loadOrphanDetails} disabled={detailsLoading} data-testid="view-orphan-details-btn">
                  {detailsLoading ? <Loader2 className="h-3.5 w-3.5 animate-spin mr-1" /> : <Database className="h-3.5 w-3.5 mr-1" />}
                  View Details
                </Button>
                <Button size="sm" className="text-xs bg-red-600 hover:bg-red-700" onClick={cleanupOrphaned} disabled={cleanupLoading} data-testid="cleanup-orphaned-btn">
                  {cleanupLoading ? <Loader2 className="h-3.5 w-3.5 animate-spin mr-1" /> : <Trash2 className="h-3.5 w-3.5 mr-1" />}
                  Delete {orphanedData.total_orphaned_records} Orphaned Records
                </Button>
              </>
            )}
          </div>
          {orphanedData && (
            <div className="p-3 bg-stone-50 rounded-lg">
              <p className="text-xs font-medium text-stone-600 mb-2">Scan Results — {orphanedData.active_verticals} active institute(s)</p>
              {orphanedData.total_orphaned_records === 0 ? (
                <p className="text-xs text-emerald-600 font-medium">No orphaned data found. Database is clean.</p>
              ) : (
                <div className="space-y-1">
                  {Object.entries(orphanedData.orphaned_collections).map(([col, count]) => (
                    <div key={col} className="flex justify-between text-xs">
                      <span className="text-stone-500 capitalize">{col.replace(/_/g, ' ')}</span>
                      <Badge className="bg-red-100 text-red-700 text-[10px]">{count} orphaned</Badge>
                    </div>
                  ))}
                  <div className="flex justify-between text-xs font-bold pt-1 border-t mt-1">
                    <span className="text-stone-700">Total</span>
                    <span className="text-red-600">{orphanedData.total_orphaned_records}</span>
                  </div>
                  <div className="mt-2 p-2 bg-amber-50 rounded border border-amber-200">
                    <p className="text-[10px] text-amber-700 flex items-center gap-1"><AlertTriangle className="h-3 w-3" /> Before deleting, click "View Details" to check WHAT this data is. If it belongs to an institute you still use, RE-LINK it instead of deleting.</p>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Detailed breakdown + safe re-link */}
          {orphanDetails && (
            <div className="space-y-3" data-testid="orphan-details-panel">
              {orphanDetails.departments?.length > 0 && (
                <div className="p-3 bg-blue-50 rounded-lg border border-blue-200">
                  <p className="text-xs font-semibold text-blue-800 mb-1">🛟 Safe Repair — Re-link a department's data to an institute (nothing gets deleted)</p>
                  <p className="text-[10px] text-blue-600 mb-2">If a department below belongs to your current Diploma/Degree/ITI wing, select that institute and click Re-link. The data becomes properly tagged and disappears from the orphan list.</p>
                  <div className="space-y-2">
                    {orphanDetails.departments.map((dept) => (
                      <div key={dept} className="flex flex-col sm:flex-row sm:items-center gap-2 p-2 bg-white rounded border" data-testid={`relink-row-${dept}`}>
                        <span className="text-xs font-medium flex-1">{dept}</span>
                        <select
                          className="text-xs border rounded px-2 py-1.5 bg-white"
                          value={relinkTargets[dept] || ''}
                          onChange={(e) => setRelinkTargets(prev => ({ ...prev, [dept]: e.target.value }))}
                          data-testid={`relink-select-${dept}`}
                        >
                          <option value="">Select institute...</option>
                          {verticals.map(v => <option key={v.id} value={v.id}>{v.name}</option>)}
                        </select>
                        <Button size="sm" className="text-xs h-7 bg-blue-600 hover:bg-blue-700" onClick={() => relinkDepartment(dept)} disabled={relinking === dept} data-testid={`relink-btn-${dept}`}>
                          {relinking === dept ? <Loader2 className="h-3 w-3 animate-spin" /> : 'Re-link'}
                        </Button>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              <div className="p-3 bg-stone-50 rounded-lg max-h-80 overflow-y-auto">
                <p className="text-xs font-semibold text-stone-700 mb-2">Detailed View — what exactly is orphaned</p>
                {orphanDetails.collections.map((col) => (
                  <div key={col.collection} className="mb-2">
                    <p className="text-[11px] font-semibold text-stone-600 capitalize">{col.collection.replace(/_/g, ' ')} — {col.total}</p>
                    {col.groups.map((g) => (
                      <div key={g.department} className="ml-2 text-[10px] text-stone-500 flex flex-wrap gap-x-1">
                        <span className="font-medium text-stone-600">{g.department}:</span>
                        <span>{g.count} record(s)</span>
                        {g.samples?.length > 0 && <span className="italic">e.g. {g.samples.join(', ')}{g.count > g.samples.length ? '…' : ''}</span>}
                      </div>
                    ))}
                  </div>
                ))}
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Create/Edit Admin Dialog */}
      <Dialog open={showAdminDialog} onOpenChange={setShowAdminDialog}>
        <DialogContent>
          <DialogHeader><DialogTitle>{editingAdmin ? 'Edit Institute Admin' : 'Create Institute Admin'}</DialogTitle></DialogHeader>
          <div className="space-y-4 py-2">
            <div>
              <Label>Name *</Label>
              <Input value={adminForm.name} onChange={(e) => setAdminForm(p => ({ ...p, name: e.target.value }))} placeholder="Full name" data-testid="admin-name-input" />
            </div>
            <div>
              <Label>Email *</Label>
              <Input type="email" value={adminForm.email} onChange={(e) => setAdminForm(p => ({ ...p, email: e.target.value }))} placeholder="admin@example.com" data-testid="admin-email-input" />
            </div>
            <div>
              <Label>{editingAdmin ? 'New Password (leave blank to keep)' : 'Password *'}</Label>
              <Input value={adminForm.password} onChange={(e) => setAdminForm(p => ({ ...p, password: e.target.value }))} placeholder={editingAdmin ? 'Leave blank to keep current' : 'Set password'} data-testid="admin-password-input" />
            </div>
            <div>
              <Label>Assign to Vertical *</Label>
              <Select value={adminForm.vertical_id} onValueChange={(v) => setAdminForm(p => ({ ...p, vertical_id: v }))}>
                <SelectTrigger data-testid="admin-vertical-select"><SelectValue placeholder="Select vertical" /></SelectTrigger>
                <SelectContent>
                  {verticals.map(v => <SelectItem key={v.id} value={v.id}>{v.name}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label>Phone</Label>
              <Input value={adminForm.phone} onChange={(e) => setAdminForm(p => ({ ...p, phone: e.target.value }))} placeholder="Phone number" data-testid="admin-phone-input" />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowAdminDialog(false)}>Cancel</Button>
            <Button onClick={handleCreateAdmin} disabled={adminSaving} className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="save-admin-btn">
              {adminSaving ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <UserPlus className="h-4 w-4 mr-2" />}
              {editingAdmin ? 'Update Admin' : 'Create Admin'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
