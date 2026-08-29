import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Toaster } from 'sonner';
import { AuthProvider, useAuth } from './context/AuthContext';
import LoginPage from './pages/LoginPage';
import JoinPage from './pages/JoinPage';
import ForgotPasswordPage from './pages/ForgotPasswordPage';
import DashboardLayout from './components/layout/DashboardLayout';
import PrincipalDashboard from './pages/PrincipalDashboard';
import InstituteAdminDashboard from './pages/InstituteAdminDashboard';
import HODDashboard from './pages/HODDashboard';
import LecturerDashboard from './pages/LecturerDashboard';
import StudentDashboard from './pages/StudentDashboard';
import ParentDashboard from './pages/ParentDashboard';
import ManageStudents from './pages/ManageStudents';
import ManageLecturers from './pages/ManageLecturers';
import ManageClasses from './pages/ManageClasses';
import MentorManagement from './pages/MentorManagement';
import InfrastructurePage from './pages/InfrastructurePage';
import LectureAdjustmentPage from './pages/LectureAdjustmentPage';
import SpecialEventsPage from './pages/SpecialEventsPage';
import TimetablePage from './pages/TimetablePage';
import AttendancePage from './pages/AttendancePage';
import MarksPage from './pages/MarksPage';
import ReportsPage from './pages/ReportsPage';
import LecturerReportsPage from './pages/LecturerReportsPage';
import HelpdeskContactsPage from './pages/HelpdeskContactsPage';
import InvitesPage from './pages/InvitesPage';
import NoticesPage from './pages/NoticesPage';
import ProfilePage from './pages/ProfilePage';
import VoiceNotificationsPage from './pages/VoiceNotificationsPage';
import UserManagementPage from './pages/UserManagementPage';
import StudentAccountsPage from './pages/StudentAccountsPage';
import ProfileCompletionPage from './pages/ProfileCompletionPage';
import SyllabusPage from './pages/SyllabusPage';
import AcademicMonitoringPage from './pages/AcademicMonitoringPage';
import FeedbackPage from './pages/FeedbackPage';
import HomePage from './pages/HomePage';
import InstituteSettingsPage from './pages/InstituteSettingsPage';
import SuperAdminDashboard from './pages/SuperAdminDashboard';
import './App.css';

const ProtectedRoute = ({ children, allowedRoles }) => {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-stone-50">
        <div className="spinner"></div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  // Force profile completion for students and parents on first login
  if ((user.role === 'student' || user.role === 'parent') && !user.profile_completed) {
    return <ProfileCompletionPage />;
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to="/dashboard" replace />;
  }

  return children;
};

const DashboardRouter = () => {
  const { user } = useAuth();

  if (!user) return <Navigate to="/login" replace />;

  switch (user.role) {
    case 'super_admin':
      return <SuperAdminDashboard />;
    case 'institute_admin':
      return <InstituteAdminDashboard />;
    case 'principal':
      return <PrincipalDashboard />;
    case 'hod':
      return <HODDashboard />;
    case 'lecturer':
      return <LecturerDashboard />;
    case 'student':
      return <StudentDashboard />;
    case 'parent':
      return <ParentDashboard />;
    default:
      return <Navigate to="/" replace />;
  }
};

