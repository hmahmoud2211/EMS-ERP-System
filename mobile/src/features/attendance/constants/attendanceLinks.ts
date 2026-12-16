import { ROUTES } from '@/config/routes';
import type { HubLink } from '@/hooks/useHubSections';

const VIEW = ['attendance.view'];

/** What the module shows besides one's own days: the team's, then how it is set up. */
export const ATTENDANCE_LINKS: readonly HubLink[] = [
  {
    key: 'board',
    group: 'attendance.hub.team',
    title: 'attendance.board.title',
    route: ROUTES.attendanceBoard,
    icon: 'account-clock-outline',
    permissions: VIEW,
  },
  {
    key: 'report',
    group: 'attendance.hub.team',
    title: 'attendance.report.title',
    route: ROUTES.attendanceReport,
    icon: 'chart-box-outline',
    permissions: VIEW,
  },
  {
    key: 'assignments',
    group: 'attendance.hub.setUp',
    title: 'attendance.assignments.title',
    route: ROUTES.scheduleAssignments,
    icon: 'calendar-account-outline',
    permissions: VIEW,
  },
  {
    key: 'schedules',
    group: 'attendance.hub.setUp',
    title: 'attendance.schedules.title',
    route: ROUTES.workSchedules,
    icon: 'calendar-clock-outline',
    permissions: VIEW,
  },
  {
    key: 'shifts',
    group: 'attendance.hub.setUp',
    title: 'attendance.shifts.title',
    route: ROUTES.shifts,
    icon: 'clock-outline',
    permissions: VIEW,
  },
  {
    key: 'settings',
    group: 'attendance.hub.setUp',
    title: 'attendance.settings.title',
    route: ROUTES.attendanceSettings,
    icon: 'cog-outline',
    permissions: VIEW,
  },
];
