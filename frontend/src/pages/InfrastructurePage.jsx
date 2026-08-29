import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { infrastructureAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Label } from '../components/ui/label';
import { Input } from '../components/ui/input';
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
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '../components/ui/table';
import { BRANCHES } from '../lib/utils';
import { useDepartments } from '../hooks/useDepartments';
import { 
  Building2, 
  Plus, 
  Trash2, 
  Edit, 
  Loader2, 
  FlaskConical,
  GraduationCap,
  Wrench,
  Users,
  Projector,
  Wind,
  PenTool
} from 'lucide-react';

const ROOM_TYPES = [
  { value: 'classroom', label: 'Classroom', icon: GraduationCap, color: 'text-blue-600' },
  { value: 'laboratory', label: 'Laboratory', icon: FlaskConical, color: 'text-purple-600' },
  { value: 'tutorial_room', label: 'Tutorial Room', icon: Users, color: 'text-green-600' },
  { value: 'workshop', label: 'Workshop', icon: Wrench, color: 'text-orange-600' },
  { value: 'drawing_hall', label: 'Drawing Hall', icon: PenTool, color: 'text-teal-600' },
];

export default function InfrastructurePage() {
  const { user } = useAuth();
  const { departments: dynamicBranches } = useDepartments();
  const [infrastructure, setInfrastructure] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [editingItem, setEditingItem] = useState(null);
  const [filterType, setFilterType] = useState('all');

  const [formData, setFormData] = useState({
    name: '',
    room_type: 'classroom',
    building: '',
    floor: '',
    capacity: '60',
    has_projector: false,
    has_ac: false,
    department: '',
  });

  useEffect(() => {
    fetchInfrastructure();
  }, [filterType]);

  const fetchInfrastructure = async () => {
    try {
      const params = {};
      if (filterType !== 'all') params.room_type = filterType;
      const response = await infrastructureAPI.getAll(params);
      setInfrastructure(response.data);
    } catch (error) {
      toast.error('Failed to fetch infrastructure');
    } finally {
      setLoading(false);
    }
  };

  const resetForm = () => {
    setFormData({
      name: '',
      room_type: 'classroom',
      building: '',
      floor: '',
      capacity: '60',
      has_projector: false,
      has_ac: false,
      department: user?.role === 'hod' ? user.department : '',
    });
    setEditingItem(null);
  };

  const handleEdit = (item) => {
    setEditingItem(item);
    setFormData({
      name: item.name,
      room_type: item.room_type,
      building: item.building || '',
      floor: item.floor?.toString() || '',
      capacity: item.capacity.toString(),
      has_projector: item.has_projector,
      has_ac: item.has_ac,
      department: item.department || '',
    });
    setIsDialogOpen(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);

    try {
      const data = {
        name: formData.name,
        room_type: formData.room_type,
        building: formData.building || null,
        floor: formData.floor ? parseInt(formData.floor) : null,
        capacity: parseInt(formData.capacity),
        has_projector: formData.has_projector,
        has_ac: formData.has_ac,
        department: formData.department || null,
      };

      if (editingItem) {
        await infrastructureAPI.update(editingItem.id, data);
        toast.success('Infrastructure updated successfully');
      } else {
        await infrastructureAPI.create(data);
        toast.success('Infrastructure added successfully');
      }

      setIsDialogOpen(false);
      resetForm();
      fetchInfrastructure();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to save infrastructure');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Are you sure you want to delete this room?')) return;

    try {
      await infrastructureAPI.delete(id);
      toast.success('Infrastructure deleted successfully');
      fetchInfrastructure();
    } catch (error) {
      toast.error('Failed to delete infrastructure');
    }
  };

  const getRoomTypeConfig = (type) => {
    return ROOM_TYPES.find(t => t.value === type) || ROOM_TYPES[0];
  };

  // Group by room type
  const groupedInfra = infrastructure.reduce((acc, item) => {
    if (!acc[item.room_type]) acc[item.room_type] = [];
    acc[item.room_type].push(item);
    return acc;
  }, {});

  return (
    <div className="space-y-6 animate-fade-in" data-testid="infrastructure-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-heading text-2xl font-bold text-stone-800">Infrastructure Management</h1>
          <p className="text-stone-500">Manage classrooms, laboratories, tutorial rooms, and workshops</p>
        </div>

        <Dialog open={isDialogOpen} onOpenChange={(open) => { setIsDialogOpen(open); if (!open) resetForm(); }}>
          <DialogTrigger asChild>
            <Button className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="add-room-btn">
              <Plus className="h-4 w-4 mr-2" />
              Add Room
            </Button>
          </DialogTrigger>
          <DialogContent className="max-w-lg">
            <DialogHeader>
              <DialogTitle className="font-heading">
                {editingItem ? 'Edit Room' : 'Add New Room'}
              </DialogTitle>
            </DialogHeader>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="col-span-2">
                  <Label>Room Name</Label>
                  <Input
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    placeholder="e.g., Room 101, Computer Lab 1"
                    data-testid="room-name-input"
                    required
                  />
                </div>
                
                <div>
                  <Label>Room Type</Label>
                  <Select
                    value={formData.room_type}
                    onValueChange={(value) => setFormData({ ...formData, room_type: value })}
                  >
                    <SelectTrigger data-testid="room-type-select">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {ROOM_TYPES.map((type) => (
                        <SelectItem key={type.value} value={type.value}>
                          <div className="flex items-center gap-2">
                            <type.icon className={`h-4 w-4 ${type.color}`} />
                            {type.label}
                          </div>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                
                <div>
                  <Label>Capacity</Label>
                  <Input
                    type="number"
                    min="1"
                    value={formData.capacity}
                    onChange={(e) => setFormData({ ...formData, capacity: e.target.value })}
                    data-testid="room-capacity-input"
                    required
                  />
                </div>
                
                <div>
                  <Label>Building</Label>
                  <Input
                    value={formData.building}
                    onChange={(e) => setFormData({ ...formData, building: e.target.value })}
                    placeholder="e.g., Main Building"
                    data-testid="room-building-input"
                  />
                </div>
                
                <div>
                  <Label>Floor</Label>
                  <Input
                    type="number"
                    min="0"
                    value={formData.floor}
                    onChange={(e) => setFormData({ ...formData, floor: e.target.value })}
                    placeholder="e.g., 1"
                    data-testid="room-floor-input"
                  />
                </div>
                
                {/* Department - always show, auto-set for HOD */}
                <div className="col-span-2">
                  <Label>Department *</Label>
                  {user?.role === 'hod' ? (
                    <Input value={user.department} disabled className="bg-stone-100" />
                  ) : (
                    <Select
                      value={formData.department || "general"}
                      onValueChange={(value) => setFormData({ ...formData, department: value === "general" ? "" : value })}
                    >
                      <SelectTrigger data-testid="room-department-select">
                        <SelectValue placeholder="Select Department" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="general">General / Shared</SelectItem>
                        {dynamicBranches.map((branch) => (
                          <SelectItem key={branch.value} value={branch.value}>
                            {branch.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  )}
                </div>
                
                <div className="col-span-2 flex gap-6">
                  <div className="flex items-center gap-2">
                    <Checkbox
                      id="has_projector"
                      checked={formData.has_projector}
                      onCheckedChange={(checked) => setFormData({ ...formData, has_projector: checked })}
                    />
                    <Label htmlFor="has_projector" className="flex items-center gap-1 cursor-pointer">
                      <Projector className="h-4 w-4 text-stone-500" />
                      Has Projector
                    </Label>
                  </div>
                  <div className="flex items-center gap-2">
                    <Checkbox
                      id="has_ac"
                      checked={formData.has_ac}
                      onCheckedChange={(checked) => setFormData({ ...formData, has_ac: checked })}
                    />
                    <Label htmlFor="has_ac" className="flex items-center gap-1 cursor-pointer">
                      <Wind className="h-4 w-4 text-stone-500" />
                      Has AC
                    </Label>
                  </div>
                </div>
              </div>

              <Button
                type="submit"
                className="w-full bg-[#A81818] hover:bg-[#8B1414]"
                disabled={isSubmitting}
                data-testid="submit-room-btn"
              >
                {isSubmitting ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    {editingItem ? 'Updating...' : 'Adding...'}
                  </>
                ) : (
                  editingItem ? 'Update Room' : 'Add Room'
                )}
              </Button>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      {/* Filter */}
      <Card>
        <CardContent className="p-4">
          <div className="flex items-center gap-4">
            <Label className="text-sm text-stone-500">Filter by Type:</Label>
            <div className="flex flex-wrap gap-2">
              <Button
                variant={filterType === 'all' ? 'default' : 'outline'}
                size="sm"
                onClick={() => setFilterType('all')}
                className={filterType === 'all' ? 'bg-[#A81818]' : ''}
              >
                All ({infrastructure.length})
              </Button>
              {ROOM_TYPES.map((type) => {
                const count = infrastructure.filter(i => i.room_type === type.value).length;
                return (
                  <Button
                    key={type.value}
                    variant={filterType === type.value ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => setFilterType(type.value)}
                    className={filterType === type.value ? 'bg-[#A81818]' : ''}
                  >
                    <type.icon className={`h-4 w-4 mr-1 ${filterType === type.value ? 'text-white' : type.color}`} />
                    {type.label} ({count})
                  </Button>
                );
              })}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Infrastructure List */}
      {loading ? (
        <div className="flex items-center justify-center py-12">
          <div className="spinner"></div>
        </div>
      ) : infrastructure.length > 0 ? (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Building2 className="h-5 w-5 text-[#A81818]" />
              Rooms & Facilities ({infrastructure.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Room Name</TableHead>
                    <TableHead>Type</TableHead>
                    <TableHead>Building</TableHead>
                    <TableHead>Floor</TableHead>
                    <TableHead className="text-center">Capacity</TableHead>
                    <TableHead>Department</TableHead>
                    <TableHead>Facilities</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {infrastructure.map((item) => {
                    const typeConfig = getRoomTypeConfig(item.room_type);
                    return (
                      <TableRow key={item.id} className="table-row-hover">
                        <TableCell className="font-medium">{item.name}</TableCell>
                        <TableCell>
                          <div className="flex items-center gap-2">
                            <typeConfig.icon className={`h-4 w-4 ${typeConfig.color}`} />
                            <span className="text-sm">{typeConfig.label}</span>
                          </div>
                        </TableCell>
                        <TableCell>{item.building || '-'}</TableCell>
                        <TableCell>{item.floor !== null ? `Floor ${item.floor}` : '-'}</TableCell>
                        <TableCell className="text-center">{item.capacity}</TableCell>
                        <TableCell>{item.department || 'General'}</TableCell>
                        <TableCell>
                          <div className="flex gap-2">
                            {item.has_projector && (
                              <span className="text-xs px-2 py-1 bg-blue-100 text-blue-700 rounded">
                                Projector
                              </span>
                            )}
                            {item.has_ac && (
                              <span className="text-xs px-2 py-1 bg-green-100 text-green-700 rounded">
                                AC
                              </span>
                            )}
                          </div>
                        </TableCell>
                        <TableCell className="text-right">
                          <div className="flex justify-end gap-2">
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => handleEdit(item)}
                              data-testid={`edit-room-${item.id}`}
                            >
                              <Edit className="h-4 w-4" />
                            </Button>
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => handleDelete(item.id)}
                              className="text-red-600 hover:text-red-700 hover:bg-red-50"
                              data-testid={`delete-room-${item.id}`}
                            >
                              <Trash2 className="h-4 w-4" />
                            </Button>
                          </div>
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            </div>
          </CardContent>
        </Card>
      ) : (
        <Card>
          <CardContent className="py-12">
            <div className="text-center text-stone-500">
              <Building2 className="h-12 w-12 mx-auto mb-3 opacity-50" />
              <p>No infrastructure found</p>
              <p className="text-sm mt-1">Add rooms to get started</p>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
