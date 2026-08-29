import React, { useState, useEffect, useRef } from 'react';
import { useAuth } from '../context/AuthContext';
import { specialEventsAPI, infrastructureAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Label } from '../components/ui/label';
import { Input } from '../components/ui/input';
import { Textarea } from '../components/ui/textarea';
import { Checkbox } from '../components/ui/checkbox';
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
import { BRANCHES, YEARS, DIVISIONS, SLOT_TIMES } from '../lib/utils';
import { useDepartments } from '../hooks/useDepartments';
import { 
  Calendar, 
  Plus, 
  Trash2, 
  Loader2, 
  Mic,
  Users,
  Wrench,
  Star,
  Bus,
  MoreHorizontal,
  Clock,
  MapPin,
  ImageIcon,
  Upload,
  X
} from 'lucide-react';

const EVENT_TYPES = [
  { value: 'seminar', label: 'Seminar', icon: Mic, color: 'bg-blue-100 text-blue-700' },
  { value: 'expert_lecture', label: 'Expert Lecture', icon: Star, color: 'bg-purple-100 text-purple-700' },
  { value: 'workshop', label: 'Workshop', icon: Wrench, color: 'bg-orange-100 text-orange-700' },
  { value: 'college_event', label: 'College Event', icon: Users, color: 'bg-green-100 text-green-700' },
  { value: 'industrial_visit', label: 'Industrial Visit', icon: Bus, color: 'bg-cyan-100 text-cyan-700' },
  { value: 'other', label: 'Other', icon: MoreHorizontal, color: 'bg-gray-100 text-gray-700' },
];

