import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { hodAccountAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Badge } from '../components/ui/badge';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '../components/ui/select';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '../components/ui/table';
import { Alert, AlertDescription } from '../components/ui/alert';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { DIVISIONS } from '../lib/utils';
import {
  Users, Download, Loader2, CheckCircle, XCircle, Search,
  KeyRound, UserCheck, UserX, ShieldCheck, Eye, EyeOff,
} from 'lucide-react';

export default function StudentAccountsPage() {
  const { user } = useAuth();
  const [accounts, setAccounts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [filterYear, setFilterYear] = useState('');
  const [filterDiv, setFilterDiv] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [generating, setGenerating] = useState(false);
  const [showPasswords, setShowPasswords] = useState(false);
  const [activeTab, setActiveTab] = useState('accounts');

  useEffect(() => {
    if (filterYear && filterDiv) fetchAccounts();
  }, [filterYear, filterDiv]);

  const fetchAccounts = async () => {
    setLoading(true);
    try {
      const res = await hodAccountAPI.getAccountsStatus({
        year: parseInt(filterYear),
        division: filterDiv,
      });
      setAccounts(res.data);
    } catch { toast.error('Failed to fetch accounts'); }
    finally { setLoading(false); }
  };

  const handleGenerateAccounts = async () => {
    if (!filterYear || !filterDiv) {
      toast.error('Select Year and Division first');
      return;
    }
    if (!window.confirm(`Generate login accounts for all students in Year ${filterYear} Div ${filterDiv}?\n\nUsername: PRN No\nPassword: Sgi@123`)) return;
    
    setGenerating(true);
    try {
      const res = await hodAccountAPI.generateAccounts({
        year: parseInt(filterYear),
        division: filterDiv,
      });
      toast.success(res.data.message);
      fetchAccounts();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to generate accounts');
    } finally { setGenerating(false); }
  };

  const handleDownloadCredentials = async () => {
    try {
      const blob = await hodAccountAPI.downloadCredentials({
        year: filterYear,
        division: filterDiv,
      });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `Credentials_Y${filterYear}_D${filterDiv}.xlsx`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
      toast.success('Credentials downloaded');
    } catch { toast.error('Failed to download'); }
  };

  const filtered = accounts.filter(a =>
    a.name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    a.roll_number?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    a.enrollment_no?.toLowerCase().includes(searchTerm.toLowerCase())
  ).sort((a, b) => {
    const ra = parseInt(a.roll_number) || 0;
    const rb = parseInt(b.roll_number) || 0;
    return ra - rb;
  });

  const totalStudents = filtered.length;
  const accountsCreated = filtered.filter(a => a.account_created).length;
  const profilesCompleted = filtered.filter(a => a.profile_completed).length;
  const pending = accountsCreated - profilesCompleted;

  return (
    <div className="space-y-6 animate-fade-in" data-testid="student-accounts-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-heading text-2xl font-bold text-stone-800">Student & Parent Accounts</h1>
          <p className="text-stone-500">Generate accounts, track profile completion</p>
        </div>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-4">
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 items-end">
            <div>
              <Label>Year</Label>
              <Select value={filterYear} onValueChange={setFilterYear}>
                <SelectTrigger data-testid="filter-year"><SelectValue placeholder="Year" /></SelectTrigger>
                <SelectContent>
                  {[1,2,3].map(y => <SelectItem key={y} value={String(y)}>Year {y}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label>Division</Label>
              <Select value={filterDiv} onValueChange={setFilterDiv}>
                <SelectTrigger data-testid="filter-div"><SelectValue placeholder="Division" /></SelectTrigger>
                <SelectContent>
                  {DIVISIONS.map(d => <SelectItem key={d} value={d}>{d}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
            <div className="relative">
              <Label>Search</Label>
              <div className="relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-stone-400" />
                <Input placeholder="Name / Roll / PRN..." value={searchTerm} onChange={(e) => setSearchTerm(e.target.value)} className="pl-10" data-testid="search-accounts" />
              </div>
            </div>
            <div className="flex gap-2 items-end">
              <Button
                className="bg-[#A81818] hover:bg-[#8B1414] flex-1"
                onClick={handleGenerateAccounts}
                disabled={!filterYear || !filterDiv || generating}
                data-testid="generate-accounts-btn"
              >
                {generating ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <KeyRound className="h-4 w-4 mr-2" />}
                Generate Accounts
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Stats */}
      {filterYear && filterDiv && !loading && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <Card className="border-l-4 border-l-stone-400">
            <CardContent className="p-3 text-center">
              <p className="text-2xl font-bold text-stone-800">{totalStudents}</p>
              <p className="text-xs text-stone-500">Total Students</p>
            </CardContent>
          </Card>
          <Card className="border-l-4 border-l-blue-500">
            <CardContent className="p-3 text-center">
              <p className="text-2xl font-bold text-blue-600">{accountsCreated}</p>
              <p className="text-xs text-stone-500">Accounts Created</p>
            </CardContent>
          </Card>
          <Card className="border-l-4 border-l-emerald-500">
            <CardContent className="p-3 text-center">
              <p className="text-2xl font-bold text-emerald-600">{profilesCompleted}</p>
              <p className="text-xs text-stone-500">Active (Profile Done)</p>
            </CardContent>
          </Card>
          <Card className="border-l-4 border-l-amber-500">
            <CardContent className="p-3 text-center">
              <p className="text-2xl font-bold text-amber-600">{pending}</p>
              <p className="text-xs text-stone-500">Pending Profile</p>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Tabs: Accounts / Active Status */}
      {filterYear && filterDiv && (
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList className="grid w-full grid-cols-2 max-w-md">
            <TabsTrigger value="accounts" className="flex items-center gap-1.5" data-testid="tab-accounts">
              <Users className="h-4 w-4" /> Credentials
            </TabsTrigger>
            <TabsTrigger value="status" className="flex items-center gap-1.5" data-testid="tab-status">
              <ShieldCheck className="h-4 w-4" /> Profile Status
            </TabsTrigger>
          </TabsList>

          <TabsContent value="accounts">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between p-4">
                <CardTitle className="text-base flex items-center gap-2">
                  <KeyRound className="h-4 w-4 text-[#A81818]" /> Account Credentials
                </CardTitle>
                <div className="flex gap-2">
                  <Button variant="outline" size="sm" onClick={() => setShowPasswords(!showPasswords)} data-testid="toggle-passwords">
                    {showPasswords ? <EyeOff className="h-4 w-4 mr-1" /> : <Eye className="h-4 w-4 mr-1" />}
                    {showPasswords ? 'Hide' : 'Show'}
                  </Button>
                  <Button variant="outline" size="sm" onClick={handleDownloadCredentials} disabled={accountsCreated === 0} data-testid="download-credentials-btn">
                    <Download className="h-4 w-4 mr-1" /> Download
                  </Button>
                </div>
              </CardHeader>
              <CardContent className="p-4 pt-0">
                {loading ? (
                  <div className="flex items-center justify-center py-12"><div className="spinner"></div></div>
                ) : filtered.filter(a => a.account_created).length > 0 ? (
                  <div className="overflow-x-auto">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead className="text-xs">Roll</TableHead>
                          <TableHead className="text-xs">Name</TableHead>
                          <TableHead className="text-xs">PRN (Username)</TableHead>
                          <TableHead className="text-xs">Password</TableHead>
                          <TableHead className="text-xs">Status</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {filtered.filter(a => a.account_created).map((a) => (
                          <TableRow key={a.student_id} className="text-sm">
                            <TableCell className="font-medium">{a.roll_number}</TableCell>
                            <TableCell>{a.name}</TableCell>
                            <TableCell>
                              <code className="bg-stone-100 px-1.5 py-0.5 rounded text-xs">{a.enrollment_no}</code>
                            </TableCell>
                            <TableCell>
                              {showPasswords ? (
                                <code className="bg-stone-100 px-1.5 py-0.5 rounded text-xs">Sgi@123</code>
                              ) : (
                                <span className="text-stone-300">*****</span>
                              )}
                            </TableCell>
                            <TableCell>
                              {a.profile_completed ? (
                                <Badge className="bg-emerald-100 text-emerald-700 border-emerald-200">
                                  <CheckCircle className="h-3 w-3 mr-1" /> Active
                                </Badge>
                              ) : (
                                <Badge className="bg-amber-100 text-amber-700 border-amber-200">
                                  <XCircle className="h-3 w-3 mr-1" /> Pending
                                </Badge>
                              )}
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </div>
                ) : (
                  <Alert className="border-blue-200 bg-blue-50">
                    <AlertDescription className="text-blue-700">
                      No accounts generated yet. Click <strong>"Generate Accounts"</strong> to create login credentials for all students.
                      <br />
                      <span className="text-xs">Username: PRN No | Password: Sgi@123</span>
                    </AlertDescription>
                  </Alert>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="status">
            <Card>
              <CardHeader className="p-4">
                <CardTitle className="text-base flex items-center gap-2">
                  <ShieldCheck className="h-4 w-4 text-[#A81818]" /> Profile Completion Status
                </CardTitle>
              </CardHeader>
              <CardContent className="p-4 pt-0">
                {loading ? (
                  <div className="flex items-center justify-center py-12"><div className="spinner"></div></div>
                ) : filtered.filter(a => a.account_created).length > 0 ? (
                  <div className="overflow-x-auto">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead className="text-xs">Roll</TableHead>
                          <TableHead className="text-xs">Name</TableHead>
                          <TableHead className="text-xs">PRN</TableHead>
                          <TableHead className="text-xs">Contact</TableHead>
                          <TableHead className="text-xs">Email</TableHead>
                          <TableHead className="text-xs">Student Profile</TableHead>
                          <TableHead className="text-xs">Parent Account</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {filtered.filter(a => a.account_created).map((a) => (
                          <TableRow key={a.student_id} className="text-sm">
                            <TableCell className="font-medium">{a.roll_number}</TableCell>
                            <TableCell>{a.name}</TableCell>
                            <TableCell className="text-xs text-stone-500">{a.enrollment_no}</TableCell>
                            <TableCell className="text-xs">{a.phone || '-'}</TableCell>
                            <TableCell className="text-xs">{a.personal_email || '-'}</TableCell>
                            <TableCell>
                              {a.profile_completed ? (
                                <span className="flex items-center gap-1 text-emerald-600 text-xs font-medium">
                                  <UserCheck className="h-3.5 w-3.5" /> Completed
                                </span>
                              ) : (
                                <span className="flex items-center gap-1 text-amber-600 text-xs font-medium">
                                  <UserX className="h-3.5 w-3.5" /> Pending
                                </span>
                              )}
                            </TableCell>
                            <TableCell>
                              {a.has_parent_account ? (
                                a.parent_profile_completed ? (
                                  <span className="flex items-center gap-1 text-emerald-600 text-xs font-medium">
                                    <UserCheck className="h-3.5 w-3.5" /> Active
                                  </span>
                                ) : (
                                  <span className="flex items-center gap-1 text-blue-600 text-xs font-medium">
                                    <CheckCircle className="h-3.5 w-3.5" /> Created
                                  </span>
                                )
                              ) : (
                                <span className="text-stone-400 text-xs">-</span>
                              )}
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </div>
                ) : (
                  <div className="text-center py-12 text-stone-400">
                    <Users className="h-12 w-12 mx-auto mb-2 opacity-40" />
                    <p>No accounts to show. Generate accounts first.</p>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      )}

      {(!filterYear || !filterDiv) && (
        <div className="text-center py-16 text-stone-400">
          <Users className="h-16 w-16 mx-auto mb-3 opacity-30" />
          <p className="text-lg">Select Year and Division to manage accounts</p>
        </div>
      )}
    </div>
  );
}
