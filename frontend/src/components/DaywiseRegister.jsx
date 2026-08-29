import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { hodReportsAPI, subjectAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { Calendar } from './ui/calendar';
import { Popover, PopoverContent, PopoverTrigger } from './ui/popover';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from './ui/select';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from './ui/table';
import { YEARS, DIVISIONS, getAttendanceColor } from '../lib/utils';
import { useDepartments } from '../hooks/useDepartments';
import {
  Loader2, CalendarIcon, Download, Printer, TableProperties,
} from 'lucide-react';
import { format, subDays } from 'date-fns';

export default function DaywiseRegister() {
  const { user } = useAuth();
  const { departments: dynamicBranches } = useDepartments();
  const printRef = useRef(null);

  const [subjects, setSubjects] = useState([]);
  const [selectedSubject, setSelectedSubject] = useState('');
  const [branch, setBranch] = useState(user?.role === 'hod' ? (user?.department || '') : '');
  const [year, setYear] = useState('');
  const [division, setDivision] = useState('');
  const [fromDate, setFromDate] = useState(subDays(new Date(), 30));
  const [toDate, setToDate] = useState(new Date());
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [exporting, setExporting] = useState(false);

  // Fetch subjects when branch/year changes
  useEffect(() => {
    const fetchSubjects = async () => {
      try {
        const params = {};
        if (branch && branch !== 'all') params.branch = branch;
        if (year && year !== 'all') params.year = parseInt(year);
        const res = await subjectAPI.getSubjects(params);
        setSubjects(res.data || []);
        setSelectedSubject('');
      } catch { /* silent */ }
    };
    fetchSubjects();
  }, [branch, year]);

  const fetchRegister = useCallback(async () => {
    if (!selectedSubject) { toast.error('Select a subject'); return; }
    setLoading(true);
    try {
      const params = {
        subject_id: selectedSubject,
        from_date: format(fromDate, 'yyyy-MM-dd'),
        to_date: format(toDate, 'yyyy-MM-dd'),
      };
      if (branch && branch !== 'all') params.branch = branch;
      if (year && year !== 'all') params.year = parseInt(year);
      if (division && division !== 'all') params.division = division;
      const res = await hodReportsAPI.getDaywiseRegister(params);
      setData(res.data);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load register');
    } finally { setLoading(false); }
  }, [selectedSubject, fromDate, toDate, branch, year, division]);

  const handleExport = async () => {
    if (!selectedSubject) return;
    setExporting(true);
    try {
      const params = {
        subject_id: selectedSubject,
        from_date: format(fromDate, 'yyyy-MM-dd'),
        to_date: format(toDate, 'yyyy-MM-dd'),
      };
      if (branch && branch !== 'all') params.branch = branch;
      if (year && year !== 'all') params.year = parseInt(year);
      if (division && division !== 'all') params.division = division;
      const blob = await hodReportsAPI.exportDaywiseRegister(params);
      const url = window.URL.createObjectURL(new Blob([blob]));
      const a = document.createElement('a');
      a.href = url;
      a.download = `register_${format(fromDate, 'yyyyMMdd')}_${format(toDate, 'yyyyMMdd')}.xlsx`;
      a.click();
      window.URL.revokeObjectURL(url);
      toast.success('Excel downloaded');
    } catch { toast.error('Export failed'); }
    finally { setExporting(false); }
  };

  const handlePrint = () => {
    if (!printRef.current) return;
    const printWindow = window.open('', '_blank');
    printWindow.document.write(`
      <html><head><title>Attendance Register</title>
      <style>
        body { font-family: Arial, sans-serif; font-size: 11px; margin: 10px; }
        h2 { margin: 0 0 4px; font-size: 16px; }
        .info { color: #666; font-size: 10px; margin-bottom: 8px; }
        table { border-collapse: collapse; width: 100%; }
        th, td { border: 1px solid #ccc; padding: 3px 5px; text-align: center; font-size: 10px; }
        th { background: #A81818; color: white; }
        .name-col { text-align: left; min-width: 120px; }
        .present { background: #d5f5e3; }
        .absent { background: #fadbd8; }
        .pct-good { color: #059669; font-weight: bold; }
        .pct-warn { color: #d97706; font-weight: bold; }
        .pct-bad { color: #dc2626; font-weight: bold; }
        @media print { body { margin: 0; } }
      </style></head><body>
      ${printRef.current.innerHTML}
      </body></html>
    `);
    printWindow.document.close();
    printWindow.focus();
    setTimeout(() => { printWindow.print(); printWindow.close(); }, 300);
  };

  const isAdmin = ['super_admin', 'principal'].includes(user?.role);

  return (
    <Card data-testid="daywise-register-card">
      <CardHeader className="p-4 pb-2">
        <CardTitle className="text-base flex items-center gap-2">
          <TableProperties className="h-4 w-4 text-[#A81818]" /> Day-wise Attendance Register
        </CardTitle>
      </CardHeader>
      <CardContent className="p-4 pt-2 space-y-4">
        {/* Filters */}
        <div className="flex flex-wrap gap-2 items-end">
          {/* Branch filter (admin/hod only) */}
          {isAdmin && (
            <div>
              <label className="text-[10px] text-stone-500 mb-0.5 block">Branch</label>
              <Select value={branch} onValueChange={setBranch}>
                <SelectTrigger className="w-36 h-8 text-xs" data-testid="register-branch"><SelectValue placeholder="All Branches" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Branches</SelectItem>
                  {dynamicBranches.map(b => <SelectItem key={b.value} value={b.value}>{b.label}</SelectItem>)}
                </SelectContent>
              </Select>
            </div>
          )}

          {/* Year */}
          <div>
            <label className="text-[10px] text-stone-500 mb-0.5 block">Year</label>
            <Select value={year} onValueChange={setYear}>
              <SelectTrigger className="w-24 h-8 text-xs" data-testid="register-year"><SelectValue placeholder="Year" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All</SelectItem>
                {YEARS.map(y => <SelectItem key={y.value} value={y.value.toString()}>Year {y.value}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>

          {/* Division */}
          <div>
            <label className="text-[10px] text-stone-500 mb-0.5 block">Division</label>
            <Select value={division} onValueChange={setDivision}>
              <SelectTrigger className="w-20 h-8 text-xs" data-testid="register-division"><SelectValue placeholder="Div" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All</SelectItem>
                {DIVISIONS.map(d => <SelectItem key={d} value={d}>{d}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>

          {/* Subject */}
          <div>
            <label className="text-[10px] text-stone-500 mb-0.5 block">Subject</label>
            <Select value={selectedSubject} onValueChange={setSelectedSubject}>
              <SelectTrigger className="w-48 h-8 text-xs" data-testid="register-subject"><SelectValue placeholder="Select Subject" /></SelectTrigger>
              <SelectContent>
                {subjects.map(s => (
                  <SelectItem key={s.id} value={s.id}>
                    {s.name} <span className="text-stone-400">({(s.subject_type || 'theory').slice(0, 2).toUpperCase()})</span>
                  </SelectItem>
                ))}
                {subjects.length === 0 && <SelectItem value="_none" disabled>No subjects found</SelectItem>}
              </SelectContent>
            </Select>
          </div>

          {/* From Date */}
          <div>
            <label className="text-[10px] text-stone-500 mb-0.5 block">From</label>
            <Popover>
              <PopoverTrigger asChild>
                <Button variant="outline" className="h-8 text-xs w-28 justify-start" data-testid="register-from-date">
                  <CalendarIcon className="h-3 w-3 mr-1" />{format(fromDate, 'dd MMM yy')}
                </Button>
              </PopoverTrigger>
              <PopoverContent className="w-auto p-0"><Calendar mode="single" selected={fromDate} onSelect={(d) => d && setFromDate(d)} /></PopoverContent>
            </Popover>
          </div>

          {/* To Date */}
          <div>
            <label className="text-[10px] text-stone-500 mb-0.5 block">To</label>
            <Popover>
              <PopoverTrigger asChild>
                <Button variant="outline" className="h-8 text-xs w-28 justify-start" data-testid="register-to-date">
                  <CalendarIcon className="h-3 w-3 mr-1" />{format(toDate, 'dd MMM yy')}
                </Button>
              </PopoverTrigger>
              <PopoverContent className="w-auto p-0"><Calendar mode="single" selected={toDate} onSelect={(d) => d && setToDate(d)} /></PopoverContent>
            </Popover>
          </div>

          <Button size="sm" className="h-8 bg-[#A81818] hover:bg-[#8a1414]" onClick={fetchRegister} disabled={loading || !selectedSubject} data-testid="register-fetch-btn">
            {loading ? <Loader2 className="h-3.5 w-3.5 animate-spin mr-1" /> : null}
            Load Register
          </Button>
        </div>

        {/* Results */}
        {loading && <div className="flex justify-center py-8"><Loader2 className="h-8 w-8 animate-spin text-[#A81818]" /></div>}

        {data && !loading && (
          <div className="space-y-3">
            {/* Summary + Actions */}
            <div className="flex items-center justify-between flex-wrap gap-2">
              <div className="flex gap-4 text-sm">
                <span className="text-stone-500">Subject: <strong className="text-stone-800">{data.subject?.name}</strong></span>
                <Badge className={`text-[10px] ${data.subject?.type === 'practical' ? 'bg-amber-100 text-amber-700' : 'bg-blue-100 text-blue-700'}`}>{data.subject?.type || 'theory'}</Badge>
                <span className="text-stone-500">Students: <strong>{data.summary?.total_students}</strong></span>
                <span className="text-stone-500">Days: <strong>{data.summary?.total_dates}</strong></span>
                <span className="text-stone-500">Avg: <strong className={getAttendanceColor(data.summary?.avg_attendance)}>{data.summary?.avg_attendance}%</strong></span>
              </div>
              <div className="flex gap-2">
                <Button variant="outline" size="sm" className="text-xs h-7" onClick={handleExport} disabled={exporting} data-testid="register-export-btn">
                  <Download className="h-3 w-3 mr-1" /> {exporting ? 'Exporting...' : 'Excel'}
                </Button>
                <Button variant="outline" size="sm" className="text-xs h-7" onClick={handlePrint} data-testid="register-print-btn">
                  <Printer className="h-3 w-3 mr-1" /> Print
                </Button>
              </div>
            </div>

            {/* Grid Table */}
            {data.dates?.length > 0 ? (
              <div className="overflow-x-auto border rounded-lg" ref={printRef}>
                <div className="hidden print:block mb-2">
                  <h2 style={{margin: 0}}>Day-wise Attendance Register — {data.subject?.name} ({data.subject?.type})</h2>
                  <p className="info">Branch: {data.filters?.branch || 'All'} | Year: {data.filters?.year || 'All'} | Division: {data.filters?.division || 'All'} | Period: {format(fromDate, 'dd/MM/yyyy')} to {format(toDate, 'dd/MM/yyyy')}</p>
                </div>
                <Table>
                  <TableHeader>
                    <TableRow className="bg-stone-800">
                      <TableHead className="text-[10px] text-white font-bold sticky left-0 bg-stone-800 z-10 w-12">Roll</TableHead>
                      <TableHead className="text-[10px] text-white font-bold sticky left-12 bg-stone-800 z-10 min-w-[120px]">Name</TableHead>
                      {data.dates.map(d => (
                        <TableHead key={d} className="text-[10px] text-white font-bold text-center px-1 min-w-[36px]">
                          {d.slice(8, 10)}/{d.slice(5, 7)}
                        </TableHead>
                      ))}
                      <TableHead className="text-[10px] text-white font-bold text-center">P</TableHead>
                      <TableHead className="text-[10px] text-white font-bold text-center">A</TableHead>
                      <TableHead className="text-[10px] text-white font-bold text-center">%</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {data.grid?.map((row, i) => (
                      <TableRow key={i} className="hover:bg-stone-50" data-testid={`register-row-${i}`}>
                        <TableCell className="text-[11px] font-medium sticky left-0 bg-white z-10 border-r">{row.roll_number}</TableCell>
                        <TableCell className="text-[11px] sticky left-12 bg-white z-10 border-r truncate max-w-[140px]">{row.name}</TableCell>
                        {data.dates.map(d => {
                          const val = row.attendance[d];
                          return (
                            <TableCell key={d} className={`text-[11px] text-center px-1 font-medium ${val === 'P' ? 'bg-emerald-50 text-emerald-700' : val === 'A' ? 'bg-red-50 text-red-600' : 'text-stone-300'}`}>
                              {val || '-'}
                            </TableCell>
                          );
                        })}
                        <TableCell className="text-[11px] text-center font-bold text-emerald-600">{row.present}</TableCell>
                        <TableCell className="text-[11px] text-center font-bold text-red-600">{row.absent}</TableCell>
                        <TableCell className={`text-[11px] text-center font-bold ${getAttendanceColor(row.percentage)}`}>{row.percentage}%</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            ) : (
              <div className="text-center py-8 text-stone-400">
                <TableProperties className="h-10 w-10 mx-auto mb-2 opacity-30" />
                <p className="text-sm">No attendance records found for the selected filters</p>
              </div>
            )}
          </div>
        )}

        {!data && !loading && (
          <div className="text-center py-6 text-stone-400">
            <TableProperties className="h-10 w-10 mx-auto mb-2 opacity-30" />
            <p className="text-sm">Select a subject and click &quot;Load Register&quot; to view day-wise attendance</p>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
