import type { AppIconName } from '@/components/AppIcon';
import type { TranslationKey } from '@/localization';

import { type AppRoute, ROUTES } from './routes';

/** MODULE_REGISTRY §2: where a module appears and in what order. */
export const NAVIGATION_CATEGORIES = {
  people: 10,
  commercial: 20,
  projects: 30,
  operations: 40,
  finance: 50,
  insights: 60,
  self_service: 10,
  workspace: 20,
  administration: 90,
} as const;

export type NavigationCategory = keyof typeof NAVIGATION_CATEGORIES;
/** `tab`: the module is a tab of its own (`navigation/tabs.ts`). */
export type ModulePlacement = 'tab' | 'work' | 'more' | 'admin';

/** One module's presentation (MODULE_REGISTRY §1). Whether it shows is the API's to say. */
export interface ModuleEntry {
  /** The canonical module id (MODULE_REGISTRY §4), as the bootstrap lists it. */
  id: string;
  /** A translation key, such as `modules.users.title`. */
  titleKey: TranslationKey;
  /** A translation key: what is in it, in a few words, on its card. */
  aboutKey: TranslationKey;
  icon: AppIconName;
  route: AppRoute;
  /** Any one of these opens the module; none listed: every member has their own records in it. */
  entryPermissions: readonly string[];
  featureFlag?: string;
  category: NavigationCategory;
  order: number;
  placement: ModulePlacement;
}

/**
 * The allowlist of modules the app can show. An entry is added with the module's first screen
 * (MODULE_REGISTRY §6), so no entry ever leads to a missing screen.
 */
