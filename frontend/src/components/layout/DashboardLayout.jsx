import React, { useState, useEffect } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { notificationAPI, verticalsAPI } from '../../lib/api';
import { cn } from '../../lib/utils';
import { Button } from '../ui/button';
import { Avatar, AvatarFallback } from '../ui/avatar';
import { Badge } from '../ui/badge';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '../ui/dropdown-menu';
import {
  LayoutDashboard,
  Users,
  GraduationCap,
  BookOpen,
  Calendar,
  ClipboardCheck,
  FileText,
  BarChart3,
  Menu,
  X,
  LogOut,
  ChevronRight,
  Mail,
  Bell,
  UserCheck,
  Building2,
  RefreshCw,
  Star,
  Phone,
  BellRing,
  Check,
  UserCog,
  KeyRound,
  Layers,
  MessageSquare,
  ShieldCheck,
} from 'lucide-react';

const getNavigationItems = (role) => {
  const baseItems = [
    { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  ];

  switch (role) {
    case 'super_admin':
      return [
        ...baseItems,
        { name: 'Institute Settings', href: '/institute-settings', icon: Building2 },
        { name: 'User Management', href: '/user-management', icon: UserCog },
        { name: 'Student Accounts', href: '/student-accounts', icon: KeyRound },
        { name: 'Invites', href: '/invites', icon: Mail },
        { name: 'Notices', href: '/notices', icon: Bell },
        { name: 'Students', href: '/students', icon: GraduationCap },
        { name: 'Lecturers', href: '/lecturers', icon: Users },
        { name: 'Classes', href: '/classes', icon: BookOpen },
        { name: 'Mentors', href: '/mentors', icon: UserCheck },
        { name: 'Infrastructure', href: '/infrastructure', icon: Building2 },
        { name: 'Timetable', href: '/timetable', icon: Calendar },
        { name: 'Adjustments', href: '/adjustments', icon: RefreshCw },
        { name: 'Events', href: '/events', icon: Star },
        { name: 'Attendance', href: '/attendance', icon: ClipboardCheck },
        { name: 'Marks', href: '/marks', icon: FileText },
        { name: 'Feedback', href: '/feedback', icon: MessageSquare },
        { name: 'Academic Monitoring', href: '/academic-monitoring', icon: ShieldCheck },
        { name: 'Reports', href: '/reports', icon: BarChart3 },
        { name: 'Helpdesk Contacts', href: '/helpdesk-contacts', icon: Phone },
        { name: 'Voice Notifications', href: '/voice-notifications', icon: BellRing },
      ];
    case 'institute_admin':
      return [
        ...baseItems,
        { name: 'Academic Monitoring', href: '/academic-monitoring', icon: ShieldCheck },
      ];
    case 'principal':
      // Principal has view-only access - same navigation but actions are restricted
      return [
        ...baseItems,
        { name: 'Invites', href: '/invites', icon: Mail },
        { name: 'Notices', href: '/notices', icon: Bell },
        { name: 'Students', href: '/students', icon: GraduationCap },
        { name: 'Lecturers', href: '/lecturers', icon: Users },
        { name: 'Classes', href: '/classes', icon: BookOpen },
        { name: 'Mentors', href: '/mentors', icon: UserCheck },
        { name: 'Infrastructure', href: '/infrastructure', icon: Building2 },
        { name: 'Timetable', href: '/timetable', icon: Calendar },
        { name: 'Adjustments', href: '/adjustments', icon: RefreshCw },
        { name: 'Events', href: '/events', icon: Star },
        { name: 'Attendance', href: '/attendance', icon: ClipboardCheck },
        { name: 'Marks', href: '/marks', icon: FileText },
        { name: 'Reports', href: '/reports', icon: BarChart3 },
        { name: 'Feedback', href: '/feedback', icon: MessageSquare },
        { name: 'Academic Monitoring', href: '/academic-monitoring', icon: ShieldCheck },
        { name: 'Voice Notifications', href: '/voice-notifications', icon: Phone },
      ];
    case 'hod':
      return [
        ...baseItems,
        { name: 'Student Accounts', href: '/student-accounts', icon: KeyRound },
        { name: 'Invites', href: '/invites', icon: Mail },
        { name: 'Notices', href: '/notices', icon: Bell },
        { name: 'Students', href: '/students', icon: GraduationCap },
        { name: 'Lecturers', href: '/lecturers', icon: Users },
        { name: 'Classes', href: '/classes', icon: BookOpen },
        { name: 'Mentors', href: '/mentors', icon: UserCheck },
        { name: 'Infrastructure', href: '/infrastructure', icon: Building2 },
        { name: 'Timetable', href: '/timetable', icon: Calendar },
        { name: 'Adjustments', href: '/adjustments', icon: RefreshCw },
        { name: 'Events', href: '/events', icon: Star },
        { name: 'Attendance', href: '/attendance', icon: ClipboardCheck },
        { name: 'Marks', href: '/marks', icon: FileText },
        { name: 'Syllabus', href: '/syllabus', icon: Layers },
        { name: 'Feedback', href: '/feedback', icon: MessageSquare },
        { name: 'Academic Monitoring', href: '/academic-monitoring', icon: ShieldCheck },
        { name: 'Reports', href: '/reports', icon: BarChart3 },
        { name: 'Voice Notifications', href: '/voice-notifications', icon: Phone },
      ];
    case 'lecturer':
      return [
        ...baseItems,
        { name: 'Notices', href: '/notices', icon: Bell },
        { name: 'Timetable', href: '/timetable', icon: Calendar },
        { name: 'Adjustments', href: '/adjustments', icon: RefreshCw },
        { name: 'Events', href: '/events', icon: Star },
        { name: 'Attendance', href: '/attendance', icon: ClipboardCheck },
        { name: 'Marks', href: '/marks', icon: FileText },
        { name: 'Syllabus', href: '/syllabus', icon: Layers },
        { name: 'Feedback', href: '/feedback', icon: MessageSquare },
        { name: 'Academic Monitoring', href: '/academic-monitoring', icon: ShieldCheck },
        { name: 'Reports', href: '/lecturer-reports', icon: BarChart3 },
      ];
    case 'student':
      return [
        ...baseItems,
        { name: 'Notices', href: '/notices', icon: Bell },
        { name: 'Timetable', href: '/timetable', icon: Calendar },
        { name: 'Feedback', href: '/feedback', icon: MessageSquare },
      ];
    case 'parent':
      return [
        ...baseItems,
        { name: 'Notices', href: '/notices', icon: Bell },
      ];
    default:
      return baseItems;
  }
};

const getRoleBadgeColor = (role) => {
  switch (role) {
    case 'super_admin':
      return 'bg-purple-100 text-purple-800';
    case 'institute_admin':
      return 'bg-rose-100 text-rose-700';
    case 'principal':
      return 'bg-red-100 text-red-700';
    case 'hod':
      return 'bg-amber-100 text-amber-700';
    case 'lecturer':
      return 'bg-blue-100 text-blue-700';
    case 'student':
      return 'bg-emerald-100 text-emerald-700';
    case 'parent':
      return 'bg-purple-100 text-purple-700';
    default:
      return 'bg-stone-100 text-stone-700';
  }
};

export default function DashboardLayout({ children }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [verticals, setVerticals] = useState([]);
  const { user, logout, selectedVertical, setSelectedVertical } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const navigationItems = getNavigationItems(user?.role);

  // Fetch verticals for Super Admin
  useEffect(() => {
    if (user?.role === 'super_admin') {
      verticalsAPI.getActive().then(res => {
        const vList = res.data || [];
        setVerticals(vList);
        // Auto-select first vertical if none selected
        if (!selectedVertical && vList.length > 0) {
          setSelectedVertical(vList[0].id);
        }
      }).catch(() => {});
    }
  }, [user?.role]); // eslint-disable-line react-hooks/exhaustive-deps

  // Fetch notifications
  useEffect(() => {
    const fetchNotifications = async () => {
      try {
        const response = await notificationAPI.getAll();
        setNotifications(response.data || []);
        setUnreadCount((response.data || []).filter(n => !n.read).length);
      } catch (error) {
        console.error('Failed to fetch notifications');
      }
    };
    
    fetchNotifications();
    // Refresh notifications every 30 seconds
    const interval = setInterval(fetchNotifications, 30000);
    return () => clearInterval(interval);
  }, []);

  const handleMarkAsRead = async (notificationId) => {
    try {
      await notificationAPI.markRead(notificationId);
      setNotifications(prev => prev.map(n => 
        n.id === notificationId ? { ...n, read: true } : n
      ));
      setUnreadCount(prev => Math.max(0, prev - 1));
    } catch (error) {
      console.error('Failed to mark notification as read');
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  const getInitials = (name) => {
    return name
      ?.split(' ')
      .map((n) => n[0])
      .join('')
      .toUpperCase()
      .slice(0, 2) || 'U';
  };

  return (
    <div className="min-h-screen bg-stone-50">
      {/* Mobile sidebar backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={cn(
          'fixed top-0 left-0 z-50 h-full w-64 sidebar transform transition-transform duration-200 ease-in-out lg:translate-x-0',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        )}
      >
        <div className="flex flex-col h-full">
          {/* Logo */}
          <div className="flex items-center gap-3 px-4 py-5 border-b border-white/10">
            <img
              src="/sgi-shield.png"
              alt="SGI Logo"
              className="h-10 w-10 rounded-lg bg-white p-1"
            />
            <div className="flex-1 min-w-0">
              <h1 className="text-white font-semibold text-sm truncate">SGI Attendance</h1>
              <p className="text-stone-400 text-xs truncate">Attendance System</p>
            </div>
            <button
              onClick={() => setSidebarOpen(false)}
              className="lg:hidden text-white/70 hover:text-white"
            >
              <X className="h-5 w-5" />
            </button>
          </div>

          {/* Navigation */}
          <nav className="flex-1 overflow-y-auto py-4 px-3">
            <ul className="space-y-1">
              {navigationItems.map((item) => {
                const isActive = location.pathname === item.href;
                return (
                  <li key={item.name}>
                    <Link
                      to={item.href}
                      data-testid={`nav-${item.name.toLowerCase()}`}
                      onClick={() => setSidebarOpen(false)}
                      className={cn(
                        'sidebar-item flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium',
                        isActive
                          ? 'active text-white'
                          : 'text-stone-300 hover:text-white'
                      )}
                    >
                      <item.icon className="h-5 w-5 flex-shrink-0" />
                      <span>{item.name}</span>
                      {isActive && <ChevronRight className="h-4 w-4 ml-auto" />}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </nav>

          {/* User info */}
          <div className="p-4 border-t border-white/10">
            <div className="flex items-center gap-3 p-3 rounded-lg bg-white/5">
              <Avatar className="h-9 w-9">
                <AvatarFallback className="bg-[#A81818] text-white text-sm">
                  {getInitials(user?.name)}
                </AvatarFallback>
              </Avatar>
              <div className="flex-1 min-w-0">
                <p className="text-white text-sm font-medium truncate">{user?.name}</p>
                <p className="text-stone-400 text-xs truncate capitalize">{user?.role}</p>
              </div>
            </div>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <div className="lg:pl-64">
        {/* Top header */}
        <header className="sticky top-0 z-30 bg-white/80 backdrop-blur-md border-b border-stone-200">
          <div className="flex items-center justify-between px-4 py-3 lg:px-8">
            <div className="flex items-center gap-4">
              <button
                onClick={() => setSidebarOpen(true)}
                className="lg:hidden text-stone-600 hover:text-stone-900"
                data-testid="mobile-menu-btn"
              >
                <Menu className="h-6 w-6" />
              </button>
              <div>
                <h2 className="font-heading text-lg font-semibold text-stone-800">
                  {navigationItems.find((item) => item.href === location.pathname)?.name || 'Dashboard'}
                </h2>
                {user?.department && (
                  <p className="text-sm text-stone-500">
                    {user.department} Department
                  </p>
                )}
              </div>
            </div>

            <div className="flex items-center gap-3">
              {/* Vertical Selector for Super Admin */}
              {user?.role === 'super_admin' && verticals.length > 0 && (
                <DropdownMenu>
                  <DropdownMenuTrigger asChild>
                    <Button variant="outline" size="sm" className="h-8 text-xs gap-1.5" data-testid="vertical-selector">
                      <Building2 className="h-3.5 w-3.5" />
                      {verticals.find(v => v.id === selectedVertical)?.short_name || verticals.find(v => v.id === selectedVertical)?.name || 'Select Institute'}
                    </Button>
                  </DropdownMenuTrigger>
                  <DropdownMenuContent align="end">
                    <DropdownMenuLabel className="text-xs text-stone-500">Select Institute</DropdownMenuLabel>
                    <DropdownMenuSeparator />
                    {verticals.map(v => (
                      <DropdownMenuItem key={v.id} onClick={() => { setSelectedVertical(v.id); window.location.reload(); }}
                        className={selectedVertical === v.id ? 'bg-stone-100 font-medium' : ''}>
                        {v.short_name || v.name}
                        {selectedVertical === v.id && <Check className="h-3.5 w-3.5 ml-auto" />}
                      </DropdownMenuItem>
                    ))}
                  </DropdownMenuContent>
                </DropdownMenu>
              )}
              {/* Notification Bell */}
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button variant="ghost" className="relative h-9 w-9 rounded-full" data-testid="notifications-btn">
                    <BellRing className="h-5 w-5 text-stone-600" />
                    {unreadCount > 0 && (
                      <span className="absolute -top-1 -right-1 h-5 w-5 rounded-full bg-red-500 text-white text-xs flex items-center justify-center">
                        {unreadCount > 9 ? '9+' : unreadCount}
                      </span>
                    )}
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent className="w-80" align="end" forceMount>
                  <DropdownMenuLabel className="flex items-center justify-between">
                    <span>Notifications</span>
                    {unreadCount > 0 && (
                      <Badge variant="secondary" className="text-xs">{unreadCount} new</Badge>
                    )}
                  </DropdownMenuLabel>
                  <DropdownMenuSeparator />
                  <div className="max-h-72 overflow-y-auto">
                    {notifications.length > 0 ? (
                      notifications.slice(0, 10).map((notification) => (
                        <DropdownMenuItem
                          key={notification.id}
                          className={cn(
                            "flex flex-col items-start gap-1 p-3 cursor-pointer",
                            !notification.read && "bg-blue-50"
                          )}
                          onClick={() => !notification.read && handleMarkAsRead(notification.id)}
                        >
                          <div className="flex items-start justify-between w-full gap-2">
                            <span className="font-medium text-sm">{notification.title}</span>
                            {!notification.read && (
                              <span className="h-2 w-2 rounded-full bg-blue-500 shrink-0 mt-1.5" />
                            )}
                          </div>
                          <p className="text-xs text-stone-500 line-clamp-2">{notification.message}</p>
                          <span className="text-xs text-stone-400">
                            {new Date(notification.created_at).toLocaleDateString()}
                          </span>
                        </DropdownMenuItem>
                      ))
                    ) : (
                      <div className="py-6 text-center text-stone-500 text-sm">
                        No notifications
                      </div>
                    )}
                  </div>
                </DropdownMenuContent>
              </DropdownMenu>

              <span
                className={cn(
                  'hidden sm:inline-flex px-2.5 py-1 rounded-full text-xs font-medium capitalize',
                  getRoleBadgeColor(user?.role)
                )}
              >
                {user?.role?.replace('_', ' ')}
              </span>

              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button variant="ghost" className="relative h-9 w-9 rounded-full" data-testid="user-menu-btn">
                    <Avatar className="h-9 w-9">
                      <AvatarFallback className="bg-[#A81818] text-white">
                        {getInitials(user?.name)}
                      </AvatarFallback>
                    </Avatar>
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent className="w-56" align="end" forceMount>
                  <DropdownMenuLabel className="font-normal">
                    <div className="flex flex-col space-y-1">
                      <p className="text-sm font-medium">{user?.name}</p>
                      <p className="text-xs text-stone-500">{user?.email}</p>
                    </div>
                  </DropdownMenuLabel>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem
                    onClick={() => navigate('/profile')}
                    className="cursor-pointer"
                    data-testid="profile-btn"
                  >
                    <Users className="mr-2 h-4 w-4" />
                    <span>Profile Settings</span>
                  </DropdownMenuItem>
                  <DropdownMenuItem
                    onClick={handleLogout}
                    className="text-red-600 focus:text-red-600 cursor-pointer"
                    data-testid="logout-btn"
                  >
                    <LogOut className="mr-2 h-4 w-4" />
                    <span>Log out</span>
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </div>
          </div>
        </header>

        {/* Page content */}
        <main className="p-4 lg:p-8">
          {children}
        </main>
      </div>
    </div>
  );
}
