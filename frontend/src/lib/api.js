import axios from 'axios';

//const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
 const BACKEND_URL = "http://127.0.0.1:8000";
 console.log("Local Url",BACKEND_URL);
const API_BASE = `${BACKEND_URL}/api`;

// Create axios instance
const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token and vertical context to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('sgi_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  // Super Admin vertical context
  const verticalId = localStorage.getItem('sgi_selected_vertical');
  if (verticalId) {
    config.headers['X-Vertical-ID'] = verticalId;
  }
  return config;
});

// Handle auth errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('sgi_token');
      localStorage.removeItem('sgi_user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);


// Verticals & Academic Config API (public - no auth needed)
export const verticalsAPI = {
  getActive: () => api.get('/verticals/active'),
  getAll: () => api.get('/verticals'),
  create: (data) => api.post('/verticals', data),
  update: (id, data) => api.put(`/verticals/${id}`, data),
  delete: (id) => api.delete(`/verticals/${id}`),
};

export const instituteAdminAPI = {
  getAdmins: () => api.get('/institute-admins'),
  createAdmin: (data) => api.post('/institute-admins', data),
  updateAdmin: (id, data) => api.put(`/institute-admins/${id}`, data),
  deleteAdmin: (id) => api.delete(`/institute-admins/${id}`),
  getDepartments: () => api.get('/institute/departments'),
  createDepartment: (data) => api.post('/institute/departments', data),
  updateDepartment: (id, data) => api.put(`/institute/departments/${id}`, data),
  deleteDepartment: (id) => api.delete(`/institute/departments/${id}`),
  getHods: () => api.get('/institute/hods'),
  createHod: (data) => api.post('/institute/hods', data),
  updateHod: (id, data) => api.put(`/institute/hods/${id}`, data),
  deleteHod: (id) => api.delete(`/institute/hods/${id}`),
  getMyDepartments: () => api.get('/institute/departments/my'),
};

export const academicConfigAPI = {
  get: () => api.get('/config/academic'),
  update: (data) => api.put('/config/academic', data),
};

export const executiveAPI = {
  getAllVerticalsSummary: () => api.get('/executive/all-verticals-summary'),
  getVerticalStats: (verticalId, date) => api.get(`/executive/vertical-stats/${verticalId}`, { params: date ? { date } : {} }),
  getAttendanceTrends: (verticalId, days = 7) => api.get(`/executive/attendance-trends/${verticalId}?days=${days}`),
  getStaffTracking: (verticalId) => api.get(`/executive/staff-tracking/${verticalId}`),
  getClassAttendance: (verticalId, date) => api.get(`/executive/class-attendance/${verticalId}`, { params: date ? { date } : {} }),
  getClassAttendanceDetail: (params) => api.get('/executive/class-attendance-detail', { params }),
  getSyllabusOverview: (verticalId) => api.get(`/executive/syllabus-overview/${verticalId}`),
  getDefaulterStaff: (verticalId, days = 7) => api.get(`/executive/defaulter-staff/${verticalId}?days=${days}`),
  getAIInsights: (verticalId) => api.get(`/executive/ai-insights/${verticalId}`),
  backupVertical: (verticalId) => api.get(`/executive/backup/${verticalId}`, { responseType: 'blob' }),
  backupVerticalCSV: (verticalId) => api.get(`/executive/backup-csv/${verticalId}`, { responseType: 'blob' }),
  resetVertical: (verticalId, data) => api.post(`/executive/reset/${verticalId}`, data),
  getOrphanedData: () => api.get('/executive/orphaned-data'),
  getOrphanedDataDetails: () => api.get('/executive/orphaned-data/details'),
  relinkOrphanedData: (data) => api.post('/executive/orphaned-data/relink', data),
  cleanupOrphanedData: (data) => api.post('/executive/cleanup-orphaned', data),
};

// Auth APIs
export const authAPI = {
  login: (credentials) => api.post('/auth/login', credentials),
  register: (userData) => api.post('/auth/register', userData),
  getMe: () => api.get('/auth/me'),
  forgotPassword: (data) => api.post('/auth/forgot-password', data),
  resetPassword: (data) => api.post('/auth/reset-password', data),
  changePassword: (data) => api.post('/auth/change-password', data),
};

// User APIs
export const userAPI = {
  getUsers: (params) => api.get('/users', { params }),
  getUser: (id) => api.get(`/users/${id}`),
  updateUser: (id, data) => api.put(`/users/${id}`, data),
  deleteUser: (id) => api.delete(`/users/${id}`),
  purgeStudents: (data) => api.post('/students/purge', data),
  bulkUpdateBatches: (data) => api.post('/students/batches/bulk-update', data),
};

// Student Bulk Upload APIs
export const studentAPI = {
  downloadTemplate: () => {
    const token = localStorage.getItem('sgi_token');
    return fetch(`${API_BASE}/students/template`, {
      headers: { Authorization: `Bearer ${token}` },
    }).then(res => res.blob());
  },
  bulkUpload: (file, overwrite = false) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('overwrite', overwrite);
    return api.post('/students/bulk-upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
};

// Lecturer Bulk Upload APIs
export const lecturerBulkAPI = {
  downloadTemplate: () => {
    const token = localStorage.getItem('sgi_token');
    return fetch(`${API_BASE}/lecturers/template`, {
      headers: { Authorization: `Bearer ${token}` },
    }).then(res => res.blob());
  },
  bulkUpload: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/lecturers/bulk-upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
};

// Subject Bulk Upload APIs
export const subjectBulkAPI = {
  downloadTemplate: () => {
    const token = localStorage.getItem('sgi_token');
    return fetch(`${API_BASE}/subjects/template`, {
      headers: { Authorization: `Bearer ${token}` },
    }).then(res => res.blob());
  },
  bulkUpload: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/subjects/bulk-upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
};

// Admin User Management APIs
export const adminAPI = {
  createUser: (data) => api.post('/admin/create-user', data),
  getManagedUsers: () => api.get('/admin/managed-users'),
  resetPassword: (userId) => api.post(`/admin/reset-password/${userId}`),
  deleteUser: (userId) => api.delete(`/admin/delete-user/${userId}`),
};

// HOD Staff Management APIs
export const hodStaffAPI = {
  resetStaffPassword: (userId) => api.post(`/hod/reset-staff-password/${userId}`),
  updateStaff: (userId, data) => api.put(`/hod/update-staff/${userId}`, data),
  addSharedStaff: (email) => api.post('/hod/shared-staff', { email }),
  removeSharedStaff: (lecturerId) => api.delete(`/hod/shared-staff/${lecturerId}`),
};

// HOD Student/Parent Account Management APIs
export const hodAccountAPI = {
  generateAccounts: (data) => api.post('/hod/generate-accounts', data),
  getAccountsStatus: (params) => api.get('/hod/accounts-status', { params }),
  getCredentials: (params) => api.get('/hod/student-credentials', { params }),
  downloadCredentials: (params) => {
    const token = localStorage.getItem('sgi_token');
    const query = new URLSearchParams(params).toString();
    return fetch(`${API_BASE}/hod/download-credentials?${query}`, {
      headers: { Authorization: `Bearer ${token}` },
    }).then(res => res.blob());
  },
  bulkResetPasswords: (userIds) => api.post('/hod/bulk-reset-passwords', { user_ids: userIds }),
  bulkDeleteAccounts: (userIds) => api.post('/hod/bulk-delete-accounts', { user_ids: userIds }),
  updateStudentAccount: (userId, data) => api.put(`/hod/update-student-account/${userId}`, data),
};

// Class APIs
export const classAPI = {
  getClasses: (params) => api.get('/classes', { params }),
  getClass: (id) => api.get(`/classes/${id}`),
  createClass: (data) => api.post('/classes', data),
  deleteClass: (id) => api.delete(`/classes/${id}`),
  addSubject: (classId, data) => api.post(`/classes/${classId}/subjects`, data),
  updateCoordinator: (classId, coordinatorId) => api.put(`/classes/${classId}/coordinator`, null, { params: { coordinator_id: coordinatorId } }),
  getBatchCount: (params) => api.get('/classes/batch-count', { params }),
  updateBatchCount: (classId, batchCount) => api.put(`/classes/${classId}/batch-count`, null, { params: { batch_count: batchCount } }),
};

// Subject APIs
export const subjectAPI = {
  getSubjects: (params) => api.get('/subjects', { params }),
  createSubject: (data) => api.post('/subjects', data),
  deleteSubject: (id) => api.delete(`/subjects/${id}`),
};

// Class Batch APIs (batches are per class, applicable to all subjects and mentor management)
export const classBatchAPI = {
  getAll: (params) => api.get('/class-batches', { params }),
  create: (data) => api.post('/class-batches', data),
  delete: (id) => api.delete(`/class-batches/${id}`),
  getAvailableStudents: (classId) => api.get('/class-batches/available-students', { params: { class_id: classId } }),
  autoCreate: (classId, batchSize) => api.post('/class-batches/auto-create', null, { params: { class_id: classId, batch_size: batchSize } }),
};

// Mentor Meeting APIs
export const mentorMeetingAPI = {
  getAll: (params) => api.get('/mentor-meetings', { params }),
  create: (data) => api.post('/mentor-meetings', data),
  delete: (id) => api.delete(`/mentor-meetings/${id}`),
};

// Lecturer Dashboard API
export const lecturerAPI = {
  getDashboardInfo: () => api.get('/lecturer/dashboard-info'),
  getDepartmentLecturers: () => api.get('/lecturers/department'),
  getTodaySchedule: () => api.get('/lecturer/today-schedule'),
  getCurrentClass: () => api.get('/lecturer/current-class'),
  getComprehensiveReport: (params) => api.get('/reports/lecturer/comprehensive', { params }),
  exportReport: async (params) => {
    const response = await api.get('/reports/lecturer/export', { params, responseType: 'blob' });
    return response.data;
  },
};

// HOD Detailed Attendance Analysis API
export const hodReportsAPI = {
  getDetailedAnalysis: (params) => api.get('/reports/hod/detailed-analysis', { params }),
  getDatewiseSubjectAttendance: (params) => api.get('/reports/datewise-subject-attendance', { params }),
  getDaywiseRegister: (params) => api.get('/reports/daywise-register', { params }),
  exportDaywiseRegister: async (params) => {
    const response = await api.get('/reports/daywise-register/export', { params, responseType: 'blob' });
    return response.data;
  },
  exportMonthlyReport: async (params) => {
    const token = localStorage.getItem('sgi_token');
    const queryString = new URLSearchParams(params).toString();
    return fetch(`${API_BASE}/reports/monthly-attendance/export?${queryString}`, {
      headers: { Authorization: `Bearer ${token}` },
    }).then(res => res.blob());
  },
};

// Student/Parent Reports API
export const studentReportsAPI = {
  getComprehensiveReport: (params) => api.get('/reports/student/comprehensive', { params }),
  exportReport: async (params) => {
    const response = await api.get('/reports/student/export', { params, responseType: 'blob' });
    return response.data;
  },
};

// Granular Reports API
export const granularReportsAPI = {
  getDateWise: (params) => api.get('/reports/granular/date-wise', { params }),
  getStudentDetails: (studentId, params) => api.get(`/reports/granular/student-details/${studentId}`, { params }),
};

// Helpdesk Contacts API
export const helpdeskAPI = {
  getContacts: () => api.get('/helpdesk-contacts'),
  updateContacts: (contacts) => api.put('/helpdesk-contacts', contacts),
  getDepartmentContacts: (branch) => api.get(`/department-contacts/${branch}`),
};

// Infrastructure APIs
export const infrastructureAPI = {
  getAll: (params) => api.get('/infrastructure', { params }),
  getById: (id) => api.get(`/infrastructure/${id}`),
  create: (data) => api.post('/infrastructure', data),
  update: (id, data) => api.put(`/infrastructure/${id}`, data),
  delete: (id) => api.delete(`/infrastructure/${id}`),
};

// Lecture Adjustment APIs
export const lectureAdjustmentAPI = {
  getAll: (params) => api.get('/lecture-adjustments', { params }),
  create: (data) => api.post('/lecture-adjustments', data),
  // Multi-level approval workflow
  substituteApprove: (id, data) => api.post(`/lecture-adjustments/${id}/substitute-approval`, data),
  hodApprove: (id, data) => api.post(`/lecture-adjustments/${id}/hod-approval`, data),
  delete: (id) => api.delete(`/lecture-adjustments/${id}`),
};

// Notifications API
export const notificationAPI = {
  getAll: () => api.get('/notifications'),
  markRead: (id) => api.put(`/notifications/${id}/read`),
};

// Special Events APIs
export const specialEventsAPI = {
  getAll: (params) => api.get('/special-events', { params }),
  getById: (id) => api.get(`/special-events/${id}`),
  create: (data) => api.post('/special-events', data),
  delete: (id) => api.delete(`/special-events/${id}`),
  uploadPhoto: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/special-events/upload-photo', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
  },
  getPhotoUrl: (filename) => `${BACKEND_URL}/api/special-events/photo/${filename}`,
};

// Timetable APIs
export const timetableAPI = {
  getTimetable: (params) => api.get('/timetable', { params }),
  getEffective: (params) => api.get('/timetable/effective', { params }),
  createSlot: (data) => api.post('/timetable', data),
  deleteSlot: (id) => api.delete(`/timetable/${id}`),
  // Lock/Unlock timetable
  getLockStatus: (params) => api.get('/timetable/lock-status', { params }),
  setLockStatus: (data) => api.post('/timetable/lock', data),
  // Lecturer personal timetable
  getLecturerPersonal: () => api.get('/timetable/lecturer-personal'),
};

// Attendance APIs
export const attendanceAPI = {
  getAttendance: (params) => api.get('/attendance', { params }),
  markBulkAttendance: (data) => api.post('/attendance/bulk', data),
  getStudentsForAttendance: (params) => api.get('/attendance/students', { params }),
  getStudentSummary: () => api.get('/student/attendance-summary'),
  getEditRequests: (params) => api.get('/attendance/edit-requests', { params }),
  createEditRequest: (data) => api.post('/attendance/edit-requests', data),
  decideEditRequest: (id, approve) => api.post(`/attendance/edit-requests/${id}/decision`, { approve }),
  getMyRegister: (days = 30) => api.get('/attendance/my-register', { params: { days } }),
};

// Marks APIs
export const marksAPI = {
  getMarks: (params) => api.get('/marks', { params }),
  updateBulkMarks: (data) => api.post('/marks/bulk', data),
  getStudentsForMarks: (params) => api.get('/marks/students', { params }),
};

// Test APIs (New dynamic test system)
export const testAPI = {
  getTests: (params) => api.get('/tests', { params }),
  getTest: (id) => api.get(`/tests/${id}`),
  createTest: (data) => api.post('/tests', data),
  saveMarks: (testId, data) => api.post(`/tests/${testId}/marks`, data),
  finalizeTest: (testId) => api.post(`/tests/${testId}/finalize`),
  deleteTest: (id) => api.delete(`/tests/${id}`),
  getReportPDF: (testId) => {
    const token = localStorage.getItem('sgi_token');
    return fetch(`${API_BASE}/tests/${testId}/report/pdf`, {
      headers: { Authorization: `Bearer ${token}` },
    }).then(res => res.blob());
  },
  getReportWord: (testId) => {
    const token = localStorage.getItem('sgi_token');
    return fetch(`${API_BASE}/tests/${testId}/report/word`, {
      headers: { Authorization: `Bearer ${token}` },
    }).then(res => res.blob());
  },
};

// Dashboard APIs
export const dashboardAPI = {
  getStats: () => api.get('/dashboard/stats'),
  getAttendanceReport: (params) => api.get('/reports/attendance', { params }),
};

// Profile APIs
export const profileAPI = {
  getProfile: () => api.get('/profile'),
  updateProfile: (data) => api.put('/profile', data),
  changePassword: (data) => api.post('/auth/change-password', data),
  completeProfile: (data) => api.post('/auth/complete-profile', data),
};

// Alerts APIs
export const alertsAPI = {
  getLowAttendance: (params) => api.get('/alerts/low-attendance', { params }),
};

// Report Export APIs
export const reportAPI = {
  exportAttendance: (params, format = 'pdf') => {
    const token = localStorage.getItem('sgi_token');
    const queryParams = new URLSearchParams({ ...params, format }).toString();
    return fetch(`${API_BASE}/reports/attendance/export?${queryParams}`, {
      headers: { Authorization: `Bearer ${token}` },
    }).then(res => res.blob());
  },
};

// Voice Notification APIs
export const voiceAPI = {
  getSettings: () => api.get('/voice-notifications/settings'),
  updateSettings: (data) => api.put('/voice-notifications/settings', data),
  getCalls: (params) => api.get('/voice-notifications/calls', { params }),
  deleteCall: (id) => api.delete(`/voice-notifications/calls/${id}`),
  triggerAbsenceCalls: (date) => api.post('/voice-notifications/trigger-absence-calls', null, { params: { date } }),
  triggerAttendanceReminder: (slotId) => api.post('/voice-notifications/trigger-attendance-reminder', null, { params: { slot_id: slotId } }),
  getPendingReminders: () => api.get('/voice-notifications/pending-reminders'),
  getAbsentToday: () => api.get('/voice-notifications/absent-today'),
};

// Invite APIs
export const inviteAPI = {
  getInvites: (params) => api.get('/invites', { params }),
  createInvite: (data) => api.post('/invites', data),
  validateInvite: (code) => api.get(`/invites/validate/${code}`),
  registerViaInvite: (data) => api.post('/invites/register', data),
  deleteInvite: (id) => api.delete(`/invites/${id}`),
};

// Notice APIs
export const noticeAPI = {
  getNotices: () => api.get('/notices'),
  createNotice: (data) => api.post('/notices', data),
  markAsRead: (id) => api.post(`/notices/${id}/read`),
  deleteNotice: (id) => api.delete(`/notices/${id}`),
  uploadAttachment: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/notices/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
  },
  getAttachmentUrl: (filename) => `${BACKEND_URL}/api/notices/attachment/${filename}`,
};

