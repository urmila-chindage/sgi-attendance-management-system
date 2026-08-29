import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { lectureAdjustmentAPI, timetableAPI, userAPI, lecturerAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Label } from '../components/ui/label';
import { Input } from '../components/ui/input';
import { Textarea } from '../components/ui/textarea';
import { Badge } from '../components/ui/badge';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '../components/ui/dialog';
import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from '../components/ui/tabs';
import { BRANCHES, YEARS, DIVISIONS, SLOT_TIMES } from '../lib/utils';
import { useDepartments } from '../hooks/useDepartments';
import { 
  RefreshCw, 
  Plus, 
  Trash2, 
  Loader2, 
  Check,
  X,
  ArrowRight,
  Calendar,
  Clock,
  User,
  UserCheck,
  AlertCircle,
  CheckCircle2,
  XCircle,
  Hourglass
} from 'lucide-react';

export default function LectureAdjustmentPage() {
  const { user } = useAuth();
  const [adjustments, setAdjustments] = useState([]);
  const [timetableSlots, setTimetableSlots] = useState([]);
  const [lecturers, setLecturers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [processingId, setProcessingId] = useState(null);

  // Principal is view-only
  const canModify = user?.role !== 'principal';
  const isLecturer = user?.role === 'lecturer';
  const isHOD = user?.role === 'hod';
  const isSuperAdmin = user?.role === 'super_admin';

  const [formData, setFormData] = useState({
    date: new Date().toISOString().split('T')[0],
    original_slot_id: '',
    substitute_lecturer_id: '',
    reason: '',
  });

  const [filterBranch, setFilterBranch] = useState(user?.department || '');
  const [filterYear, setFilterYear] = useState('');
  const [filterDivision, setFilterDivision] = useState('');

  useEffect(() => {
    fetchAdjustments();
    fetchLecturers();
  }, []);

  useEffect(() => {
    if (filterBranch && filterYear && filterDivision && formData.date) {
      fetchTimetableSlots();
    }
  }, [filterBranch, filterYear, filterDivision, formData.date]);

  const fetchAdjustments = async () => {
    try {
      const response = await lectureAdjustmentAPI.getAll();
      setAdjustments(response.data);
    } catch (error) {
      toast.error('Failed to fetch adjustments');
    } finally {
      setLoading(false);
    }
  };

  const fetchTimetableSlots = async () => {
    try {
      const date = new Date(formData.date);
      const dayOfWeek = date.getDay() === 0 ? 6 : date.getDay() - 1;
      
      const response = await timetableAPI.getTimetable({
        branch: filterBranch,
        year: parseInt(filterYear),
        division: filterDivision,
        day_of_week: dayOfWeek
      });
      setTimetableSlots(response.data);
    } catch (error) {
      console.error('Failed to fetch timetable slots');
      setTimetableSlots([]);
    }
  };

  const fetchLecturers = async () => {
    try {
      // Use lecturers/department endpoint which is accessible to all authenticated users
      const response = await lecturerAPI.getDepartmentLecturers();
      setLecturers(response.data);
    } catch (error) {
      console.error('Failed to fetch lecturers:', error);
    }
  };

  const resetForm = () => {
    setFormData({
      date: new Date().toISOString().split('T')[0],
      original_slot_id: '',
      substitute_lecturer_id: '',
      reason: '',
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);

    try {
      await lectureAdjustmentAPI.create({
        original_slot_id: formData.original_slot_id,
        date: formData.date,
        substitute_lecturer_id: formData.substitute_lecturer_id,
        reason: formData.reason,
      });

      toast.success('Lecture adjustment request submitted');
      setIsDialogOpen(false);
      resetForm();
      fetchAdjustments();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create adjustment');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleSubstituteAction = async (adjustmentId, action) => {
    setProcessingId(adjustmentId);
    try {
      await lectureAdjustmentAPI.substituteApprove(adjustmentId, { action, comment: '' });
      toast.success(action === 'approve' ? 'Adjustment approved - pending HOD approval' : 'Adjustment rejected');
      fetchAdjustments();
    } catch (error) {
      toast.error(`Failed to ${action} adjustment`);
    } finally {
      setProcessingId(null);
    }
  };

  const handleHODAction = async (adjustmentId, action) => {
    setProcessingId(adjustmentId);
    try {
      await lectureAdjustmentAPI.hodApprove(adjustmentId, { action, comment: '' });
      toast.success(action === 'approve' ? 'Adjustment fully approved' : 'Adjustment rejected by HOD');
      fetchAdjustments();
    } catch (error) {
      toast.error(`Failed to ${action} adjustment`);
    } finally {
      setProcessingId(null);
    }
  };

  const handleDelete = async (adjustmentId) => {
    if (!window.confirm('Are you sure you want to delete this adjustment?')) return;

    try {
      await lectureAdjustmentAPI.delete(adjustmentId);
      toast.success('Adjustment deleted');
      fetchAdjustments();
    } catch (error) {
      toast.error('Failed to delete adjustment');
    }
  };

  const getStatusBadge = (status) => {
    const statusConfig = {
      'pending_substitute': { label: 'Awaiting Substitute', color: 'bg-amber-100 text-amber-700', icon: Hourglass },
      'pending_hod': { label: 'Awaiting HOD', color: 'bg-blue-100 text-blue-700', icon: Clock },
      'approved': { label: 'Approved', color: 'bg-emerald-100 text-emerald-700', icon: CheckCircle2 },
      'rejected_by_substitute': { label: 'Rejected by Substitute', color: 'bg-red-100 text-red-700', icon: XCircle },
      'rejected_by_hod': { label: 'Rejected by HOD', color: 'bg-red-100 text-red-700', icon: XCircle },
      'rejected': { label: 'Rejected', color: 'bg-red-100 text-red-700', icon: XCircle },
      'pending': { label: 'Pending', color: 'bg-amber-100 text-amber-700', icon: Clock },
    };
    const config = statusConfig[status] || statusConfig['pending'];
    const Icon = config.icon;
    
    return (
      <Badge className={`${config.color} flex items-center gap-1`}>
        <Icon className="h-3 w-3" />
        {config.label}
      </Badge>
    );
  };

  const { departments: dynamicBranches } = useDepartments();

  const availableBranches = user?.role === 'hod' 
    ? dynamicBranches.filter(b => b.value === user.department)
    : dynamicBranches;

  const filteredLecturers = filterBranch 
    ? lecturers.filter(l => l.department === filterBranch)
    : lecturers;

  // Categorize adjustments based on status and user role
  const myRequests = adjustments.filter(a => a.created_by === user?.id);
  const pendingMyApproval = adjustments.filter(a => 
    a.status === 'pending_substitute' && a.substitute_lecturer_id === user?.id
  );
  const pendingHODApproval = adjustments.filter(a => 
    a.status === 'pending_hod' && 
    (isSuperAdmin || (isHOD && a.branch === user?.department))
  );
  const allApproved = adjustments.filter(a => a.status === 'approved');
  const allRejected = adjustments.filter(a => 
    a.status === 'rejected' || 
    a.status === 'rejected_by_substitute' || 
    a.status === 'rejected_by_hod'
  );

  const AdjustmentCard = ({ adj, showActions, actionType }) => (
    <div className={`p-4 rounded-lg border ${
      adj.status === 'approved' ? 'bg-emerald-50 border-emerald-200' :
      adj.status.includes('rejected') ? 'bg-red-50 border-red-200' :
      adj.status === 'pending_hod' ? 'bg-blue-50 border-blue-200' :
      'bg-amber-50 border-amber-200'
    }`}>
      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
        <div className="flex-1 space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <Calendar className="h-4 w-4 text-stone-400" />
            <span className="font-medium">{adj.date}</span>
            <span className="text-stone-400">|</span>
            <span className="text-sm">Slot {adj.slot_number}</span>
            {getStatusBadge(adj.status)}
          </div>
          
          <p className="text-sm text-stone-600">
            <span className="font-medium">{adj.subject_name}</span>
            <span className="mx-2">|</span>
            {adj.branch} Year {adj.year} Div {adj.division}
          </p>
          
          <div className="flex items-center gap-2 text-sm">
            <User className="h-4 w-4 text-stone-400" />
            <span className="text-red-600">{adj.original_lecturer_name}</span>
            <ArrowRight className="h-4 w-4 text-stone-400" />
            <span className="text-emerald-600 font-medium">{adj.substitute_lecturer_name}</span>
          </div>
          
          <p className="text-xs text-stone-500">
            <span className="font-medium">Reason:</span> {adj.reason}
          </p>
        </div>
        
        {showActions && canModify && (
          <div className="flex gap-2 shrink-0">
            {actionType === 'substitute' && (
              <>
                <Button
                  size="sm"
                  onClick={() => handleSubstituteAction(adj.id, 'approve')}
                  disabled={processingId === adj.id}
                  className="bg-emerald-600 hover:bg-emerald-700"
                  data-testid={`substitute-approve-${adj.id}`}
                >
                  {processingId === adj.id ? <Loader2 className="h-4 w-4 animate-spin" /> : <Check className="h-4 w-4" />}
                </Button>
                <Button
                  size="sm"
                  variant="destructive"
                  onClick={() => handleSubstituteAction(adj.id, 'reject')}
                  disabled={processingId === adj.id}
                  data-testid={`substitute-reject-${adj.id}`}
                >
                  <X className="h-4 w-4" />
                </Button>
              </>
            )}
            {actionType === 'hod' && (
              <>
                <Button
                  size="sm"
                  onClick={() => handleHODAction(adj.id, 'approve')}
                  disabled={processingId === adj.id}
                  className="bg-emerald-600 hover:bg-emerald-700"
                  data-testid={`hod-approve-${adj.id}`}
                >
                  {processingId === adj.id ? <Loader2 className="h-4 w-4 animate-spin" /> : <Check className="h-4 w-4" />}
                </Button>
                <Button
                  size="sm"
                  variant="destructive"
                  onClick={() => handleHODAction(adj.id, 'reject')}
                  disabled={processingId === adj.id}
                  data-testid={`hod-reject-${adj.id}`}
                >
                  <X className="h-4 w-4" />
                </Button>
              </>
            )}
            {actionType === 'delete' && (
              <Button
                size="sm"
                variant="ghost"
                onClick={() => handleDelete(adj.id)}
                className="text-red-600 hover:bg-red-50"
                data-testid={`delete-${adj.id}`}
              >
                <Trash2 className="h-4 w-4" />
              </Button>
            )}
          </div>
        )}
      </div>
    </div>
  );

  return (
    <div className="space-y-6 animate-fade-in" data-testid="lecture-adjustment-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-heading text-2xl font-bold text-stone-800">Lecture Adjustments</h1>
          <p className="text-stone-500">
            {canModify ? '3-step approval: Requester → Substitute → HOD' : 'View lecture adjustment requests (Read-only)'}
          </p>
        </div>

        {canModify && (isLecturer || isHOD || isSuperAdmin) && (
          <Dialog open={isDialogOpen} onOpenChange={(open) => { setIsDialogOpen(open); if (!open) resetForm(); }}>
            <DialogTrigger asChild>
              <Button className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="add-adjustment-btn">
                <Plus className="h-4 w-4 mr-2" />
                Request Adjustment
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-lg">
              <DialogHeader>
                <DialogTitle className="font-heading">Request Lecture Adjustment</DialogTitle>
              </DialogHeader>
              <form onSubmit={handleSubmit} className="space-y-4">
                <div className="p-3 bg-blue-50 rounded-lg border border-blue-200 text-sm text-blue-700">
                  <div className="flex items-start gap-2">
                    <AlertCircle className="h-4 w-4 mt-0.5 shrink-0" />
                    <div>
                      <p className="font-medium">3-Step Approval Process:</p>
                      <ol className="list-decimal ml-4 mt-1 text-xs">
                        <li>You submit the request</li>
                        <li>Substitute lecturer approves/rejects</li>
                        <li>HOD gives final approval</li>
                      </ol>
                    </div>
                  </div>
                </div>

                <div>
                  <Label>Date</Label>
                  <Input
                    type="date"
                    value={formData.date}
                    onChange={(e) => setFormData({ ...formData, date: e.target.value })}
                    min={new Date().toISOString().split('T')[0]}
                    data-testid="adjustment-date-input"
                    required
                  />
                </div>

                <div className="grid grid-cols-3 gap-3">
                  <div>
                    <Label className="text-xs">Branch</Label>
                    <Select value={filterBranch} onValueChange={setFilterBranch}>
                      <SelectTrigger data-testid="filter-branch-select">
                        <SelectValue placeholder="Branch" />
                      </SelectTrigger>
                      <SelectContent>
                        {availableBranches.map((branch) => (
                          <SelectItem key={branch.value} value={branch.value}>
                            {branch.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div>
                    <Label className="text-xs">Year</Label>
                    <Select value={filterYear} onValueChange={setFilterYear}>
                      <SelectTrigger data-testid="filter-year-select">
                        <SelectValue placeholder="Year" />
                      </SelectTrigger>
                      <SelectContent>
                        {YEARS.map((year) => (
                          <SelectItem key={year.value} value={year.value.toString()}>
                            {year.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div>
                    <Label className="text-xs">Division</Label>
                    <Select value={filterDivision} onValueChange={setFilterDivision}>
                      <SelectTrigger data-testid="filter-division-select">
                        <SelectValue placeholder="Div" />
                      </SelectTrigger>
                      <SelectContent>
                        {DIVISIONS.map((div) => (
                          <SelectItem key={div} value={div}>{div}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                </div>

                <div>
                  <Label>Select Lecture Slot</Label>
                  {timetableSlots.length > 0 ? (
                    <Select
                      value={formData.original_slot_id}
                      onValueChange={(value) => setFormData({ ...formData, original_slot_id: value })}
                    >
                      <SelectTrigger data-testid="slot-select">
                        <SelectValue placeholder="Select a slot" />
                      </SelectTrigger>
                      <SelectContent>
                        {timetableSlots.map((slot) => (
                          <SelectItem key={slot.id} value={slot.id}>
                            Slot {slot.slot_number} ({SLOT_TIMES[slot.slot_number]?.[0]} - {SLOT_TIMES[slot.slot_number]?.[1]}) - {slot.subject_name}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  ) : (
                    <p className="text-sm text-stone-500 p-3 bg-stone-50 rounded">
                      {filterBranch && filterYear && filterDivision 
                        ? 'No slots found for the selected date and class'
                        : 'Select branch, year, and division to see available slots'}
                    </p>
                  )}
                </div>

                <div>
                  <Label>Substitute Lecturer</Label>
                  <Select
                    value={formData.substitute_lecturer_id}
                    onValueChange={(value) => setFormData({ ...formData, substitute_lecturer_id: value })}
                  >
                    <SelectTrigger data-testid="substitute-select">
                      <SelectValue placeholder="Select substitute" />
                    </SelectTrigger>
                    <SelectContent>
                      {lecturers.filter(l => l.id !== user?.id).map((lecturer) => {
                        const depts = [lecturer.department, ...(lecturer.additional_departments || [])].filter(Boolean);
                        return (
                          <SelectItem key={lecturer.id} value={lecturer.id}>
                            {lecturer.name} <span className="text-stone-400">({depts.join(', ')})</span>
                          </SelectItem>
                        );
                      })}
                    </SelectContent>
                  </Select>
                </div>

                <div>
                  <Label>Reason</Label>
                  <Textarea
                    value={formData.reason}
                    onChange={(e) => setFormData({ ...formData, reason: e.target.value })}
                    placeholder="e.g., Medical leave, Conference attendance..."
                    rows={2}
                    data-testid="reason-input"
                    required
                  />
                </div>

                <Button
                  type="submit"
                  className="w-full bg-[#A81818] hover:bg-[#8B1414]"
                  disabled={isSubmitting || !formData.original_slot_id || !formData.substitute_lecturer_id}
                  data-testid="submit-adjustment-btn"
                >
                  {isSubmitting ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Submitting...
                    </>
                  ) : (
                    'Submit Request'
                  )}
                </Button>
              </form>
            </DialogContent>
          </Dialog>
        )}
      </div>

      {/* Tabs for different views */}
      {loading ? (
        <div className="flex items-center justify-center py-12">
          <div className="spinner"></div>
        </div>
      ) : (
        <Tabs defaultValue={pendingMyApproval.length > 0 ? "pending-my-approval" : "my-requests"} className="space-y-4">
          <TabsList className="grid w-full grid-cols-2 sm:grid-cols-4 gap-1">
            {isLecturer && (
              <TabsTrigger value="pending-my-approval" className="relative" data-testid="tab-pending-my-approval">
                Pending My Approval
                {pendingMyApproval.length > 0 && (
                  <Badge className="ml-1 bg-amber-500 text-white text-xs">{pendingMyApproval.length}</Badge>
                )}
              </TabsTrigger>
            )}
            <TabsTrigger value="my-requests" data-testid="tab-my-requests">
              My Requests
              {myRequests.length > 0 && (
                <Badge className="ml-1 bg-stone-500 text-white text-xs">{myRequests.length}</Badge>
              )}
            </TabsTrigger>
            {(isHOD || isSuperAdmin) && (
              <TabsTrigger value="pending-hod" data-testid="tab-pending-hod">
                HOD Approval
                {pendingHODApproval.length > 0 && (
                  <Badge className="ml-1 bg-blue-500 text-white text-xs">{pendingHODApproval.length}</Badge>
                )}
              </TabsTrigger>
            )}
            <TabsTrigger value="all" data-testid="tab-all">All</TabsTrigger>
          </TabsList>

          {/* Pending My Approval - For Substitute Lecturers */}
          {isLecturer && (
            <TabsContent value="pending-my-approval" className="space-y-4">
              <Card className="border-l-4 border-l-amber-500">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-amber-700">
                    <Hourglass className="h-5 w-5" />
                    Requests Awaiting Your Approval ({pendingMyApproval.length})
                  </CardTitle>
                  <p className="text-sm text-stone-500">
                    These are requests where you've been selected as the substitute lecturer
                  </p>
                </CardHeader>
                <CardContent>
                  {pendingMyApproval.length > 0 ? (
                    <div className="space-y-3">
                      {pendingMyApproval.map(adj => (
                        <AdjustmentCard key={adj.id} adj={adj} showActions={true} actionType="substitute" />
                      ))}
                    </div>
                  ) : (
                    <p className="text-center text-stone-500 py-8">No pending approval requests</p>
                  )}
                </CardContent>
              </Card>
            </TabsContent>
          )}

          {/* My Requests */}
          <TabsContent value="my-requests" className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <User className="h-5 w-5 text-[#A81818]" />
                  My Adjustment Requests ({myRequests.length})
                </CardTitle>
              </CardHeader>
              <CardContent>
                {myRequests.length > 0 ? (
                  <div className="space-y-3">
                    {myRequests.map(adj => (
                      <AdjustmentCard key={adj.id} adj={adj} showActions={true} actionType="delete" />
                    ))}
                  </div>
                ) : (
                  <div className="text-center text-stone-500 py-8">
                    <RefreshCw className="h-12 w-12 mx-auto mb-3 opacity-50" />
                    <p>You haven't made any adjustment requests</p>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* Pending HOD Approval */}
          {(isHOD || isSuperAdmin) && (
            <TabsContent value="pending-hod" className="space-y-4">
              <Card className="border-l-4 border-l-blue-500">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-blue-700">
                    <UserCheck className="h-5 w-5" />
                    Pending HOD Approval ({pendingHODApproval.length})
                  </CardTitle>
                  <p className="text-sm text-stone-500">
                    These requests have been approved by substitute lecturers and need your final approval
                  </p>
                </CardHeader>
                <CardContent>
                  {pendingHODApproval.length > 0 ? (
                    <div className="space-y-3">
                      {pendingHODApproval.map(adj => (
                        <AdjustmentCard key={adj.id} adj={adj} showActions={true} actionType="hod" />
                      ))}
                    </div>
                  ) : (
                    <p className="text-center text-stone-500 py-8">No requests pending HOD approval</p>
                  )}
                </CardContent>
              </Card>
            </TabsContent>
          )}

          {/* All Adjustments */}
          <TabsContent value="all" className="space-y-4">
            {/* Approved */}
            {allApproved.length > 0 && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-emerald-700">
                    <CheckCircle2 className="h-5 w-5" />
                    Approved ({allApproved.length})
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    {allApproved.map(adj => (
                      <AdjustmentCard key={adj.id} adj={adj} showActions={canModify && (adj.created_by === user?.id || isSuperAdmin)} actionType="delete" />
                    ))}
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Rejected */}
            {allRejected.length > 0 && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-red-700">
                    <XCircle className="h-5 w-5" />
                    Rejected ({allRejected.length})
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    {allRejected.map(adj => (
                      <AdjustmentCard key={adj.id} adj={adj} showActions={canModify && (adj.created_by === user?.id || isSuperAdmin)} actionType="delete" />
                    ))}
                  </div>
                </CardContent>
              </Card>
            )}

            {adjustments.length === 0 && (
              <Card>
                <CardContent className="py-12">
                  <div className="text-center text-stone-500">
                    <RefreshCw className="h-12 w-12 mx-auto mb-3 opacity-50" />
                    <p>No lecture adjustments found</p>
                    <p className="text-sm mt-1">Request an adjustment when a faculty is unavailable</p>
                  </div>
                </CardContent>
              </Card>
            )}
          </TabsContent>
        </Tabs>
      )}
    </div>
  );
}
