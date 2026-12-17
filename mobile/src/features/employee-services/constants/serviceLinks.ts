import type { AppIconName } from '@/components';
import { type AppRoute, ROUTES } from '@/config/routes';
import type { HubLink } from '@/hooks/useHubSections';
import type { TranslationKey } from '@/localization';

export interface OwnLink {
  key: string;
  title: TranslationKey;
  route: AppRoute;
  icon: AppIconName;
  /** Shown only while the organization uses it. */
  module: string;
}

/** What else employees do for themselves, each in its own module. */
export const OWN_LINKS: readonly OwnLink[] = [
  {
    key: 'employment',
    title: 'employees.own.title',
    route: ROUTES.ownEmployment,
    icon: 'badge-account-outline',
    module: 'employees',
  },
  {
    key: 'attendance',
    title: 'modules.attendance.title',
    route: ROUTES.attendance,
    icon: 'account-clock-outline',
    module: 'attendance',
  },
  {
    key: 'leave',
    title: 'modules.leave.title',
    route: ROUTES.leave,
    icon: 'beach',
    module: 'leave',
  },
  {
    key: 'timesheets',
    title: 'modules.timesheets.title',
    route: ROUTES.timesheets,
    icon: 'clipboard-text-clock-outline',
    module: 'timesheets',
  },
];

const VIEW = ['employee_services.view'];

/** For those who do what employees ask for, and who decide what can be asked for. */
export const SERVICE_LINKS: readonly HubLink[] = [
  {
    key: 'orders',
    group: 'employeeServices.hub.department',
    title: 'employeeServices.orders.title',
    route: ROUTES.serviceOrders,
    icon: 'clipboard-check-outline',
    permissions: VIEW,
  },
  {
    key: 'catalogue',
    group: 'employeeServices.hub.department',
    title: 'employeeServices.catalogue.title',
    route: ROUTES.serviceCatalogue,
    icon: 'shape-outline',
    permissions: VIEW,
  },
];