// Mentor-Mentee APIs
export const mentorAPI = {
  getBatches: (params) => api.get('/mentor-batches', { params }),
  getBatch: (id) => api.get(`/mentor-batches/${id}`),
  createBatch: (data) => api.post('/mentor-batches', data),
  updateBatch: (id, data) => api.put(`/mentor-batches/${id}`, data),
  deleteBatch: (id) => api.delete(`/mentor-batches/${id}`),
  getMyMentor: () => api.get('/my-mentor'),
  getAvailableStudents: (params) => api.get('/available-students-for-mentor', { params }),
  getMyMentor: () => api.get('/my-mentor'),
};

// Staff Compliance API
export const staffComplianceAPI = {
  get: (params) => api.get('/staff-attendance-compliance', { params }),
};

// Staff Accountability API (dept-wise login + attendance filling)
export const staffAccountabilityAPI = {
  get: () => api.get('/staff-accountability'),
};

// Internal Academic Monitoring (IAM) API
export const iamAPI = {
  getMyRole: () => api.get('/iam/my-role'),
  getCoordinators: () => api.get('/iam/coordinators'),
  assignCoordinator: (data) => api.post('/iam/coordinators', data),
  removeCoordinator: (id) => api.delete(`/iam/coordinators/${id}`),
  getChecklist: () => api.get('/iam/checklist'),
  addChecklistItem: (data) => api.post('/iam/checklist', data),
  updateChecklistItem: (id, data) => api.put(`/iam/checklist/${id}`, data),
  deleteChecklistItem: (id) => api.delete(`/iam/checklist/${id}`),
  getStaffSubjects: (department) => api.get('/iam/staff-subjects', { params: { department } }),
  saveReview: (data) => api.post('/iam/reviews', data),
  getReviews: (params) => api.get('/iam/reviews', { params }),
  getReview: (id) => api.get(`/iam/reviews/${id}`),
  getAssignments: (params) => api.get('/iam/assignments', { params }),
  saveAssignment: (data) => api.post('/iam/assignments', data),
  deleteAssignment: (id) => api.delete(`/iam/assignments/${id}`),
};

