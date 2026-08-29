import React, { useState, useEffect, useRef } from 'react';
import { useAuth } from '../context/AuthContext';
import { noticeAPI } from '../lib/api';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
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
import { Checkbox } from '../components/ui/checkbox';
import { BRANCHES } from '../lib/utils';
import { useDepartments } from '../hooks/useDepartments';
import { 
  Bell, 
  Plus, 
  Trash2, 
  Loader2, 
  AlertTriangle, 
  Info, 
  AlertCircle,
  Paperclip,
  FileText,
  Image,
  File,
  X,
  Download,
  Upload
} from 'lucide-react';

const AUDIENCE_OPTIONS = [
  { id: 'hod', label: 'HODs' },
  { id: 'lecturer', label: 'Lecturers' },
  { id: 'student', label: 'Students' },
  { id: 'parent', label: 'Parents' },
];

const PRIORITY_OPTIONS = [
  { value: 'normal', label: 'Normal', icon: Info, color: 'text-blue-600' },
  { value: 'important', label: 'Important', icon: AlertCircle, color: 'text-amber-600' },
  { value: 'urgent', label: 'Urgent', icon: AlertTriangle, color: 'text-red-600' },
];

const ALLOWED_FILE_TYPES = [
  'application/pdf',
  'application/msword',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  'image/jpeg',
  'image/jpg',
  'image/png',
  'image/gif',
  'image/webp',
];

const MAX_FILE_SIZE = 10 * 1024 * 1024; // 10MB

