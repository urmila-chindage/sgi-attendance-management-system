import React, { useState, useEffect } from 'react';
import { executiveAPI } from '../lib/api';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from './ui/dialog';
import { Badge } from './ui/badge';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from './ui/table';
import { Loader2, CheckCircle2, XCircle, Clock } from 'lucide-react';

const SLOT_STATUS = {
  filled: { label: 'Filled', cls: 'bg-emerald-100 text-emerald-700', icon: CheckCircle2 },
  missed: { label: 'Not Filled', cls: 'bg-red-100 text-red-700', icon: XCircle },
  upcoming: { label: 'Upcoming', cls: 'bg-stone-200 text-stone-500', icon: Clock },
};

export default function ClassAttendanceDetail({ department, year, division, date, onClose }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    const params = { department, year, division };
    if (date) params.date = date;
    executiveAPI.getClassAttendanceDetail(params)
      .then(res => setData(res.data))
      .catch(e => setError(e.response?.data?.detail || 'Failed to load class detail'));
  }, [department, year, division, date]);

  return (
    <Dialog open onOpenChange={onClose}>
      <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto" data-testid="class-detail-dialog">
        <DialogHeader>
          <DialogTitle className="text-base">{department} — Year {year} Div {division}</DialogTitle>
          <DialogDescription className="text-xs">Attendance detail for {data?.date || date || 'today'}</DialogDescription>
        </DialogHeader>

        {error ? (
          <p className="text-sm text-red-600 py-4">{error}</p>
        ) : !data ? (
          <div className="flex justify-center py-10"><Loader2 className="h-6 w-6 animate-spin text-stone-400" /></div>
        ) : (
          <div className="space-y-4">
            {/* Slot-wise staff fill status */}
            <div>
              <p className="text-xs font-semibold text-stone-700 mb-1.5">Slots — Staff Fill Status (per timetable)</p>
              {data.slots.length === 0 ? (
                <p className="text-xs text-stone-400 py-2">No classes scheduled on this date for this class</p>
              ) : (
                <div className="border rounded-lg overflow-x-auto">
                  <Table>
                    <TableHeader>
                      <TableRow className="bg-stone-50">
                        <TableHead className="text-xs text-center">Slot</TableHead>
                        <TableHead className="text-xs">Time</TableHead>
                        <TableHead className="text-xs">Subject</TableHead>
                        <TableHead className="text-xs">Staff</TableHead>
                        <TableHead className="text-xs text-center">Batch</TableHead>
                        <TableHead className="text-xs text-center">Attendance</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {data.slots.map((s, i) => {
                        const meta = SLOT_STATUS[s.status] || SLOT_STATUS.upcoming;
                        return (
                          <TableRow key={i} data-testid={`class-slot-row-${i}`}>
                            <TableCell className="text-xs text-center font-medium">{s.slot_number}</TableCell>
                            <TableCell className="text-xs text-stone-500">{s.time}</TableCell>
                            <TableCell className="text-xs">
                              {s.subject_name}
                              {s.subject_type === 'practical' && <Badge className="ml-1 bg-blue-100 text-blue-700 text-[9px]">Prac</Badge>}
                            </TableCell>
                            <TableCell className="text-xs">{s.lecturer_name}</TableCell>
                            <TableCell className="text-xs text-center">{s.batch || '-'}</TableCell>
                            <TableCell className="text-center">
                              <Badge className={`${meta.cls} text-[10px]`}>{meta.label}</Badge>
                            </TableCell>
                          </TableRow>
                        );
                      })}
                    </TableBody>
                  </Table>
                </div>
              )}
            </div>

            {/* Student lists */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <StudentList title={`Present (${data.present_students.length})`} students={data.present_students} color="emerald" testid="present-students-list" />
              <StudentList title={`Absent (${data.absent_students.length})`} students={data.absent_students} color="red" testid="absent-students-list" />
              <StudentList title={`Not Marked (${data.unmarked_students.length})`} students={data.unmarked_students} color="stone" testid="unmarked-students-list" />
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}

function StudentList({ title, students, color, testid }) {
  const colors = {
    emerald: 'bg-emerald-50 text-emerald-800 border-emerald-100',
    red: 'bg-red-50 text-red-800 border-red-100',
    stone: 'bg-stone-50 text-stone-600 border-stone-200',
  };
  return (
    <div className={`rounded-lg border p-2.5 ${colors[color]}`} data-testid={testid}>
      <p className="text-xs font-semibold mb-1.5">{title}</p>
      <div className="max-h-56 overflow-y-auto space-y-1">
        {students.length === 0 ? (
          <p className="text-[11px] opacity-60">None</p>
        ) : students.map((s, i) => (
          <p key={i} className="text-[11px] leading-tight">
            {s.roll_number ? <span className="font-medium">{s.roll_number}.</span> : null} {s.name}
            {s.batch ? <span className="opacity-60"> · {s.batch}</span> : null}
          </p>
        ))}
      </div>
    </div>
  );
}
