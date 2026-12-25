import type { ComponentType } from 'react';

import { HoursWidget, TeamWidget } from '@/features/attendance';
import { AnnouncementsWidget } from '@/features/communication';
import { FollowUpsWidget, PipelineWidget } from '@/features/crm';
import { OpenOrdersWidget } from '@/features/employee-services';
import { DueProductsWidget } from '@/features/inventory';
import { AwayWidget, LeaveWidget } from '@/features/leave';
import { InvoiceExceptionsWidget, OrdersComingWidget } from '@/features/procurement';
import { QuotationsWidget } from '@/features/sales';
import { TimesheetWidget } from '@/features/timesheets';
import type { EntryRequirement } from '@/permissions';

import { SecurityWidget } from '../components/SecurityWidget';

export interface HomeWidget {
  id: string;
  requires?: EntryRequirement;
  /** The whole width of a phone; otherwise half of it, for a single figure. */
  wide?: boolean;
  Component: ComponentType;
}

/**
 * Home's widgets, in order (Rule §4, D-083): an allowlist, each shown only when the user meets
 * its requirement. Later phases add theirs here; Phase 10 lets users choose and order them.
 */
export const HOME_WIDGETS: readonly HomeWidget[] = [
  {
    id: 'timesheet',
    requires: { module: 'timesheets', own: 'timesheets' },
    Component: TimesheetWidget,
  },
  { id: 'leave', requires: { module: 'leave', own: 'leave' }, Component: LeaveWidget },
  {
    id: 'pipeline',
    requires: { module: 'crm', permissions: { permission: 'crm.view' } },
    Component: PipelineWidget,
  },
  {
    id: 'quotations',
    requires: { module: 'sales', permissions: { permission: 'sales.view' } },
    Component: QuotationsWidget,
  },
  {
    id: 'due-products',
    requires: { module: 'inventory', reachesBranch: 'inventory.view' },
    Component: DueProductsWidget,
  },
  {
    id: 'purchase-orders',
    requires: { module: 'procurement', permissions: { permission: 'procurement.view' } },
    Component: OrdersComingWidget,
  },
  {
    id: 'invoice-exceptions',
    requires: {
      module: 'procurement',
      permissions: {
        allOf: ['procurement.supplier_invoices.view', 'procurement.match_exceptions.approve'],
      },
    },
    Component: InvoiceExceptionsWidget,
  },
  {
    id: 'hours',
    requires: { module: 'attendance', own: 'attendance' },
    wide: true,
    Component: HoursWidget,
  },
  {
    id: 'team',
    requires: { module: 'attendance', permissions: { permission: 'attendance.view' } },
    wide: true,
    Component: TeamWidget,
  },
  {
    id: 'away',
    requires: { module: 'leave', permissions: { permission: 'leave.calendar.view' } },
    wide: true,
    Component: AwayWidget,
  },
  {
    id: 'follow-ups',
    requires: { module: 'crm', permissions: { allOf: ['crm.view', 'crm.activities.manage'] } },
    wide: true,
    Component: FollowUpsWidget,
  },
  {
    id: 'service-orders',
    requires: {
      module: 'employee_services',
      permissions: { allOf: ['employee_services.view', 'employee_services.requests.fulfil'] },
    },
    wide: true,
    Component: OpenOrdersWidget,
  },
  {
    id: 'announcements',
    requires: {
      module: 'communication',
      permissions: { permission: 'communication.announcements.view' },
    },
    wide: true,
    Component: AnnouncementsWidget,
  },
  { id: 'security', wide: true, Component: SecurityWidget },
];
