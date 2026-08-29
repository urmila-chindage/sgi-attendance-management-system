import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs) {
  return twMerge(clsx(inputs));
}

export const ROLES = {
  PRINCIPAL: 'principal',
  HOD: 'hod',
  LECTURER: 'lecturer',
  STUDENT: 'student',
  PARENT: 'parent',
};

export const BRANCHES = [
  { value: 'Computer', label: 'Computer Science & Engineering' },
  { value: 'Mechanical', label: 'Mechanical Engineering' },
  { value: 'Civil', label: 'Civil Engineering' },
  { value: 'Electrical', label: 'Electrical Engineering' },
  { value: 'Electronics', label: 'Electronics & Telecommunication' },
  { value: 'Basic Sci. & Humanities', label: 'Basic Sci. & Humanities' },
];

export const YEARS = [
  { value: 1, label: 'First Year' },
  { value: 2, label: 'Second Year' },
  { value: 3, label: 'Third Year' },
];

export const DIVISIONS = ['A', 'B', 'C', 'D', 'E', 'NA'];

export const LECTURE_TIMINGS = [
  { slot: 1, start: '10:15', end: '11:15' },
  { slot: 2, start: '11:15', end: '12:15' },
  { slot: 3, start: '13:00', end: '14:00' },
  { slot: 4, start: '14:00', end: '15:00' },
  { slot: 5, start: '15:15', end: '16:15' },
  { slot: 6, start: '16:15', end: '17:15' },
];

export const DAYS = [
  { value: 0, label: 'Monday' },
  { value: 1, label: 'Tuesday' },
  { value: 2, label: 'Wednesday' },
  { value: 3, label: 'Thursday' },
  { value: 4, label: 'Friday' },
  { value: 5, label: 'Saturday' },
];

export const DAYS_OF_WEEK = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];

export const SLOT_TIMES = {
  1: ['10:15', '11:15'],
  2: ['11:15', '12:15'],
  3: ['13:00', '14:00'],
  4: ['14:00', '15:00'],
  5: ['15:15', '16:15'],
  6: ['16:15', '17:15'],
};

export const formatDate = (date) => {
  return new Date(date).toLocaleDateString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  });
};

export const formatTime = (time) => {
  const [hours, minutes] = time.split(':');
  const hour = parseInt(hours);
  const ampm = hour >= 12 ? 'PM' : 'AM';
  const hour12 = hour % 12 || 12;
  return `${hour12}:${minutes} ${ampm}`;
};

export const getAttendanceColor = (percentage) => {
  if (percentage >= 75) return 'text-emerald-600';
  if (percentage >= 60) return 'text-amber-600';
  return 'text-red-600';
};

export const getAttendanceBadge = (percentage) => {
  if (percentage >= 75) return 'badge-success';
  if (percentage >= 60) return 'badge-warning';
  return 'badge-error';
};
