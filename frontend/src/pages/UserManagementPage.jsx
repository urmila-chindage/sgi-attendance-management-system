import React, { useState, useEffect } from 'react';
import { adminAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '../components/ui/select';
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger,
} from '../components/ui/dialog';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '../components/ui/table';
import { Alert, AlertDescription } from '../components/ui/alert';
import { BRANCHES } from '../lib/utils';
import { useDepartments } from '../hooks/useDepartments';
import {
  UserPlus, Shield, Users, Trash2, Loader2, KeyRound, Copy, CheckCircle,
} from 'lucide-react';

export default function UserManagementPage() {
  const { departments: dynamicBranches } = useDepartments();
  const [managedUsers, setManagedUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [createdCredentials, setCreatedCredentials] = useState(null);
  const [resetResult, setResetResult] = useState(null);

  const [formData, setFormData] = useState({
    name: '', email: '', role: '', department: '', phone: '',
  });

  useEffect(() => { fetchUsers(); }, []);

  const fetchUsers = async () => {
    try {
      const res = await adminAPI.getManagedUsers();
      setManagedUsers(res.data);
    } catch { toast.error('Failed to fetch users'); }
    finally { setLoading(false); }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);
    try {
      const res = await adminAPI.createUser(formData);
      setCreatedCredentials(res.data);
      toast.success('Account created successfully');
      fetchUsers();
      setFormData({ name: '', email: '', role: '', department: '', phone: '' });
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to create account');
    } finally { setIsSubmitting(false); }
  };

  const handleResetPassword = async (userId) => {
    if (!window.confirm('Reset this user\'s password? They will need to use the new password to login.')) return;
    try {
      const res = await adminAPI.resetPassword(userId);
      setResetResult(res.data);
      toast.success('Password reset successfully');
    } catch { toast.error('Failed to reset password'); }
  };

  const handleDelete = async (userId) => {
    if (!window.confirm('Are you sure you want to delete this user account?')) return;
    try {
      await adminAPI.deleteUser(userId);
      toast.success('User deleted');
      fetchUsers();
    } catch { toast.error('Failed to delete user'); }
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
    toast.success('Copied to clipboard');
  };

  return (
    <div className="space-y-6 animate-fade-in" data-testid="user-management-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-heading text-2xl font-bold text-stone-800">User Management</h1>
          <p className="text-stone-500">Create and manage Principal & HOD accounts</p>
        </div>
        <Dialog open={isCreateOpen} onOpenChange={(o) => { setIsCreateOpen(o); if (!o) setCreatedCredentials(null); }}>
          <DialogTrigger asChild>
            <Button className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="create-user-btn">
              <UserPlus className="h-4 w-4 mr-2" /> Create Account
            </Button>
          </DialogTrigger>
          <DialogContent className="max-w-md">
            <DialogHeader>
              <DialogTitle className="font-heading">Create User Account</DialogTitle>
            </DialogHeader>

            {createdCredentials ? (
              <div className="space-y-4">
                <Alert className="border-emerald-200 bg-emerald-50">
                  <CheckCircle className="h-4 w-4 text-emerald-600" />
                  <AlertDescription className="text-emerald-700">
                    Account created successfully! Share these credentials with the user.
                  </AlertDescription>
                </Alert>
                <div className="space-y-3 p-4 bg-stone-50 rounded-lg">
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-stone-500">Name</span>
                    <span className="font-medium">{createdCredentials.name}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-stone-500">Role</span>
                    <span className="font-medium capitalize">{createdCredentials.role?.replace('_', ' ')}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-stone-500">Email</span>
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-sm">{createdCredentials.email}</span>
                      <Button variant="ghost" size="sm" onClick={() => copyToClipboard(createdCredentials.email)} className="h-7 w-7 p-0">
                        <Copy className="h-3 w-3" />
                      </Button>
                    </div>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-stone-500">Password</span>
                    <div className="flex items-center gap-2">
                      <code className="bg-amber-100 text-amber-800 px-2 py-0.5 rounded text-sm font-mono">
                        {createdCredentials.temporary_password}
                      </code>
                      <Button variant="ghost" size="sm" onClick={() => copyToClipboard(createdCredentials.temporary_password)} className="h-7 w-7 p-0">
                        <Copy className="h-3 w-3" />
                      </Button>
                    </div>
                  </div>
                </div>
                <p className="text-xs text-stone-500 text-center">
                  Please share these credentials securely. The user should change their password after first login.
                </p>
                <Button variant="outline" className="w-full" onClick={() => { setCreatedCredentials(null); setIsCreateOpen(false); }}>
                  Done
                </Button>
              </div>
            ) : (
              <form onSubmit={handleCreate} className="space-y-4">
                <div>
                  <Label>Role</Label>
                  <Select value={formData.role} onValueChange={(v) => setFormData({ ...formData, role: v, department: '' })}>
                    <SelectTrigger data-testid="user-role-select"><SelectValue placeholder="Select Role" /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="principal">Principal</SelectItem>
                      <SelectItem value="hod">HOD</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <Label>Full Name</Label>
                  <Input value={formData.name} onChange={(e) => setFormData({ ...formData, name: e.target.value })} required data-testid="user-name-input" />
                </div>
                <div>
                  <Label>Email</Label>
                  <Input type="email" value={formData.email} onChange={(e) => setFormData({ ...formData, email: e.target.value })} required data-testid="user-email-input" />
                </div>
                {formData.role === 'hod' && (
                  <div>
                    <Label>Department</Label>
                    <Select value={formData.department} onValueChange={(v) => setFormData({ ...formData, department: v })}>
                      <SelectTrigger data-testid="user-department-select"><SelectValue placeholder="Select Department" /></SelectTrigger>
                      <SelectContent>
                        {dynamicBranches.map((b) => (
                          <SelectItem key={b.value} value={b.value}>{b.label}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                )}
                <div>
                  <Label>Phone (Optional)</Label>
                  <Input value={formData.phone} onChange={(e) => setFormData({ ...formData, phone: e.target.value })} data-testid="user-phone-input" />
                </div>
                <Button type="submit" className="w-full bg-[#A81818] hover:bg-[#8B1414]" disabled={isSubmitting || !formData.role} data-testid="submit-user-btn">
                  {isSubmitting ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" />Creating...</> : 'Create Account'}
                </Button>
              </form>
            )}
          </DialogContent>
        </Dialog>
      </div>

      {/* Reset password result */}
      {resetResult && (
        <Alert className="border-amber-200 bg-amber-50">
          <KeyRound className="h-4 w-4 text-amber-600" />
          <AlertDescription className="text-amber-700">
            Password reset for <strong>{resetResult.email}</strong>. New password:{' '}
            <code className="bg-amber-100 px-2 py-0.5 rounded font-mono">{resetResult.new_password}</code>
            <Button variant="ghost" size="sm" onClick={() => copyToClipboard(resetResult.new_password)} className="ml-2 h-7">
              <Copy className="h-3 w-3 mr-1" /> Copy
            </Button>
            <Button variant="ghost" size="sm" onClick={() => setResetResult(null)} className="ml-1 h-7 text-stone-400">
              Dismiss
            </Button>
          </AlertDescription>
        </Alert>
      )}

      {/* Users Table */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Shield className="h-5 w-5 text-[#A81818]" />
            Managed Accounts ({managedUsers.length})
          </CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="flex items-center justify-center py-12"><div className="spinner"></div></div>
          ) : managedUsers.length > 0 ? (
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Name</TableHead>
                    <TableHead>Email</TableHead>
                    <TableHead>Role</TableHead>
                    <TableHead>Department</TableHead>
                    <TableHead>Phone</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {managedUsers.map((u) => (
                    <TableRow key={u.id} className="table-row-hover">
                      <TableCell className="font-medium">{u.name}</TableCell>
                      <TableCell className="text-stone-500 text-sm">{u.email}</TableCell>
                      <TableCell>
                        <span className={`px-2 py-0.5 rounded-full text-xs font-medium capitalize ${u.role === 'principal' ? 'bg-red-100 text-red-700' : 'bg-amber-100 text-amber-700'}`}>
                          {u.role}
                        </span>
                      </TableCell>
                      <TableCell>{u.department || '-'}</TableCell>
                      <TableCell>{u.phone || '-'}</TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-1">
                          <Button variant="ghost" size="sm" onClick={() => handleResetPassword(u.id)} data-testid={`reset-pw-${u.id}`} title="Reset Password">
                            <KeyRound className="h-4 w-4 text-amber-600" />
                          </Button>
                          <Button variant="ghost" size="sm" onClick={() => handleDelete(u.id)} className="text-red-600 hover:text-red-700 hover:bg-red-50" data-testid={`delete-user-${u.id}`} title="Delete User">
                            <Trash2 className="h-4 w-4" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          ) : (
            <div className="text-center py-12 text-stone-500">
              <Users className="h-12 w-12 mx-auto mb-3 opacity-50" />
              <p>No Principal or HOD accounts yet</p>
              <p className="text-sm mt-1">Create accounts to get started</p>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
