import type { ComponentType } from 'react';

import { AttendanceWidget } from '@/features/attendance';
import { AnnouncementsWidget } from '@/features/communication';
import { OpenOrdersWidget } from '@/features/employee-services';
import { AwayWidget, LeaveWidget } from '@/features/leave';
import { TimesheetWidget } from '@/features/timesheets';

import { OrganizationWidget } from '../components/OrganizationWidget';
import { ProfileWidget } from '../components/ProfileWidget';
import { SecurityWidget } from '../components/SecurityWidget';
import type { WidgetRequirement } from '../utils/widgetAccess';

export interface HomeWidget {
  id: string;
  requires?: WidgetRequirement;
  Component: ComponentType;
}

/**
 * Home's widgets, in order (Rule §4, D-083): an allowlist, each shown only when the user meets
 * its requirement. Later phases add theirs here; Phase 10 lets users choose and order them.
 */
export const HOME_WIDGETS: readonly HomeWidget[] = [
  {
    id: 'announcements',
    requires: {
      module: 'communication',
      permissions: { permission: 'communication.announcements.view' },
    },
    Component: AnnouncementsWidget,
  },
  {
    id: 'attendance',
    requires: { module: 'attendance', own: 'attendance' },
    Component: AttendanceWidget,
  },
  {
    id: 'timesheet',
    requires: { module: 'timesheets', own: 'timesheets' },
    Component: TimesheetWidget,
  },
  { id: 'leave', requires: { module: 'leave', own: 'leave' }, Component: LeaveWidget },
  {
    id: 'service-orders',
    requires: {
      module: 'employee_services',
      permissions: { allOf: ['employee_services.view', 'employee_services.requests.fulfil'] },
    },
    Component: OpenOrdersWidget,
  },
  {
    id: 'away',
    requires: { module: 'leave', permissions: { permission: 'leave.calendar.view' } },
    Component: AwayWidget,
  },
  { id: 'profile', Component: ProfileWidget },
  { id: 'security', Component: SecurityWidget },
  {
    id: 'organization',
    requires: { permissions: { anyOf: ['users.view', 'organizations.view', 'employees.view'] } },
    Component: OrganizationWidget,
  },
];