export default function NoticesPage() {
  const { user } = useAuth();
  const [notices, setNotices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [uploadingFiles, setUploadingFiles] = useState(false);
  const fileInputRef = useRef(null);

  const [formData, setFormData] = useState({
    title: '',
    content: '',
    target_audience: [],
    department: '',
    priority: 'normal',
    attachments: [],
  });

  useEffect(() => {
    fetchNotices();
  }, []);

  const fetchNotices = async () => {
    try {
      const response = await noticeAPI.getNotices();
      setNotices(response.data);
    } catch (error) {
      toast.error('Failed to fetch notices');
    } finally {
      setLoading(false);
    }
  };

  const handleAudienceChange = (audienceId, checked) => {
    setFormData((prev) => ({
      ...prev,
      target_audience: checked
        ? [...prev.target_audience, audienceId]
        : prev.target_audience.filter((a) => a !== audienceId),
    }));
  };

  const selectAllAudience = () => {
    setFormData((prev) => ({
      ...prev,
      target_audience: ['all'],
    }));
  };

  const handleFileSelect = async (e) => {
    const files = Array.from(e.target.files);
    if (files.length === 0) return;

    // Validate files
    const validFiles = [];
    for (const file of files) {
      if (!ALLOWED_FILE_TYPES.includes(file.type)) {
        toast.error(`${file.name}: File type not allowed. Use PDF, Word, or image files.`);
        continue;
      }
      if (file.size > MAX_FILE_SIZE) {
        toast.error(`${file.name}: File size exceeds 10MB limit.`);
        continue;
      }
      validFiles.push(file);
    }

    if (validFiles.length === 0) return;

    // Upload files
    setUploadingFiles(true);
    const uploadedAttachments = [];

    for (const file of validFiles) {
      try {
        const response = await noticeAPI.uploadAttachment(file);
        uploadedAttachments.push(response.data);
        toast.success(`${file.name} uploaded successfully`);
      } catch (error) {
        toast.error(`Failed to upload ${file.name}`);
      }
    }

    setFormData((prev) => ({
      ...prev,
      attachments: [...prev.attachments, ...uploadedAttachments],
    }));

    setUploadingFiles(false);
    // Reset file input
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const removeAttachment = (attachmentId) => {
    setFormData((prev) => ({
      ...prev,
      attachments: prev.attachments.filter((a) => a.id !== attachmentId),
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (formData.target_audience.length === 0) {
      toast.error('Please select at least one target audience');
      return;
    }

    setIsSubmitting(true);

    try {
      const data = {
        title: formData.title,
        content: formData.content,
        target_audience: formData.target_audience,
        department: formData.department && formData.department !== 'all' ? formData.department : null,
        priority: formData.priority,
        attachments: formData.attachments,
      };

      await noticeAPI.createNotice(data);

      toast.success('Notice published successfully!');
      setIsDialogOpen(false);
      setFormData({
        title: '',
        content: '',
        target_audience: [],
        department: '',
        priority: 'normal',
        attachments: [],
      });
      fetchNotices();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to publish notice');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDelete = async (noticeId) => {
    if (!window.confirm('Are you sure you want to delete this notice?')) return;

    try {
      await noticeAPI.deleteNotice(noticeId);
      toast.success('Notice deleted');
      fetchNotices();
    } catch (error) {
      toast.error('Failed to delete notice');
    }
  };

  const getPriorityBadge = (priority) => {
    const option = PRIORITY_OPTIONS.find((p) => p.value === priority);
    if (!option) return null;
    const Icon = option.icon;
    return (
      <span className={`inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium ${
        priority === 'urgent' ? 'bg-red-100 text-red-700' :
        priority === 'important' ? 'bg-amber-100 text-amber-700' :
        'bg-blue-100 text-blue-700'
      }`}>
        <Icon className="h-3 w-3" />
        {option.label}
      </span>
    );
  };

  const getAudienceText = (audience) => {
    if (audience.includes('all')) return 'All Users';
    return audience.map((a) => a.charAt(0).toUpperCase() + a.slice(1)).join(', ');
  };

  const getFileIcon = (fileType) => {
    switch (fileType) {
      case 'pdf':
        return <FileText className="h-4 w-4 text-red-500" />;
      case 'doc':
      case 'docx':
        return <FileText className="h-4 w-4 text-blue-500" />;
      case 'image':
        return <Image className="h-4 w-4 text-green-500" />;
      default:
        return <File className="h-4 w-4 text-stone-500" />;
    }
  };

  const formatFileSize = (bytes) => {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  };

  const canManage = ['principal', 'hod'].includes(user?.role);
  
  const { departments: dynamicBranches } = useDepartments();

  const availableBranches = user?.role === 'hod' 
    ? dynamicBranches.filter(b => b.value === user.department)
    : dynamicBranches;

  return (
    <div className="space-y-6 animate-fade-in" data-testid="notices-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="font-heading text-2xl font-bold text-stone-800">Notices</h1>
          <p className="text-stone-500">
            {canManage ? 'Create and manage notices for users' : 'View important notices from the administration'}
          </p>
        </div>

        {canManage && (
          <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
            <DialogTrigger asChild>
              <Button className="bg-[#A81818] hover:bg-[#8B1414]" data-testid="create-notice-btn">
                <Plus className="h-4 w-4 mr-2" />
                Create Notice
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-lg max-h-[90vh] overflow-y-auto">
              <DialogHeader>
                <DialogTitle className="font-heading">Create New Notice</DialogTitle>
              </DialogHeader>
              <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                  <Label>Title</Label>
                  <Input
                    value={formData.title}
                    onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                    placeholder="Notice title"
                    required
                    data-testid="notice-title-input"
                  />
                </div>
                <div>
                  <Label>Content</Label>
                  <Textarea
                    value={formData.content}
                    onChange={(e) => setFormData({ ...formData, content: e.target.value })}
                    placeholder="Write your notice content here..."
                    rows={4}
                    required
                    data-testid="notice-content-input"
                  />
                </div>

                {/* File Attachments Section */}
                <div>
                  <Label className="mb-2 block">Attachments (Optional)</Label>
                  <div className="border-2 border-dashed border-stone-200 rounded-lg p-4 hover:border-stone-300 transition-colors">
                    <input
                      type="file"
                      ref={fileInputRef}
                      onChange={handleFileSelect}
                      multiple
                      accept=".pdf,.doc,.docx,.jpg,.jpeg,.png,.gif,.webp"
                      className="hidden"
                      data-testid="file-input"
                    />
                    <div className="text-center">
                      <Upload className="h-8 w-8 mx-auto text-stone-400 mb-2" />
                      <Button
                        type="button"
                        variant="outline"
                        onClick={() => fileInputRef.current?.click()}
                        disabled={uploadingFiles}
                        className="mb-2"
                        data-testid="upload-btn"
                      >
                        {uploadingFiles ? (
                          <>
                            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                            Uploading...
                          </>
                        ) : (
                          <>
                            <Paperclip className="mr-2 h-4 w-4" />
                            Choose Files
                          </>
                        )}
                      </Button>
                      <p className="text-xs text-stone-500">
                        PDF, Word documents, or images (max 10MB each)
                      </p>
                    </div>
                  </div>

                  {/* Attached Files List */}
                  {formData.attachments.length > 0 && (
                    <div className="mt-3 space-y-2">
                      {formData.attachments.map((attachment) => (
                        <div
                          key={attachment.id}
                          className="flex items-center justify-between p-2 bg-stone-50 rounded-lg"
                        >
                          <div className="flex items-center gap-2 min-w-0">
                            {getFileIcon(attachment.file_type)}
                            <span className="text-sm truncate">{attachment.original_filename}</span>
                            <span className="text-xs text-stone-400">
                              ({formatFileSize(attachment.file_size)})
                            </span>
                          </div>
                          <Button
                            type="button"
                            variant="ghost"
                            size="sm"
                            onClick={() => removeAttachment(attachment.id)}
                            className="text-red-500 hover:text-red-700 hover:bg-red-50 flex-shrink-0"
                          >
                            <X className="h-4 w-4" />
                          </Button>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <div>
                  <Label className="mb-2 block">Target Audience</Label>
                  <div className="space-y-2">
                    <div className="flex items-center space-x-2">
                      <Checkbox
                        id="all"
                        checked={formData.target_audience.includes('all')}
                        onCheckedChange={(checked) => {
                          if (checked) {
                            selectAllAudience();
                          } else {
                            setFormData((prev) => ({ ...prev, target_audience: [] }));
                          }
                        }}
                      />
                      <label htmlFor="all" className="text-sm font-medium">All Users</label>
                    </div>
                    {!formData.target_audience.includes('all') && (
                      <div className="grid grid-cols-2 gap-2 ml-4">
                        {AUDIENCE_OPTIONS.map((option) => (
                          <div key={option.id} className="flex items-center space-x-2">
                            <Checkbox
                              id={option.id}
                              checked={formData.target_audience.includes(option.id)}
                              onCheckedChange={(checked) => handleAudienceChange(option.id, checked)}
                            />
                            <label htmlFor={option.id} className="text-sm">{option.label}</label>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
                {user?.role === 'principal' && (
                  <div>
                    <Label>Department (Optional)</Label>
                    <Select
                      value={formData.department}
                      onValueChange={(value) => setFormData({ ...formData, department: value })}
                    >
                      <SelectTrigger data-testid="notice-dept-select">
                        <SelectValue placeholder="All Departments" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="all">All Departments</SelectItem>
                        {availableBranches.map((branch) => (
                          <SelectItem key={branch.value} value={branch.value}>
                            {branch.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                )}
                <div>
                  <Label>Priority</Label>
                  <Select
                    value={formData.priority}
                    onValueChange={(value) => setFormData({ ...formData, priority: value })}
                  >
                    <SelectTrigger data-testid="notice-priority-select">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {PRIORITY_OPTIONS.map((option) => (
                        <SelectItem key={option.value} value={option.value}>
                          <div className="flex items-center gap-2">
                            <option.icon className={`h-4 w-4 ${option.color}`} />
                            {option.label}
                          </div>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <Button
                  type="submit"
                  className="w-full bg-[#A81818] hover:bg-[#8B1414]"
                  disabled={isSubmitting || uploadingFiles}
                  data-testid="submit-notice-btn"
                >
                  {isSubmitting ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Publishing...
                    </>
                  ) : (
                    <>
                      <Bell className="mr-2 h-4 w-4" />
                      Publish Notice
                    </>
                  )}
                </Button>
              </form>
            </DialogContent>
          </Dialog>
        )}
      </div>

      {/* Notices List */}
      {loading ? (
        <div className="flex items-center justify-center py-12">
          <div className="spinner"></div>
        </div>
      ) : notices.length > 0 ? (
        <div className="space-y-4">
          {notices.map((notice) => (
            <Card key={notice.id} className={`border-l-4 ${
              notice.priority === 'urgent' ? 'border-l-red-500' :
              notice.priority === 'important' ? 'border-l-amber-500' :
              'border-l-blue-500'
            }`}>
              <CardHeader className="pb-2">
                <div className="flex items-start justify-between gap-4">
                  <div className="flex-1">
                    <CardTitle className="text-lg font-semibold">{notice.title}</CardTitle>
                    <div className="flex flex-wrap items-center gap-2 mt-2">
                      {getPriorityBadge(notice.priority)}
                      <span className="text-xs text-stone-500">
                        To: {getAudienceText(notice.target_audience)}
                      </span>
                      {notice.department && (
                        <span className="text-xs text-stone-500">
                          • {notice.department} Dept
                        </span>
                      )}
                      {notice.attachments?.length > 0 && (
                        <span className="text-xs text-stone-500 flex items-center gap-1">
                          <Paperclip className="h-3 w-3" />
                          {notice.attachments.length} attachment{notice.attachments.length > 1 ? 's' : ''}
                        </span>
                      )}
                    </div>
                  </div>
                  {canManage && (
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleDelete(notice.id)}
                      className="text-red-600 hover:text-red-700 hover:bg-red-50"
                      data-testid={`delete-notice-${notice.id}`}
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  )}
                </div>
              </CardHeader>
              <CardContent>
                <p className="text-stone-600 whitespace-pre-wrap">{notice.content}</p>
                
                {/* Attachments Display */}
                {notice.attachments?.length > 0 && (
                  <div className="mt-4 pt-4 border-t border-stone-100">
                    <p className="text-sm font-medium text-stone-700 mb-2 flex items-center gap-2">
                      <Paperclip className="h-4 w-4" />
                      Attachments
                    </p>
                    <div className="flex flex-wrap gap-2">
                      {notice.attachments.map((attachment) => (
                        <a
                          key={attachment.id}
                          href={noticeAPI.getAttachmentUrl(attachment.filename)}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="flex items-center gap-2 px-3 py-2 bg-stone-50 hover:bg-stone-100 rounded-lg transition-colors group"
                          data-testid={`attachment-${attachment.id}`}
                        >
                          {getFileIcon(attachment.file_type)}
                          <span className="text-sm text-stone-700 max-w-[150px] truncate">
                            {attachment.original_filename}
                          </span>
                          <Download className="h-3 w-3 text-stone-400 group-hover:text-stone-600" />
                        </a>
                      ))}
                    </div>
                  </div>
                )}

                <div className="flex items-center justify-between mt-4 pt-4 border-t border-stone-100">
                  <span className="text-sm text-stone-500">
                    Posted by {notice.created_by_name}
                  </span>
                  <span className="text-sm text-stone-400">
                    {new Date(notice.created_at).toLocaleDateString('en-IN', {
                      day: '2-digit',
                      month: 'short',
                      year: 'numeric',
                      hour: '2-digit',
                      minute: '2-digit',
                    })}
                  </span>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        <Card>
          <CardContent className="py-12">
            <div className="text-center text-stone-500">
              <Bell className="h-12 w-12 mx-auto mb-3 opacity-50" />
              <p>No notices found</p>
              {canManage && <p className="text-sm mt-1">Create a notice to get started</p>}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
