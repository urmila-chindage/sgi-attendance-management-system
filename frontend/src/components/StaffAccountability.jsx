import React, { useState, useEffect } from 'react';
import { staffAccountabilityAPI } from '../lib/api';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import {
  Accordion, AccordionContent, AccordionItem, AccordionTrigger,
} from '../components/ui/accordion';
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '../components/ui/table';
import { Loader2, UserX, ClipboardX, Building2, ShieldAlert, CheckCircle2 } from 'lucide-react';

export default function StaffAccountability() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const res = await staffAccountabilityAPI.get();
        setData(res.data);
      } catch { /* silent */ }
      finally { setLoading(false); }
    })();
  }, []);

  if (loading) return (
    <Card><CardContent className="flex justify-center py-8"><Loader2 className="h-6 w-6 animate-spin text-stone-400" /></CardContent></Card>
  );
  if (!data) return null;

  const { summary, departments } = data;
  const problemDepts = departments.filter(d => d.not_logged_in_count > 0 || d.not_filled_count > 0);

  return (
    <Card data-testid="staff-accountability">
      <CardHeader className="p-4 pb-2">
        <CardTitle className="text-base flex items-center gap-2">
          <ShieldAlert className="h-4 w-4 text-[#A81818]" />
          Staff Accountability — Today ({data.day_name}, {data.date})
        </CardTitle>
      </CardHeader>
      <CardContent className="p-4 pt-2 space-y-4">
        {/* Summary */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="p-3 bg-emerald-50 rounded-lg text-center">
            <p className="text-xl font-bold text-emerald-700" data-testid="acct-logged-in">{summary.logged_in_count}</p>
            <p className="text-[11px] text-emerald-600">Logged In</p>
          </div>
          <div className="p-3 bg-red-50 rounded-lg text-center">
            <p className="text-xl font-bold text-red-700" data-testid="acct-not-logged">{summary.not_logged_in_count}</p>
            <p className="text-[11px] text-red-600">Not Logged In</p>
          </div>
          <div className="p-3 bg-amber-50 rounded-lg text-center">
            <p className="text-xl font-bold text-amber-700" data-testid="acct-not-filled">{summary.not_filled_count}</p>
            <p className="text-[11px] text-amber-600">Staff Missing Attendance</p>
          </div>
          <div className="p-3 bg-stone-50 rounded-lg text-center">
            <p className="text-xl font-bold text-stone-700" data-testid="acct-missed-classes">{summary.missed_classes_count}</p>
            <p className="text-[11px] text-stone-500">Classes Not Marked</p>
          </div>
        </div>

        {problemDepts.length === 0 ? (
          <div className="text-center py-6 text-stone-400">
            <CheckCircle2 className="h-10 w-10 mx-auto mb-2 text-emerald-400" />
            <p className="text-sm">All staff logged in and attendance filled. Great work!</p>
          </div>
        ) : (
          <Accordion type="multiple" defaultValue={problemDepts.map(d => d.name)} className="space-y-2">
            {departments.map((dept) => (
              <AccordionItem key={dept.name} value={dept.name} className="border rounded-lg px-3" data-testid={`acct-dept-${dept.name}`}>
                <AccordionTrigger className="hover:no-underline py-3">
                  <div className="flex items-center justify-between w-full pr-2 gap-2 flex-wrap">
                    <span className="flex items-center gap-2 text-sm font-semibold text-stone-800">
                      <Building2 className="h-4 w-4 text-stone-400" /> {dept.name}
                      <span className="text-xs font-normal text-stone-400">({dept.total_staff} staff)</span>
                    </span>
                    <span className="flex gap-1.5">
                      {dept.not_logged_in_count > 0 && (
                        <Badge className="bg-red-100 text-red-700 text-[10px]">{dept.not_logged_in_count} not logged in</Badge>
                      )}
                      {dept.missed_class_count > 0 && (
                        <Badge className="bg-amber-100 text-amber-700 text-[10px]">{dept.missed_class_count} classes unmarked</Badge>
                      )}
                      {dept.not_logged_in_count === 0 && dept.missed_class_count === 0 && (
                        <Badge className="bg-emerald-100 text-emerald-700 text-[10px]">All clear</Badge>
                      )}
                    </span>
                  </div>
                </AccordionTrigger>
                <AccordionContent className="pb-3 space-y-3">
                  {/* Not filled attendance — class-wise detail */}
                  {dept.not_filled.length > 0 && (
                    <div>
                      <p className="text-xs font-semibold text-amber-700 flex items-center gap-1.5 mb-1.5">
                        <ClipboardX className="h-3.5 w-3.5" /> Attendance Not Filled (per timetable)
                      </p>
                      <div className="overflow-x-auto">
                        <Table>
                          <TableHeader>
                            <TableRow className="bg-amber-50">
                              <TableHead className="text-xs">Staff</TableHead>
                              <TableHead className="text-xs">Missed Class</TableHead>
                              <TableHead className="text-xs">Subject</TableHead>
                              <TableHead className="text-xs text-center">Slot(s)</TableHead>
                              <TableHead className="text-xs text-center">Time</TableHead>
                              <TableHead className="text-xs text-center">Logged In</TableHead>
                            </TableRow>
                          </TableHeader>
                          <TableBody>
                            {dept.not_filled.flatMap((nf, i) =>
                              nf.missed_classes.map((mc, j) => (
                                <TableRow key={`${i}-${j}`}>
                                  {j === 0 && (
                                    <TableCell className="text-sm font-medium align-top" rowSpan={nf.missed_classes.length}>
                                      {nf.name}
                                      {nf.role === 'hod' && <span className="ml-1 text-[10px] text-violet-600">(HOD)</span>}
                                    </TableCell>
                                  )}
                                  <TableCell className="text-xs">
                                    Y{mc.year} {mc.division}
                                    {mc.batch && <Badge variant="outline" className="ml-1 text-[9px]">Batch {mc.batch}</Badge>}
                                    {mc.branch && mc.branch !== dept.name && <span className="text-stone-400 ml-1">({mc.branch})</span>}
                                  </TableCell>
                                  <TableCell className="text-xs">
                                    {mc.subject_name}
                                    {mc.subject_type === 'practical' && <Badge className="ml-1 bg-blue-100 text-blue-700 text-[9px]">Prac</Badge>}
                                  </TableCell>
                                  <TableCell className="text-xs text-center">{mc.slots.join(' & ')}</TableCell>
                                  <TableCell className="text-xs text-center text-stone-500">{mc.time}</TableCell>
                                  {j === 0 && (
                                    <TableCell className="text-center align-top" rowSpan={nf.missed_classes.length}>
                                      <Badge className={nf.logged_today ? 'bg-emerald-100 text-emerald-700 text-[10px]' : 'bg-red-100 text-red-700 text-[10px]'}>
                                        {nf.logged_today ? 'Yes' : 'No'}
                                      </Badge>
                                    </TableCell>
                                  )}
                                </TableRow>
                              ))
                            )}
                          </TableBody>
                        </Table>
                      </div>
                    </div>
                  )}

                  {/* Not logged in */}
                  {dept.not_logged_in.length > 0 && (
                    <div>
                      <p className="text-xs font-semibold text-red-700 flex items-center gap-1.5 mb-1.5">
                        <UserX className="h-3.5 w-3.5" /> Not Logged In Today ({dept.not_logged_in_count})
                      </p>
                      <div className="flex flex-wrap gap-1.5">
                        {dept.not_logged_in.map((s, i) => (
                          <Badge key={i} variant="outline" className="text-xs py-0.5 px-2 border-red-200">
                            {s.name}{s.role === 'hod' && <span className="text-violet-600 ml-1">(HOD)</span>}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  )}

                  {dept.not_filled.length === 0 && dept.not_logged_in.length === 0 && (
                    <p className="text-xs text-emerald-600">All staff logged in and attendance filled.</p>
                  )}
                </AccordionContent>
              </AccordionItem>
            ))}
          </Accordion>
        )}
      </CardContent>
    </Card>
  );
}
