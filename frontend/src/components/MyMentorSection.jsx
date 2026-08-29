import React, { useState, useEffect } from 'react';
import { mentorAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../components/ui/table';
import {
  UserCheck, Calendar, Clock, FileText, Users, Mail, Phone, Loader2, BookOpen, CheckCircle2, XCircle
} from 'lucide-react';

export default function MyMentorSection() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetch = async () => {
      try {
        const res = await mentorAPI.getMyMentor();
        setData(res.data);
      } catch { toast.error('Failed to load mentor info'); }
      finally { setLoading(false); }
    };
    fetch();
  }, []);

  if (loading) return <div className="flex justify-center py-8"><Loader2 className="h-6 w-6 animate-spin text-stone-400" /></div>;

  if (!data?.mentor) {
    return (
      <Card>
        <CardContent className="py-8 text-center text-stone-400">
          <UserCheck className="h-10 w-10 mx-auto mb-2 opacity-50" />
          <p>No mentor assigned yet</p>
        </CardContent>
      </Card>
    );
  }

  const { mentor, batch, meetings } = data;

  return (
    <div className="space-y-4" data-testid="my-mentor-section">
      {/* Mentor Info Card */}
      <Card className="border-l-4 border-l-emerald-500">
        <CardHeader className="pb-2">
          <CardTitle className="flex items-center gap-2 text-lg">
            <UserCheck className="h-5 w-5 text-emerald-600" />
            My Mentor
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col sm:flex-row sm:items-center gap-4">
            <div className="flex-1">
              <p className="text-xl font-semibold text-stone-800">{mentor.name}</p>
              <p className="text-sm text-stone-500">{batch?.name}</p>
              <div className="flex flex-wrap gap-4 mt-2 text-sm text-stone-600">
                {mentor.email && (
                  <span className="flex items-center gap-1"><Mail className="h-4 w-4 text-stone-400" />{mentor.email}</span>
                )}
                {mentor.phone && (
                  <span className="flex items-center gap-1"><Phone className="h-4 w-4 text-stone-400" />{mentor.phone}</span>
                )}
                {batch && (
                  <span className="flex items-center gap-1"><Users className="h-4 w-4 text-stone-400" />{batch.student_count} mentees</span>
                )}
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Meetings History */}
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="flex items-center gap-2 text-lg">
            <BookOpen className="h-5 w-5 text-[#A81818]" />
            Meeting History ({meetings?.length || 0})
          </CardTitle>
        </CardHeader>
        <CardContent>
          {meetings?.length > 0 ? (
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Date</TableHead>
                    <TableHead>Title</TableHead>
                    <TableHead>Duration</TableHead>
                    <TableHead className="text-center">Attended</TableHead>
                    <TableHead className="text-center">Attendance</TableHead>
                    <TableHead>Notes</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {meetings.map(m => (
                    <TableRow key={m.id}>
                      <TableCell className="whitespace-nowrap">
                        <div className="flex items-center gap-1 text-sm">
                          <Calendar className="h-3.5 w-3.5 text-stone-400" />
                          {new Date(m.meeting_date).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })}
                        </div>
                      </TableCell>
                      <TableCell>
                        <p className="font-medium">{m.title}</p>
                        {m.description && <p className="text-xs text-stone-400 mt-0.5 line-clamp-1">{m.description}</p>}
                      </TableCell>
                      <TableCell>
                        <span className="flex items-center gap-1 text-sm text-stone-600">
                          <Clock className="h-3.5 w-3.5" />{m.duration_minutes} min
                        </span>
                      </TableCell>
                      <TableCell className="text-center">
                        {m.attended ? (
                          <span className="inline-flex items-center gap-1 text-emerald-600 text-sm font-medium">
                            <CheckCircle2 className="h-4 w-4" /> Yes
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-red-500 text-sm">
                            <XCircle className="h-4 w-4" /> No
                          </span>
                        )}
                      </TableCell>
                      <TableCell className="text-center text-sm text-stone-600">
                        {m.total_attendees}/{m.total_students}
                      </TableCell>
                      <TableCell className="max-w-[200px]">
                        {m.notes ? (
                          <span className="flex items-start gap-1 text-xs text-stone-500 line-clamp-2">
                            <FileText className="h-3.5 w-3.5 mt-0.5 shrink-0" />{m.notes}
                          </span>
                        ) : <span className="text-xs text-stone-300">-</span>}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          ) : (
            <div className="text-center py-6 text-stone-400">
              <Calendar className="h-8 w-8 mx-auto mb-2 opacity-50" />
              <p>No meetings conducted yet</p>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