function AppRoutes() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-stone-50">
        <div className="spinner"></div>
      </div>
    );
  }

  return (
    <Routes>
      <Route path="/" element={user ? <Navigate to="/dashboard" replace /> : <HomePage />} />
      <Route path="/login" element={user ? <Navigate to="/dashboard" replace /> : <LoginPage />} />
      <Route path="/join/:inviteCode" element={<JoinPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/reset-password" element={<ForgotPasswordPage />} />
      
      <Route
        path="/dashboard"
        element={
          <ProtectedRoute>
            <DashboardLayout>
              <DashboardRouter />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/students"
        element={
          <ProtectedRoute allowedRoles={['super_admin', 'principal', 'hod']}>
            <DashboardLayout>
              <ManageStudents />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/lecturers"
        element={
          <ProtectedRoute allowedRoles={['super_admin', 'principal', 'hod']}>
            <DashboardLayout>
              <ManageLecturers />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/classes"
        element={
          <ProtectedRoute allowedRoles={['super_admin', 'principal', 'hod']}>
            <DashboardLayout>
              <ManageClasses />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/mentors"
        element={
          <ProtectedRoute allowedRoles={['super_admin', 'principal', 'hod']}>
            <DashboardLayout>
              <MentorManagement />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/infrastructure"
        element={
          <ProtectedRoute allowedRoles={['super_admin', 'principal', 'hod']}>
            <DashboardLayout>
              <InfrastructurePage />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/adjustments"
        element={
          <ProtectedRoute allowedRoles={['super_admin', 'principal', 'hod', 'lecturer']}>
            <DashboardLayout>
              <LectureAdjustmentPage />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/events"
        element={
          <ProtectedRoute allowedRoles={['super_admin', 'principal', 'hod', 'lecturer']}>
            <DashboardLayout>
              <SpecialEventsPage />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/timetable"
        element={
          <ProtectedRoute allowedRoles={['super_admin', 'principal', 'hod', 'lecturer', 'student']}>
            <DashboardLayout>
              <TimetablePage />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/attendance"
        element={
          <ProtectedRoute allowedRoles={['super_admin', 'principal', 'hod', 'lecturer']}>
            <DashboardLayout>
              <AttendancePage />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/marks"
        element={
          <ProtectedRoute allowedRoles={['super_admin', 'principal', 'hod', 'lecturer']}>
            <DashboardLayout>
              <MarksPage />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/reports"
        element={
          <ProtectedRoute allowedRoles={['super_admin', 'principal', 'hod']}>
            <DashboardLayout>
              <ReportsPage />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/lecturer-reports"
        element={
          <ProtectedRoute allowedRoles={['lecturer', 'hod']}>
            <DashboardLayout>
              <LecturerReportsPage />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/helpdesk-contacts"
        element={
          <ProtectedRoute allowedRoles={['super_admin']}>
            <DashboardLayout>
              <HelpdeskContactsPage />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/invites"
        element={
          <ProtectedRoute allowedRoles={['super_admin', 'principal', 'hod']}>
            <DashboardLayout>
              <InvitesPage />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/notices"
        element={
          <ProtectedRoute>
            <DashboardLayout>
              <NoticesPage />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/profile"
        element={
          <ProtectedRoute>
            <DashboardLayout>
              <ProfilePage />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/voice-notifications"
        element={
          <ProtectedRoute allowedRoles={['super_admin', 'principal', 'hod']}>
            <DashboardLayout>
              <VoiceNotificationsPage />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />


      <Route
        path="/institute-settings"
        element={
          <ProtectedRoute allowedRoles={['super_admin']}>
            <DashboardLayout>
              <InstituteSettingsPage />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/user-management"
        element={
          <ProtectedRoute allowedRoles={['super_admin']}>
            <DashboardLayout>
              <UserManagementPage />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/student-accounts"
        element={
          <ProtectedRoute allowedRoles={['super_admin', 'hod']}>
            <DashboardLayout>
              <StudentAccountsPage />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/academic-monitoring"
        element={
          <ProtectedRoute allowedRoles={['super_admin', 'institute_admin', 'principal', 'hod', 'lecturer']}>
            <DashboardLayout>
              <AcademicMonitoringPage />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/syllabus"
        element={
          <ProtectedRoute allowedRoles={['super_admin', 'hod', 'lecturer', 'principal']}>
            <DashboardLayout>
              <SyllabusPage />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route
        path="/feedback"
        element={
          <ProtectedRoute allowedRoles={['super_admin', 'hod', 'lecturer', 'student', 'principal']}>
            <DashboardLayout>
              <FeedbackPage />
            </DashboardLayout>
          </ProtectedRoute>
        }
      />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
        <Toaster 
          position="top-right" 
          richColors 
          toastOptions={{
            style: {
              fontFamily: 'Manrope, sans-serif',
            },
          }}
        />
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
