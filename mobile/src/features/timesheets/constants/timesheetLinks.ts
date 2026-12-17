import { ROUTES } from '@/config/routes';
import type { HubLink } from '@/hooks/useHubSections';

const VIEW = ['timesheets.view'];

/** What the module shows besides one's own weeks: the team's, then how it is set up. */
export const TIMESHEET_LINKS: readonly HubLink[] = [
  {
    key: 'board',
    group: 'timesheets.hub.team',
    title: 'timesheets.board.title',
    route: ROUTES.timesheetBoard,
    icon: 'clipboard-check-outline',
    permissions: VIEW,
  },
  {
    key: 'activities',
    group: 'timesheets.hub.setUp',
    title: 'timesheets.activities.title',
    route: ROUTES.activityCodes,
    icon: 'shape-outline',
    permissions: VIEW,
  },
  {
    key: 'settings',
    group: 'timesheets.hub.setUp',
    title: 'timesheets.settings.title',
    route: ROUTES.timesheetSettings,
    icon: 'calendar-sync-outline',
    permissions: VIEW,
  },
];
