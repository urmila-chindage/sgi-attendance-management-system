import React, { useState, useEffect, useCallback } from 'react';
import { staffComplianceAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../components/ui/table';
import {
  UserCheck, UserX, Calendar, TrendingUp, Loader2, AlertTriangle, Award
} from 'lucide-react';

const today = () => new Date().toISOString().split('T')[0];
const weekAgo = () => {
  const d = new Date(); d.setDate(d.getDate() - 6);
  return d.toISOString().split('T')[0];
};
const monthAgo = () => {
  const d = new Date(); d.setDate(d.getDate() - 29);
  return d.toISOString().split('T')[0];
};

export default function StaffComplianceDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [rangeType, setRangeType] = useState('today');
  const [customFrom, setCustomFrom] = useState(weekAgo());
  const [customTo, setCustomTo] = useState(today());

  const getDates = useCallback(() => {
    if (rangeType === 'today') return { from_date: today(), to_date: today() };
    if (rangeType === 'week') return { from_date: weekAgo(), to_date: today() };
    if (rangeType === 'month') return { from_date: monthAgo(), to_date: today() };
    return { from_date: customFrom, to_date: customTo };
  }, [rangeType, customFrom, customTo]);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const { from_date, to_date } = getDates();
      const res = await staffComplianceAPI.get({ from_date, to_date });
      setData(res.data);
    } catch {
      toast.error('Failed to fetch compliance data');
    } finally { setLoading(false); }
  }, [getDates]);

  useEffect(() => { fetchData(); }, [rangeType]);

  const ComplianceBadge = ({ pct }) => {
    if (pct >= 90) return <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700 text-xs font-semibold">{pct}%</span>;
    if (pct >= 70) return <span className="px-2 py-0.5 rounded-full bg-amber-100 text-amber-700 text-xs font-semibold">{pct}%</span>;
    return <span className="px-2 py-0.5 rounded-full bg-red-100 text-red-700 text-xs font-semibold">{pct}%</span>;
  };

  return (
    <Card data-testid="staff-compliance-dashboard">
      <CardHeader className="pb-3">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <CardTitle className="flex items-center gap-2 text-lg">
            <TrendingUp className="h-5 w-5 text-[#A81818]" />
            Staff Attendance Compliance
          </CardTitle>
          <div className="flex items-center gap-2 flex-wrap">
            {['today', 'week', 'month', 'custom'].map(t => (
              <Button key={t} size="sm" variant={rangeType === t ? 'default' : 'outline'}
                className={rangeType === t ? 'bg-[#A81818] hover:bg-[#8B1414]' : ''}
                onClick={() => setRangeType(t)} data-testid={`compliance-range-${t}`}>
                {t === 'today' ? 'Today' : t === 'week' ? 'This Week' : t === 'month' ? 'This Month' : 'Custom'}
              </Button>
            ))}
          </div>
        </div>
        {rangeType === 'custom' && (
          <div className="flex items-end gap-3 mt-3">
            <div>
              <label className="text-xs text-stone-500">From</label>
              <input type="date" value={customFrom} onChange={e => setCustomFrom(e.target.value)}
                className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm" data-testid="compliance-from" />
            </div>
            <div>
              <label className="text-xs text-stone-500">To</label>
              <input type="date" value={customTo} onChange={e => setCustomTo(e.target.value)}
                className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm" data-testid="compliance-to" />
            </div>
            <Button size="sm" onClick={fetchData} className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="compliance-apply">
              Apply
            </Button>
          </div>
        )}
      </CardHeader>
      <CardContent>
        {loading ? (
          <div className="flex justify-center py-8"><Loader2 className="h-6 w-6 animate-spin text-stone-400" /></div>
        ) : !data ? (
          <p className="text-center text-stone-400 py-6">No data available</p>
        ) : (
          <>
            {/* Summary Stats */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-5">
              <div className="p-3 bg-stone-50 rounded-lg text-center">
                <p className="text-2xl font-bold text-stone-800">{data.total_staff}</p>
                <p className="text-xs text-stone-500">Total Staff</p>
              </div>
              <div className="p-3 bg-stone-50 rounded-lg text-center">
                <p className="text-2xl font-bold text-stone-800">{data.total_working_days}</p>
                <p className="text-xs text-stone-500">Working Days</p>
              </div>
              <div className="p-3 bg-emerald-50 rounded-lg text-center">
                <p className="text-2xl font-bold text-emerald-700">{data.top_performers?.filter(s => s.compliance_percentage === 100).length || 0}</p>
                <p className="text-xs text-emerald-600">100% Compliant</p>
              </div>
              <div className="p-3 bg-red-50 rounded-lg text-center">
                <p className="text-2xl font-bold text-red-700">{data.defaulters?.length || 0}</p>
                <p className="text-xs text-red-600">Defaulters</p>
              </div>
            </div>

            <Tabs defaultValue="defaulters">
              <TabsList className="grid w-full grid-cols-2">
                <TabsTrigger value="defaulters" data-testid="tab-defaulters">
                  <UserX className="h-4 w-4 mr-1" /> Defaulters ({data.defaulters?.length || 0})
                </TabsTrigger>
                <TabsTrigger value="performers" data-testid="tab-performers">
                  <Award className="h-4 w-4 mr-1" /> Top Performers ({data.top_performers?.length || 0})
                </TabsTrigger>
              </TabsList>

              <TabsContent value="defaulters">
                {data.defaulters?.length > 0 ? (
                  <div className="overflow-x-auto mt-2">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead className="w-10">#</TableHead>
                          <TableHead>Name</TableHead>
                          <TableHead>Department</TableHead>
                          <TableHead className="text-center">Expected</TableHead>
                          <TableHead className="text-center">Marked</TableHead>
                          <TableHead className="text-center">Compliance</TableHead>
                          <TableHead>Missed Dates</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {data.defaulters.map((s, i) => (
                          <TableRow key={s.staff_id} className="bg-red-50/50">
                            <TableCell className="text-stone-500">{i + 1}</TableCell>
                            <TableCell className="font-medium">
                              {s.name}
                              {s.role === 'hod' && <span className="ml-1 text-xs text-violet-600">(HOD)</span>}
                            </TableCell>
                            <TableCell className="text-sm">{s.department}</TableCell>
                            <TableCell className="text-center">{s.total_expected_slots}</TableCell>
                            <TableCell className="text-center">{s.total_marked_slots}</TableCell>
                            <TableCell className="text-center"><ComplianceBadge pct={s.compliance_percentage} /></TableCell>
                            <TableCell className="text-xs text-stone-500 max-w-[150px] truncate">
                              {s.missed_dates?.join(', ') || '-'}
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </div>
                ) : (
                  <div className="text-center py-8 text-stone-400">
                    <UserCheck className="h-10 w-10 mx-auto mb-2 text-emerald-400" />
                    <p>All staff have filled attendance! Great work.</p>
                  </div>
                )}
              </TabsContent>

              <TabsContent value="performers">
                {data.top_performers?.length > 0 ? (
                  <div className="overflow-x-auto mt-2">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead className="w-10">#</TableHead>
                          <TableHead>Name</TableHead>
                          <TableHead>Department</TableHead>
                          <TableHead className="text-center">Active Days</TableHead>
                          <TableHead className="text-center">Missed Days</TableHead>
                          <TableHead className="text-center">Compliance</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {data.top_performers.map((s, i) => (
                          <TableRow key={s.staff_id} className={i < 3 ? 'bg-emerald-50/50' : ''}>
                            <TableCell className="text-stone-500">
                              {i < 3 ? <Award className={`h-4 w-4 ${i === 0 ? 'text-amber-500' : i === 1 ? 'text-stone-400' : 'text-amber-700'}`} /> : i + 1}
                            </TableCell>
                            <TableCell className="font-medium">
                              {s.name}
                              {s.role === 'hod' && <span className="ml-1 text-xs text-violet-600">(HOD)</span>}
                            </TableCell>
                            <TableCell className="text-sm">{s.department}</TableCell>
                            <TableCell className="text-center text-emerald-600 font-medium">{s.days_active}</TableCell>
                            <TableCell className="text-center text-red-600">{s.days_missed}</TableCell>
                            <TableCell className="text-center"><ComplianceBadge pct={s.compliance_percentage} /></TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </div>
                ) : (
                  <div className="text-center py-8 text-stone-400">
                    <AlertTriangle className="h-10 w-10 mx-auto mb-2" />
                    <p>No data to show for this period</p>
                  </div>
                )}
              </TabsContent>
            </Tabs>
          </>
        )}
      </CardContent>
    </Card>
  );
}
