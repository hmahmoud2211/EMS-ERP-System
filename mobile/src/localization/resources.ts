import arAccess from './locales/ar/access.json';
import arApprovals from './locales/ar/approvals.json';
import arAttendance from './locales/ar/attendance.json';
import arAudit from './locales/ar/audit.json';
import arCalendar from './locales/ar/calendar.json';
import arCommon from './locales/ar/common.json';
import arCommunication from './locales/ar/communication.json';
import arContracts from './locales/ar/contracts.json';
import arCrm from './locales/ar/crm.json';
import arDocuments from './locales/ar/documents.json';
import arEmployees from './locales/ar/employees.json';
import arEmployeeServices from './locales/ar/employee-services.json';
import arFinance from './locales/ar/finance.json';
import arFormBuilder from './locales/ar/form-builder.json';
import arInventory from './locales/ar/inventory.json';
import arLeave from './locales/ar/leave.json';
import arNotifications from './locales/ar/notifications.json';
import arOrganizations from './locales/ar/organizations.json';
import arProcurement from './locales/ar/procurement.json';
import arProjects from './locales/ar/projects.json';
import arSales from './locales/ar/sales.json';
import arSearch from './locales/ar/search.json';
import arSettings from './locales/ar/settings.json';
import arSync from './locales/ar/sync.json';
import arTenders from './locales/ar/tenders.json';
import arTimesheets from './locales/ar/timesheets.json';
import arUsers from './locales/ar/users.json';
import arWorkflows from './locales/ar/workflows.json';
import enAccess from './locales/en/access.json';
import enApprovals from './locales/en/approvals.json';
import enAttendance from './locales/en/attendance.json';
import enAudit from './locales/en/audit.json';
import enCalendar from './locales/en/calendar.json';
import enCommon from './locales/en/common.json';
import enCommunication from './locales/en/communication.json';
import enContracts from './locales/en/contracts.json';
import enCrm from './locales/en/crm.json';
import enDocuments from './locales/en/documents.json';
import enEmployees from './locales/en/employees.json';
import enEmployeeServices from './locales/en/employee-services.json';
import enFinance from './locales/en/finance.json';
import enFormBuilder from './locales/en/form-builder.json';
import enInventory from './locales/en/inventory.json';
import enLeave from './locales/en/leave.json';
import enNotifications from './locales/en/notifications.json';
import enOrganizations from './locales/en/organizations.json';
import enProcurement from './locales/en/procurement.json';
import enProjects from './locales/en/projects.json';
import enSales from './locales/en/sales.json';
import enSearch from './locales/en/search.json';
import enSettings from './locales/en/settings.json';
import enSync from './locales/en/sync.json';
import enTenders from './locales/en/tenders.json';
import enTimesheets from './locales/en/timesheets.json';
import enUsers from './locales/en/users.json';
import enWorkflows from './locales/en/workflows.json';

/**
 * The translations (Rule §18). Each administration module keeps its own file, merged under the
 * module's key (`t('users.title')`); the shared texts are in `common.json`. A test keeps Arabic
 * and English in step.
 */
export const NAMESPACES = ['common'] as const;
export type Namespace = (typeof NAMESPACES)[number];

export const resources = {
  en: {
    common: {
      ...enCommon,
      access: enAccess,
      approvals: enApprovals,
      attendance: enAttendance,
      audit: enAudit,
      calendar: enCalendar,
      communication: enCommunication,
      contracts: enContracts,
      crm: enCrm,
      documents: enDocuments,
      employees: enEmployees,
      employeeServices: enEmployeeServices,
      finance: enFinance,
      formBuilder: enFormBuilder,
      inventory: enInventory,
      leave: enLeave,
      notifications: enNotifications,
      organizations: enOrganizations,
      procurement: enProcurement,
      projects: enProjects,
      sales: enSales,
      search: enSearch,
      settings: enSettings,
      sync: enSync,
      tenders: enTenders,
      timesheets: enTimesheets,
      users: enUsers,
      workflows: enWorkflows,
    },
  },
  ar: {
    common: {
      ...arCommon,
      access: arAccess,
      approvals: arApprovals,
      attendance: arAttendance,
      audit: arAudit,
      calendar: arCalendar,
      communication: arCommunication,
      contracts: arContracts,
      crm: arCrm,
      documents: arDocuments,
      employees: arEmployees,
      employeeServices: arEmployeeServices,
      finance: arFinance,
      formBuilder: arFormBuilder,
      inventory: arInventory,
      leave: arLeave,
      notifications: arNotifications,
      organizations: arOrganizations,
      procurement: arProcurement,
      projects: arProjects,
      sales: arSales,
      search: arSearch,
      settings: arSettings,
      sync: arSync,
      tenders: arTenders,
      timesheets: arTimesheets,
      users: arUsers,
      workflows: arWorkflows,
    },
  },
} as const;