export default function SpecialEventsPage() {
  const { user } = useAuth();
  const [events, setEvents] = useState([]);
  const [rooms, setRooms] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const fileInputRef = useRef(null);

  const [formData, setFormData] = useState({
    title: '',
    event_type: 'seminar',
    date: new Date().toISOString().split('T')[0],
    slot_numbers: [],
    branch: '',
    year: '',
    division: '',
    room_id: '',
    speaker_name: '',
    description: '',
    replaces_regular_lecture: true,
    attendance_required: true,
    photo_filename: '',
    photo_preview: null,
  });

  useEffect(() => {
    fetchEvents();
    fetchRooms();
  }, []);

  const fetchEvents = async () => {
    try {
      const today = new Date().toISOString().split('T')[0];
      const response = await specialEventsAPI.getAll({ date_from: today });
      setEvents(response.data);
    } catch (error) {
      toast.error('Failed to fetch events');
    } finally {
      setLoading(false);
    }
  };

  const fetchRooms = async () => {
    try {
      const response = await infrastructureAPI.getAll();
      setRooms(response.data);
    } catch (error) {
      console.error('Failed to fetch rooms');
    }
  };

  const resetForm = () => {
    setFormData({
      title: '',
      event_type: 'seminar',
      date: new Date().toISOString().split('T')[0],
      slot_numbers: [],
      branch: '',
      year: '',
      division: '',
      room_id: '',
      speaker_name: '',
      description: '',
      replaces_regular_lecture: true,
      attendance_required: true,
      photo_filename: '',
      photo_preview: null,
    });
  };

  const handlePhotoUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // Validate file type
    const allowedTypes = ['image/jpeg', 'image/png', 'image/webp', 'image/gif'];
    if (!allowedTypes.includes(file.type)) {
      toast.error('Only image files (JPG, PNG, WebP, GIF) are allowed');
      return;
    }

    // Validate file size (5MB max)
    if (file.size > 5 * 1024 * 1024) {
      toast.error('File size must be less than 5MB');
      return;
    }

    // Create preview
    const reader = new FileReader();
    reader.onload = (e) => {
      setFormData(prev => ({ ...prev, photo_preview: e.target.result }));
    };
    reader.readAsDataURL(file);

    // Upload file
    setIsUploading(true);
    try {
      const response = await specialEventsAPI.uploadPhoto(file);
      setFormData(prev => ({ ...prev, photo_filename: response.data.filename }));
      toast.success('Photo uploaded successfully');
    } catch (error) {
      toast.error('Failed to upload photo');
      setFormData(prev => ({ ...prev, photo_preview: null }));
    } finally {
      setIsUploading(false);
    }
  };

  const removePhoto = () => {
    setFormData(prev => ({ ...prev, photo_filename: '', photo_preview: null }));
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const toggleSlot = (slotNum) => {
    setFormData(prev => ({
      ...prev,
      slot_numbers: prev.slot_numbers.includes(slotNum)
        ? prev.slot_numbers.filter(s => s !== slotNum)
        : [...prev.slot_numbers, slotNum].sort((a, b) => a - b)
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (formData.slot_numbers.length === 0) {
      toast.error('Please select at least one time slot');
      return;
    }

    setIsSubmitting(true);

    try {
      const data = {
        title: formData.title,
        event_type: formData.event_type,
        date: formData.date,
        slot_numbers: formData.slot_numbers,
        branch: formData.branch || null,
        year: formData.year ? parseInt(formData.year) : null,
        division: formData.division || null,
        room_id: formData.room_id || null,
        speaker_name: formData.speaker_name || null,
        description: formData.description || null,
        replaces_regular_lecture: formData.replaces_regular_lecture,
        attendance_required: formData.attendance_required,
        photo_filename: formData.photo_filename || null,
      };

      await specialEventsAPI.create(data);
      toast.success('Event created successfully');
      setIsDialogOpen(false);
      resetForm();
      fetchEvents();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create event');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDelete = async (eventId) => {
    if (!window.confirm('Are you sure you want to delete this event?')) return;

    try {
      await specialEventsAPI.delete(eventId);
      toast.success('Event deleted successfully');
      fetchEvents();
    } catch (error) {
      toast.error('Failed to delete event');
    }
  };

  const getEventTypeConfig = (type) => {
    return EVENT_TYPES.find(t => t.value === type) || EVENT_TYPES[5];
  };

  const formatSlots = (slots) => {
    if (!slots || slots.length === 0) return '-';
    return slots.map(s => `Slot ${s}`).join(', ');
  };

  const { departments: dynamicBranches } = useDepartments();

  const availableBranches = user?.role === 'hod' 
    ? dynamicBranches.filter(b => b.value === user.department)
    : dynamicBranches;

  // Group events by date
  const eventsByDate = events.reduce((acc, event) => {
    if (!acc[event.date]) acc[event.date] = [];
    acc[event.date].push(event);
    return acc;
  }, {});

  return (
    <div className="space-y-6 animate-fade-in" data-testid="special-events-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-heading text-2xl font-bold text-stone-800">Special Events</h1>
          <p className="text-stone-500">Manage seminars, expert lectures, workshops, and college events</p>
        </div>

        <Dialog open={isDialogOpen} onOpenChange={(open) => { setIsDialogOpen(open); if (!open) resetForm(); }}>
          <DialogTrigger asChild>
            <Button className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="add-event-btn">
              <Plus className="h-4 w-4 mr-2" />
              Add Event
            </Button>
          </DialogTrigger>
          <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle className="font-heading">Create Special Event</DialogTitle>
            </DialogHeader>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="col-span-2">
                  <Label>Event Title</Label>
                  <Input
                    value={formData.title}
                    onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                    placeholder="e.g., Industry Expert Talk on AI"
                    data-testid="event-title-input"
                    required
                  />
                </div>
                
                <div>
                  <Label>Event Type</Label>
                  <Select
                    value={formData.event_type}
                    onValueChange={(value) => setFormData({ ...formData, event_type: value })}
                  >
                    <SelectTrigger data-testid="event-type-select">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {EVENT_TYPES.map((type) => (
                        <SelectItem key={type.value} value={type.value}>
                          <div className="flex items-center gap-2">
                            <type.icon className="h-4 w-4" />
                            {type.label}
                          </div>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                
                <div>
                  <Label>Date</Label>
                  <Input
                    type="date"
                    value={formData.date}
                    onChange={(e) => setFormData({ ...formData, date: e.target.value })}
                    min={new Date().toISOString().split('T')[0]}
                    data-testid="event-date-input"
                    required
                  />
                </div>
                
                <div className="col-span-2">
                  <Label>Time Slots (click to select)</Label>
                  <div className="grid grid-cols-3 gap-2 mt-2">
                    {Object.entries(SLOT_TIMES).map(([slot, times]) => (
                      <button
                        key={slot}
                        type="button"
                        onClick={() => toggleSlot(parseInt(slot))}
                        className={`p-2 text-sm rounded-lg border transition-colors ${
                          formData.slot_numbers.includes(parseInt(slot))
                            ? 'bg-[#A81818] text-white border-[#A81818]'
                            : 'bg-white text-stone-600 border-stone-200 hover:border-[#A81818]'
                        }`}
                      >
                        <div className="font-medium">Slot {slot}</div>
                        <div className="text-xs opacity-75">{times[0]} - {times[1]}</div>
                      </button>
                    ))}
                  </div>
                  <p className="text-xs text-stone-500 mt-1">
                    Selected: {formData.slot_numbers.length > 0 ? formatSlots(formData.slot_numbers) : 'None'}
                  </p>
                </div>
              </div>

              {/* Target Audience */}
              <div className="border-t pt-4">
                <Label className="text-base font-semibold mb-3 block">Target Audience (leave empty for institute-wide)</Label>
                <div className="grid grid-cols-3 gap-4">
                  <div>
                    <Label className="text-xs">Branch</Label>
                    <Select
                      value={formData.branch || "all"}
                      onValueChange={(value) => setFormData({ ...formData, branch: value === "all" ? "" : value })}
                    >
                      <SelectTrigger data-testid="event-branch-select">
                        <SelectValue placeholder="All Branches" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="all">All Branches</SelectItem>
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
                    <Select
                      value={formData.year || "all"}
                      onValueChange={(value) => setFormData({ ...formData, year: value === "all" ? "" : value })}
                    >
                      <SelectTrigger data-testid="event-year-select">
                        <SelectValue placeholder="All Years" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="all">All Years</SelectItem>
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
                    <Select
                      value={formData.division || "all"}
                      onValueChange={(value) => setFormData({ ...formData, division: value === "all" ? "" : value })}
                    >
                      <SelectTrigger data-testid="event-division-select">
                        <SelectValue placeholder="All Divisions" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="all">All Divisions</SelectItem>
                        {DIVISIONS.map((div) => (
                          <SelectItem key={div} value={div}>
                            Division {div}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                </div>
              </div>

              {/* Additional Details */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label>Venue (Room)</Label>
                  <Select
                    value={formData.room_id || "none"}
                    onValueChange={(value) => setFormData({ ...formData, room_id: value === "none" ? "" : value })}
                  >
                    <SelectTrigger data-testid="event-room-select">
                      <SelectValue placeholder="Select Room" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="none">No specific room</SelectItem>
                      {rooms.map((room) => (
                        <SelectItem key={room.id} value={room.id}>
                          {room.name} ({room.capacity} seats)
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                
                <div>
                  <Label>Speaker/Presenter Name</Label>
                  <Input
                    value={formData.speaker_name}
                    onChange={(e) => setFormData({ ...formData, speaker_name: e.target.value })}
                    placeholder="e.g., Dr. John Smith"
                    data-testid="event-speaker-input"
                  />
                </div>
              </div>

              <div>
                <Label>Description</Label>
                <Textarea
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  placeholder="Brief description of the event..."
                  rows={3}
                  data-testid="event-description-input"
                />
              </div>

              {/* Photo Upload */}
              <div>
                <Label>Event Photo (Optional)</Label>
                <div className="mt-2">
                  {formData.photo_preview ? (
                    <div className="relative inline-block">
                      <img 
                        src={formData.photo_preview} 
                        alt="Event preview" 
                        className="w-full max-w-sm h-48 object-cover rounded-lg border"
                      />
                      <button
                        type="button"
                        onClick={removePhoto}
                        className="absolute -top-2 -right-2 bg-red-500 text-white rounded-full p-1 hover:bg-red-600"
                      >
                        <X className="h-4 w-4" />
                      </button>
                      {isUploading && (
                        <div className="absolute inset-0 bg-black/50 flex items-center justify-center rounded-lg">
                          <Loader2 className="h-8 w-8 animate-spin text-white" />
                        </div>
                      )}
                    </div>
                  ) : (
                    <label className="flex flex-col items-center justify-center w-full h-32 border-2 border-dashed border-stone-300 rounded-lg cursor-pointer hover:border-[#A81818] transition-colors">
                      <div className="flex flex-col items-center justify-center pt-5 pb-6">
                        {isUploading ? (
                          <Loader2 className="h-8 w-8 animate-spin text-stone-400" />
                        ) : (
                          <>
                            <ImageIcon className="h-8 w-8 text-stone-400 mb-2" />
                            <p className="text-sm text-stone-500">Click to upload event photo</p>
                            <p className="text-xs text-stone-400 mt-1">JPG, PNG, WebP, GIF (max 5MB)</p>
                          </>
                        )}
                      </div>
                      <input 
                        ref={fileInputRef}
                        type="file" 
                        className="hidden" 
                        accept="image/jpeg,image/png,image/webp,image/gif"
                        onChange={handlePhotoUpload}
                        disabled={isUploading}
                        data-testid="event-photo-input"
                      />
                    </label>
                  )}
                </div>
              </div>

              <div className="flex gap-6">
                <div className="flex items-center gap-2">
                  <Checkbox
                    id="replaces_lecture"
                    checked={formData.replaces_regular_lecture}
                    onCheckedChange={(checked) => setFormData({ ...formData, replaces_regular_lecture: checked })}
                  />
                  <Label htmlFor="replaces_lecture" className="cursor-pointer">
                    Replaces regular lecture
                  </Label>
                </div>
                <div className="flex items-center gap-2">
                  <Checkbox
                    id="attendance_required"
                    checked={formData.attendance_required}
                    onCheckedChange={(checked) => setFormData({ ...formData, attendance_required: checked })}
                  />
                  <Label htmlFor="attendance_required" className="cursor-pointer">
                    Track attendance
                  </Label>
                </div>
              </div>

              <Button
                type="submit"
                className="w-full bg-[#A81818] hover:bg-[#8B1414]"
                disabled={isSubmitting}
                data-testid="submit-event-btn"
              >
                {isSubmitting ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Creating...
                  </>
                ) : (
                  'Create Event'
                )}
              </Button>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      {/* Events List */}
      {loading ? (
        <div className="flex items-center justify-center py-12">
          <div className="spinner"></div>
        </div>
      ) : Object.keys(eventsByDate).length > 0 ? (
        <div className="space-y-6">
          {Object.entries(eventsByDate)
            .sort(([a], [b]) => a.localeCompare(b))
            .map(([date, dateEvents]) => (
              <Card key={date}>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Calendar className="h-5 w-5 text-[#A81818]" />
                    {new Date(date).toLocaleDateString('en-US', { 
                      weekday: 'long', 
                      year: 'numeric', 
                      month: 'long', 
                      day: 'numeric' 
                    })}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                    {dateEvents.map((event) => {
                      const typeConfig = getEventTypeConfig(event.event_type);
                      return (
                        <div
                          key={event.id}
                          className="p-4 bg-stone-50 rounded-lg border border-stone-200"
                        >
                          {/* Event Photo */}
                          {event.photo_filename && (
                            <div className="mb-3 -mx-4 -mt-4">
                              <img 
                                src={specialEventsAPI.getPhotoUrl(event.photo_filename)}
                                alt={event.title}
                                className="w-full h-40 object-cover rounded-t-lg"
                              />
                            </div>
                          )}
                          
                          <div className="flex items-start justify-between mb-2">
                            <div className="flex items-center gap-2">
                              <span className={`px-2 py-1 rounded text-xs font-medium ${typeConfig.color}`}>
                                <typeConfig.icon className="h-3 w-3 inline mr-1" />
                                {typeConfig.label}
                              </span>
                              {event.attendance_required && (
                                <span className="text-xs px-2 py-1 bg-amber-100 text-amber-700 rounded">
                                  Attendance Required
                                </span>
                              )}
                            </div>
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => handleDelete(event.id)}
                              className="text-red-600 hover:text-red-700 hover:bg-red-50"
                              data-testid={`delete-event-${event.id}`}
                            >
                              <Trash2 className="h-4 w-4" />
                            </Button>
                          </div>
                          
                          <h3 className="font-semibold text-stone-800 mb-2">{event.title}</h3>
                          
                          <div className="space-y-1 text-sm text-stone-600">
                            <p className="flex items-center gap-2">
                              <Clock className="h-4 w-4 text-stone-400" />
                              {formatSlots(event.slot_numbers)}
                            </p>
                            {event.room_name && (
                              <p className="flex items-center gap-2">
                                <MapPin className="h-4 w-4 text-stone-400" />
                                {event.room_name}
                              </p>
                            )}
                            {event.speaker_name && (
                              <p className="flex items-center gap-2">
                                <Mic className="h-4 w-4 text-stone-400" />
                                {event.speaker_name}
                              </p>
                            )}
                            {event.branch && (
                              <p className="text-xs text-stone-500">
                                For: {event.branch} {event.year ? `Year ${event.year}` : ''} {event.division ? `Div ${event.division}` : ''}
                              </p>
                            )}
                            {!event.branch && (
                              <p className="text-xs text-emerald-600 font-medium">Institute-wide event</p>
                            )}
                          </div>
                          
                          {event.description && (
                            <p className="text-sm text-stone-500 mt-2 line-clamp-2">
                              {event.description}
                            </p>
                          )}
                          
                          <p className="text-xs text-stone-400 mt-2">
                            Created by {event.created_by_name}
                          </p>
                        </div>
                      );
                    })}
                  </div>
                </CardContent>
              </Card>
            ))}
        </div>
      ) : (
        <Card>
          <CardContent className="py-12">
            <div className="text-center text-stone-500">
              <Calendar className="h-12 w-12 mx-auto mb-3 opacity-50" />
              <p>No upcoming events</p>
              <p className="text-sm mt-1">Create an event to get started</p>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
