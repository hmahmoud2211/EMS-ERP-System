import type { Href } from 'expo-router';

import type { AppIconName } from '@/components';
import { ROUTES } from '@/config/routes';
import type { EntryRequirement } from '@/permissions';
import type { StatusTone } from '@/theme';

export interface QuickActionEntry {
  /** Its label is `nav.quick.<id>`. */
  id:
    | 'check'
    | 'leave'
    | 'time'
    | 'request'
    | 'event'
    | 'document'
    | 'lead'
    | 'followUp'
    | 'scan'
    | 'employee'
    | 'entry'
    | 'announcement';
  icon: AppIconName;
  tone: 'brand' | StatusTone;
  /** The module it belongs to, which the user must be able to open. */
  module: string;
  requires?: EntryRequirement;
  /** `today` is the calendar date, for what starts on a day. */
  href: (today: string) => Href;
}

/**
 * What can be started from anywhere, in order (DESIGN_SYSTEM §10): an allowlist, each with the
 * same permissions as the button on its own screen. A module adds its action with its first form.
 */
export const QUICK_ACTIONS: readonly QuickActionEntry[] = [
  {
    id: 'check',
    icon: 'clock-in',
    tone: 'success',
    module: 'attendance',
    requires: { own: 'attendance' },
    href: () => ROUTES.attendance,
  },
  {
    id: 'leave',
    icon: 'beach',
    tone: 'info',
    module: 'leave',
    // Without approvals there is nobody to ask.
    requires: { own: 'leave', module: 'approvals' },
    href: () => ROUTES.newLeaveRequest,
  },
  {
    id: 'time',
    icon: 'timer-plus-outline',
    tone: 'accent',
    module: 'timesheets',
    requires: { own: 'timesheets' },
    href: (today) => ({ pathname: ROUTES.timesheetWeek, params: { day: today } }),
  },
  {
    id: 'request',
    icon: 'clipboard-text-outline',
    tone: 'brand',
    module: 'approvals',
    requires: { permissions: { permission: 'approvals.requests.create' } },
    href: () => ROUTES.requestCatalog,
  },
  {
    id: 'event',
    icon: 'calendar-plus',
    tone: 'warning',
    module: 'calendar',
    requires: { permissions: { permission: 'calendar.events.create' } },
    href: (today) => ({ pathname: ROUTES.newCalendarEvent, params: { date: today } }),
  },
  {
    id: 'document',
    icon: 'upload-outline',
    tone: 'info',
    module: 'documents',
    requires: { permissions: { permission: 'documents.create' } },
    href: () => ROUTES.uploadDocument,
  },
  {
    id: 'lead',
    icon: 'star-outline',
    tone: 'warning',
    module: 'crm',
    requires: { permissions: { permission: 'crm.create' } },
    href: () => ROUTES.newLead,
  },
  {
    id: 'followUp',
    icon: 'phone-outline',
    tone: 'success',
    module: 'crm',
    requires: { permissions: { permission: 'crm.activities.manage' } },
    href: () => ROUTES.newCrmActivity,
  },
  {
    id: 'scan',
    icon: 'barcode-scan',
    tone: 'info',
    module: 'inventory',
    requires: { permissions: { permission: 'inventory.view' } },
    href: () => ROUTES.scanProduct,
  },
  {
    id: 'employee',
    icon: 'account-plus-outline',
    tone: 'success',
    module: 'employees',
    requires: { permissions: { permission: 'employees.create' } },
    href: () => ROUTES.newEmployee,
  },
  {
    id: 'entry',
    icon: 'scale-balance',
    tone: 'accent',
    module: 'finance',
    requires: { permissions: { permission: 'finance.journal_entries.create' } },
    href: () => ROUTES.newJournalEntry,
  },
  {
    id: 'announcement',
    icon: 'bullhorn-outline',
    tone: 'warning',
    module: 'communication',
    requires: { permissions: { permission: 'communication.announcements.publish' } },
    href: () => ROUTES.newAnnouncement,
  },
];