// Seed API
export const seedAPI = {
  seed: () => api.post('/seed'),
};

// Syllabus API
export const syllabusAPI = {
  createPlan: (data) => api.post('/syllabus/plans', data),
  getPlans: (params) => api.get('/syllabus/plans', { params }),
  getPlan: (id) => api.get(`/syllabus/plans/${id}`),
  updatePlan: (id, data) => api.put(`/syllabus/plans/${id}`, data),
  deletePlan: (id) => api.delete(`/syllabus/plans/${id}`),
  getDashboardOverview: (params) => api.get('/syllabus/dashboard-overview', { params }),
  getCompletionReport: (params) => api.get('/syllabus/completion-report', { params }),
  downloadTemplate: (id) => {
    const token = localStorage.getItem('sgi_token');
    return fetch(`${API_BASE}/syllabus/template/${id}`, {
      headers: { Authorization: `Bearer ${token}` },
    }).then(res => res.blob());
  },
  uploadTemplate: (id, file) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post(`/syllabus/plans/${id}/upload`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  markCoverage: (data) => api.post('/syllabus/coverage', data),
  getCoverageHistory: (planId) => api.get(`/syllabus/coverage/${planId}`),
  getAnalytics: (params) => api.get('/syllabus/analytics', { params }),
  downloadReport: (params) => {
    const token = localStorage.getItem('sgi_token');
    const query = new URLSearchParams(params).toString();
    return fetch(`${API_BASE}/syllabus/report/download?${query}`, {
      headers: { Authorization: `Bearer ${token}` },
    }).then(res => res.blob());
  },
};

// Feedback API
export const feedbackAPI = {
  getConfig: () => api.get('/feedback/config'),
  updateQuestions: (data) => api.put('/feedback/config/questions', data),
  lockQuestions: () => api.post('/feedback/config/lock'),
  unlockQuestions: () => api.post('/feedback/config/unlock'),
  startFeedback: (data) => api.post('/feedback/config/start', data),
  stopFeedback: () => api.post('/feedback/config/stop'),
  releaseFeedback: () => api.post('/feedback/config/release'),
  unreleaseFeedback: () => api.post('/feedback/config/unrelease'),
  updateAttendanceCriteria: (data) => api.put('/feedback/config/attendance-criteria', data),
  getStudentSubjects: () => api.get('/feedback/student-subjects'),
  submitFeedback: (data) => api.post('/feedback/submit', data),
  getLecturerReport: () => api.get('/feedback/lecturer-report'),
  getHodDepartmentReport: () => api.get('/feedback/hod-department-report'),
  getComments: (params) => api.get('/feedback/comments', { params }),
  getAnalytics: (params) => api.get('/feedback/analytics', { params }),
  getPrincipalAnalytics: (params) => api.get('/feedback/principal-analytics', { params }),
  clearAllFeedback: () => api.delete('/feedback/clear-all'),
};



export default api;
