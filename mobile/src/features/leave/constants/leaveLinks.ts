import { ROUTES } from '@/config/routes';
import type { HubLink } from '@/hooks/useHubSections';

const VIEW = ['leave.view'];

/** What the module shows besides one's own leave: the team's, then how it is set up. */
export const LEAVE_LINKS: readonly HubLink[] = [
  {
    key: 'calendar',
    group: 'leave.hub.team',
    title: 'leave.calendar.title',
    route: ROUTES.leaveCalendar,
    icon: 'calendar-account-outline',
    permissions: ['leave.calendar.view'],
  },
  {
    key: 'balances',
    group: 'leave.hub.team',
    title: 'leave.balances.team',
    route: ROUTES.leaveBalances,
    icon: 'scale-balance',
    permissions: VIEW,
  },
  {
    key: 'entry',
    group: 'leave.hub.team',
    title: 'leave.entries.new',
    route: ROUTES.newLeaveEntry,
    icon: 'calendar-plus',
    permissions: ['leave.requests.manage'],
  },
  {
    key: 'types',
    group: 'leave.hub.setUp',
    title: 'leave.types.title',
    route: ROUTES.leaveTypes,
    icon: 'shape-outline',
    permissions: VIEW,
  },
  {
    key: 'policies',
    group: 'leave.hub.setUp',
    title: 'leave.policies.title',
    route: ROUTES.leavePolicies,
    icon: 'tune-variant',
    permissions: VIEW,
  },
  {
    key: 'settings',
    group: 'leave.hub.setUp',
    title: 'leave.settings.title',
    route: ROUTES.leaveSettings,
    icon: 'calendar-sync-outline',
    permissions: VIEW,
  },
];
