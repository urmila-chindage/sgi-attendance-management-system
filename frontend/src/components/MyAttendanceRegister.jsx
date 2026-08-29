import React, { useState, useEffect, useCallback } from 'react';
import { attendanceAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent } from './ui/card';
import { Badge } from './ui/badge';
import { Button } from './ui/button';
import { Label } from './ui/label';
import { Textarea } from './ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from './ui/dialog';
import { Loader2, CalendarDays, Edit3, BookOpen, FlaskConical } from 'lucide-react';

export default function MyAttendanceRegister() {
  const [data, setData] = useState(null);
  const [days, setDays] = useState('30');
  const [editTarget, setEditTarget] = useState(null);
  const [reason, setReason] = useState('');
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    try { setData((await attendanceAPI.getMyRegister(parseInt(days))).data); }
    catch { toast.error('Failed to load attendance register'); }
  }, [days]);

  useEffect(() => { load(); }, [load]);

  const requestEdit = async () => {
    if (!reason.trim()) { toast.error('Please give a reason for the edit'); return; }
    setSaving(true);
    try {
      await attendanceAPI.createEditRequest({
        subject_id: editTarget.subject_id,
        date: editTarget.date,
        slot_number: editTarget.slots[0],
        branch: editTarget.branch,
        year: editTarget.year,
        division: editTarget.division,
        batch: editTarget.batch,
        reason,
      });
      toast.success('Edit request sent to HOD for approval');
      setEditTarget(null);
      setReason('');
    } catch (e) { toast.error(e.response?.data?.detail || 'Failed to send request'); }
    finally { setSaving(false); }
  };

  if (!data) return <div className="flex justify-center py-10"><Loader2 className="h-6 w-6 animate-spin text-stone-400" /></div>;

  return (
    <div className="space-y-4" data-testid="my-attendance-register">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <p className="text-sm text-stone-500">Attendance you have filled — day wise, theory & practical</p>
        <Select value={days} onValueChange={setDays}>
          <SelectTrigger className="w-36 text-sm" data-testid="register-days-select"><SelectValue /></SelectTrigger>
          <SelectContent>
            <SelectItem value="7">Last 7 days</SelectItem>
            <SelectItem value="30">Last 30 days</SelectItem>
            <SelectItem value="90">Last 90 days</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {data.days.length === 0 ? (
        <div className="text-center py-10 text-stone-400">
          <CalendarDays className="h-12 w-12 mx-auto mb-2 opacity-30" />
          <p className="text-sm">No attendance filled in this period</p>
        </div>
      ) : (
        data.days.map(day => (
          <Card key={day.date} data-testid={`register-day-${day.date}`}>
            <CardContent className="p-4">
              <div className="text-sm font-semibold text-stone-800 mb-2 flex items-center gap-2">
                {day.day_name}, {new Date(day.date + 'T00:00:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}
                {day.date === data.today && <Badge className="bg-blue-100 text-blue-700 text-[10px]">Today</Badge>}
              </div>
              <div className="space-y-2">
                {day.entries.map((e, i) => (
                  <div key={i} className="flex items-center justify-between gap-3 p-2.5 bg-stone-50 rounded-lg flex-wrap">
                    <div className="flex items-center gap-2 min-w-0">
                      {e.subject_type === 'practical'
                        ? <FlaskConical className="h-4 w-4 text-blue-500 shrink-0" />
                        : <BookOpen className="h-4 w-4 text-stone-400 shrink-0" />}
                      <div className="min-w-0">
                        <p className="text-sm font-medium text-stone-800">
                          {e.subject_name}
                          <Badge className={`ml-1.5 text-[9px] ${e.subject_type === 'practical' ? 'bg-blue-100 text-blue-700' : 'bg-stone-200 text-stone-600'}`}>
                            {e.subject_type === 'practical' ? 'Practical' : 'Theory'}
                          </Badge>
                        </p>
                        <p className="text-[11px] text-stone-500">
                          {e.branch} · Y{e.year} {e.division || ''}
                          {e.batch ? ` · Batch ${e.batch}` : ''}
                          {' · '}Slot{e.slots.length > 1 ? 's' : ''} {e.slots.join(' & ')}
                          {e.time ? ` (${e.time})` : ''}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-bold text-emerald-600">{e.present}</span>
                      <span className="text-xs text-stone-400">/ {e.total} present</span>
                      {day.date === data.today ? (
                        <Badge variant="outline" className="text-[10px] text-stone-400">Edit via Manual tab</Badge>
                      ) : (
                        <Button size="sm" variant="outline" className="h-7 text-xs"
                          onClick={() => setEditTarget(e)} data-testid={`register-edit-${day.date}-${i}`}>
                          <Edit3 className="h-3 w-3 mr-1" /> Edit
                        </Button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        ))
      )}

      {editTarget && (
        <Dialog open onOpenChange={() => setEditTarget(null)}>
          <DialogContent className="max-w-md">
            <DialogHeader>
              <DialogTitle className="text-base">Request Edit — HOD Approval</DialogTitle>
              <DialogDescription className="text-xs">
                {editTarget.subject_name} · {editTarget.date} · Slot{editTarget.slots.length > 1 ? 's' : ''} {editTarget.slots.join(' & ')}
                <br />Once the HOD approves, edit this attendance from the Manual tab (select the same date & slot).
              </DialogDescription>
            </DialogHeader>
            <div>
              <Label className="text-xs">Reason for edit</Label>
              <Textarea rows={3} value={reason} onChange={(e) => setReason(e.target.value)}
                placeholder="e.g., Marked wrong student absent by mistake" data-testid="edit-reason-input" />
            </div>
            <DialogFooter className="gap-2">
              <Button variant="outline" onClick={() => setEditTarget(null)}>Cancel</Button>
              <Button className="bg-[#A81818] hover:bg-[#8B1414]" disabled={saving} onClick={requestEdit} data-testid="send-edit-request-btn">
                {saving ? <Loader2 className="h-4 w-4 animate-spin mr-1" /> : null} Send Request
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      )}
    </div>
  );
}