export const MODULES: readonly ModuleEntry[] = [
  {
    id: 'approvals',
    titleKey: 'modules.approvals.title',
    aboutKey: 'modules.approvals.about',
    icon: 'check-decagram-outline',
    route: ROUTES.requests,
    entryPermissions: [
      'approvals.requests.create',
      'approvals.tasks.act',
      'approvals.requests.view',
    ],
    featureFlag: 'module.approvals',
    category: 'workspace',
    order: 10,
    placement: 'tab',
  },
  {
    id: 'notifications',
    titleKey: 'modules.notifications.title',
    aboutKey: 'modules.notifications.about',
    icon: 'bell-outline',
    route: ROUTES.notifications,
    entryPermissions: [],
    featureFlag: 'module.notifications',
    category: 'workspace',
    order: 20,
    placement: 'tab',
  },
  {
    id: 'employee_services',
    titleKey: 'modules.employeeServices.title',
    aboutKey: 'modules.employeeServices.about',
    icon: 'account-heart-outline',
    route: ROUTES.employeeServices,
    // Everybody asks for what they need (D-111).
    entryPermissions: [],
    featureFlag: 'module.employee_services',
    category: 'self_service',
    order: 10,
    placement: 'more',
  },
  {
    id: 'communication',
    titleKey: 'modules.communication.title',
    aboutKey: 'modules.communication.about',
    icon: 'bullhorn-outline',
    route: ROUTES.announcements,
    entryPermissions: ['communication.announcements.view'],
    featureFlag: 'module.communication',
    category: 'workspace',
    order: 25,
    placement: 'more',
  },
  {
    id: 'documents',
    titleKey: 'modules.documents.title',
    aboutKey: 'modules.documents.about',
    icon: 'folder-outline',
    route: ROUTES.documents,
    entryPermissions: ['documents.view'],
    featureFlag: 'module.documents',
    category: 'workspace',
    order: 30,
    placement: 'more',
  },
  {
    id: 'calendar',
    titleKey: 'modules.calendar.title',
    aboutKey: 'modules.calendar.about',
    icon: 'calendar-month-outline',
    route: ROUTES.calendar,
    entryPermissions: ['calendar.view'],
    featureFlag: 'module.calendar',
    category: 'workspace',
    order: 40,
    placement: 'more',
  },
  {
    id: 'finance',
    titleKey: 'modules.finance.title',
    aboutKey: 'modules.finance.about',
    icon: 'bank-outline',
    route: ROUTES.finance,
    // Any section of its hub (`FINANCE_LINKS`; a test keeps the two in step).
    entryPermissions: ['finance.journal_entries.view', 'finance.accounts.view', 'finance.view'],
    featureFlag: 'module.finance',
    category: 'finance',
    order: 10,
    placement: 'work',
  },
  {
    id: 'employees',
    titleKey: 'modules.employees.title',
    aboutKey: 'modules.employees.about',
    icon: 'badge-account-horizontal-outline',
    route: ROUTES.employees,
    entryPermissions: ['employees.directory.view', 'employees.view'],
    featureFlag: 'module.employees',
    category: 'people',
    order: 10,
    placement: 'work',
  },
  {
    id: 'attendance',
    titleKey: 'modules.attendance.title',
    aboutKey: 'modules.attendance.about',
    icon: 'account-clock-outline',
    route: ROUTES.attendance,
    // Everybody checks in and out, and sees their own days (D-104).
    entryPermissions: [],
    featureFlag: 'module.attendance',
    category: 'people',
    order: 20,
    placement: 'work',
  },
  {
    id: 'leave',
    titleKey: 'modules.leave.title',
    aboutKey: 'modules.leave.about',
    icon: 'beach',
    route: ROUTES.leave,
    // Everybody asks for leave, and sees their own balances (D-107).
    entryPermissions: [],
    featureFlag: 'module.leave',
    category: 'people',
    order: 30,
    placement: 'work',
  },
  {
    id: 'timesheets',
    titleKey: 'modules.timesheets.title',
    aboutKey: 'modules.timesheets.about',
    icon: 'clipboard-text-clock-outline',
    route: ROUTES.timesheets,
    // Everybody fills in their own week (D-109).
    entryPermissions: [],
    featureFlag: 'module.timesheets',
    category: 'people',
    order: 40,
    placement: 'work',
  },
  {
    id: 'crm',
    titleKey: 'modules.crm.title',
    aboutKey: 'modules.crm.about',
    icon: 'handshake-outline',
    route: ROUTES.crm,
    entryPermissions: ['crm.view'],
    featureFlag: 'module.crm',
    category: 'commercial',
    order: 10,
    placement: 'work',
  },
  {
    id: 'sales',
    titleKey: 'modules.sales.title',
    aboutKey: 'modules.sales.about',
    icon: 'file-document-multiple-outline',
    route: ROUTES.quotations,
    entryPermissions: ['sales.view'],
    featureFlag: 'module.sales',
    category: 'commercial',
    order: 20,
    placement: 'work',
  },
  {
    id: 'tenders',
    titleKey: 'modules.tenders.title',
    aboutKey: 'modules.tenders.about',
    icon: 'gavel',
    route: ROUTES.tenders,
    entryPermissions: ['tenders.view'],
    featureFlag: 'module.tenders',
    category: 'commercial',
    order: 30,
    placement: 'work',
  },
  {
    id: 'contracts',
    titleKey: 'modules.contracts.title',
    aboutKey: 'modules.contracts.about',
    icon: 'file-certificate-outline',
    route: ROUTES.contracts,
    entryPermissions: ['contracts.view'],
    featureFlag: 'module.contracts',
    category: 'commercial',
    order: 40,
    placement: 'work',
  },
  {
    id: 'projects',
    titleKey: 'modules.projects.title',
    aboutKey: 'modules.projects.about',
    icon: 'clipboard-flow-outline',
    route: ROUTES.projects,
    entryPermissions: ['projects.view'],
    featureFlag: 'module.projects',
    category: 'projects',
    order: 10,
    placement: 'work',
  },
  {
    id: 'procurement',
    titleKey: 'modules.procurement.title',
    aboutKey: 'modules.procurement.about',
    icon: 'cart-outline',
    route: ROUTES.procurement,
    entryPermissions: ['procurement.view', 'procurement.supplier_invoices.view'],
    featureFlag: 'module.procurement',
    category: 'operations',
    order: 10,
    placement: 'work',
  },
  {
    id: 'inventory',
    titleKey: 'modules.inventory.title',
    aboutKey: 'modules.inventory.about',
    icon: 'warehouse',
    route: ROUTES.inventory,
    entryPermissions: ['inventory.view'],
    featureFlag: 'module.inventory',
    category: 'operations',
    order: 20,
    placement: 'work',
  },
  {
    id: 'users',
    titleKey: 'modules.users.title',
    aboutKey: 'modules.users.about',
    icon: 'account-multiple-outline',
    route: ROUTES.users,
    entryPermissions: ['users.view'],
    category: 'administration',
    order: 10,
    placement: 'admin',
  },
  {
    id: 'access',
    titleKey: 'modules.access.title',
    aboutKey: 'modules.access.about',
    icon: 'shield-key-outline',
    route: ROUTES.roles,
    entryPermissions: ['access.roles.view'],
    category: 'administration',
    order: 20,
    placement: 'admin',
  },
  {
    id: 'organizations',
    titleKey: 'modules.organizations.title',
    aboutKey: 'modules.organizations.about',
    icon: 'domain',
    route: ROUTES.structure,
    entryPermissions: ['organizations.view'],
    category: 'administration',
    order: 30,
    placement: 'admin',
  },
  {
    id: 'audit',
    titleKey: 'modules.audit.title',
    aboutKey: 'modules.audit.about',
    icon: 'clipboard-text-clock-outline',
    route: ROUTES.audit,
    entryPermissions: ['audit.view', 'audit.login_history.view', 'audit.security_events.view'],
    category: 'administration',
    order: 40,
    placement: 'admin',
  },
  {
    id: 'settings',
    titleKey: 'modules.settings.title',
    aboutKey: 'modules.settings.about',
    icon: 'cog-outline',
    route: ROUTES.organizationSettings,
    // Any setting in its hub (`SETTINGS_LINKS`; a test keeps the two in step).
    entryPermissions: [
      'settings.view',
      'settings.currencies.manage',
      'calendar.work_calendars.manage',
      'calendar.holidays.manage',
      'notifications.types.manage',
      'employees.create',
      'employees.employment_types.manage',
      'employees.skills.manage',
      'approvals.workflows.view',
      'documents.retention.manage',
      'projects.categories.manage',
    ],
    category: 'administration',
    order: 50,
    placement: 'admin',
  },
];
