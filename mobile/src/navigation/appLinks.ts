import type { Href } from 'expo-router';

import { ROUTES } from '@/config/routes';

const ID = '([0-9a-f-]{36})';

/**
 * The app's routes that the API may link to, from a notification or a search result (D-091): an
 * allowlist, so a link can only open one of these screens, with a record's id and nothing else.
 */
const LINKS: readonly { pattern: RegExp; route: (id: string) => Href }[] = [
  {
    pattern: new RegExp(`^/requests/${ID}$`),
    route: (requestId) => ({ pathname: ROUTES.request, params: { requestId } }),
  },
  {
    pattern: new RegExp(`^/requests/tasks/${ID}$`),
    route: (taskId) => ({ pathname: ROUTES.approvalTask, params: { taskId } }),
  },
  {
    pattern: new RegExp(`^/documents/${ID}$`),
    route: (documentId) => ({ pathname: ROUTES.document, params: { documentId } }),
  },
  {
    // The API names somebody's page in the staff directory, which the app shows to whoever may
    // only read that, too.
    pattern: new RegExp(`^/directory/${ID}$`),
    route: (employeeId) => ({ pathname: ROUTES.employee, params: { employeeId } }),
  },
  // A reminder to HR, about an employee's contract or certificate, and to the employee.
  ...(['contracts', 'career'] as const).map((tab) => ({
    pattern: new RegExp(`^/directory/${ID}/${tab}$`),
    route: (employeeId: string) => ({ pathname: ROUTES.employee, params: { employeeId, tab } }),
  })),
  {
    pattern: /^\/profile\/employment\/career$/,
    route: () => ({ pathname: ROUTES.ownEmployment, params: { tab: 'career' } }),
  },
  {
    pattern: new RegExp(`^/calendar/${ID}$`),
    route: (eventId) => ({ pathname: ROUTES.calendarEvent, params: { eventId } }),
  },
  { pattern: /^\/requests\/unassigned$/, route: () => ROUTES.unassignedTasks },
  // What became of a correction or overtime one asked for.
  {
    pattern: new RegExp(`^/attendance/corrections/${ID}$`),
    route: (correctionId) => ({ pathname: ROUTES.attendanceCorrection, params: { correctionId } }),
  },
  {
    pattern: new RegExp(`^/attendance/overtime/${ID}$`),
    route: (overtimeId) => ({ pathname: ROUTES.overtimeRequest, params: { overtimeId } }),
  },
  // Leave of one's own: what became of it, and what HR entered or took back.
  {
    pattern: new RegExp(`^/leave/requests/${ID}$`),
    route: (leaveRequestId) => ({ pathname: ROUTES.leaveRequest, params: { leaveRequestId } }),
  },
  // A timesheet of one's own: what became of it, and that it was opened again.
  {
    pattern: new RegExp(`^/timesheets/${ID}$`),
    route: (timesheetId) => ({ pathname: ROUTES.timesheet, params: { timesheetId } }),
  },
  // What somebody was put in charge of, a reminder of an activity, and what a search found.
  {
    pattern: new RegExp(`^/crm/customers/${ID}$`),
    route: (customerId) => ({ pathname: ROUTES.customer, params: { customerId } }),
  },
  {
    pattern: new RegExp(`^/crm/leads/${ID}$`),
    route: (leadId) => ({ pathname: ROUTES.lead, params: { leadId } }),
  },
  {
    pattern: new RegExp(`^/crm/opportunities/${ID}$`),
    route: (opportunityId) => ({ pathname: ROUTES.opportunity, params: { opportunityId } }),
  },
  {
    pattern: new RegExp(`^/crm/activities/${ID}$`),
    route: (activityId) => ({ pathname: ROUTES.crmActivity, params: { activityId } }),
  },
  // A quotation or a tender somebody was put in charge of, or was asked to approve, a reminder of
  // a tender's deadline, and what a search found.
  {
    pattern: new RegExp(`^/sales/quotations/${ID}$`),
    route: (quotationId) => ({ pathname: ROUTES.quotation, params: { quotationId } }),
  },
  {
    pattern: new RegExp(`^/tenders/${ID}$`),
    route: (tenderId) => ({ pathname: ROUTES.tender, params: { tenderId } }),
  },
  // A contract somebody was put in charge of, asked to approve, or reminded of, its variations'
  // approvals, and what a search found.
  {
    pattern: new RegExp(`^/contracts/${ID}$`),
    route: (contractId) => ({ pathname: ROUTES.customerContract, params: { contractId } }),
  },
  {
    pattern: new RegExp(`^/contract-variations/${ID}$`),
    route: (variationId) => ({ pathname: ROUTES.variation, params: { variationId } }),
  },
  // A project somebody manages or works on from now on, and what a search found.
  {
    pattern: new RegExp(`^/projects/${ID}$`),
    route: (projectId) => ({ pathname: ROUTES.project, params: { projectId } }),
  },
  // A task that was given to somebody.
  {
    pattern: new RegExp(`^/projects/tasks/${ID}$`),
    route: (taskId) => ({ pathname: ROUTES.projectTask, params: { taskId } }),
  },
  // A product that a search found.
  {
    pattern: new RegExp(`^/inventory/products/${ID}$`),
    route: (productId) => ({ pathname: ROUTES.product, params: { productId } }),
  },
  // A purchase request somebody was asked to approve, and the suppliers, purchase requests, and
  // requests for quotation that a search found.
  {
    pattern: new RegExp(`^/procurement/suppliers/${ID}$`),
    route: (supplierId) => ({ pathname: ROUTES.supplier, params: { supplierId } }),
  },
  {
    pattern: new RegExp(`^/procurement/requests/${ID}$`),
    route: (purchaseRequestId) => ({
      pathname: ROUTES.purchaseRequest,
      params: { purchaseRequestId },
    }),
  },
  {
    pattern: new RegExp(`^/procurement/rfqs/${ID}$`),
    route: (rfqId) => ({ pathname: ROUTES.rfq, params: { rfqId } }),
  },
  // The same for orders, what came, and what was billed.
  {
    pattern: new RegExp(`^/procurement/orders/${ID}$`),
    route: (purchaseOrderId) => ({ pathname: ROUTES.purchaseOrder, params: { purchaseOrderId } }),
  },
  {
    pattern: new RegExp(`^/procurement/receipts/${ID}$`),
    route: (goodsReceiptId) => ({ pathname: ROUTES.goodsReceipt, params: { goodsReceiptId } }),
  },
  {
    pattern: new RegExp(`^/procurement/invoices/${ID}$`),
    route: (supplierInvoiceId) => ({
      pathname: ROUTES.supplierInvoice,
      params: { supplierInvoiceId },
    }),
  },
  // A day of one's own that was closed without a check-out.
  { pattern: /^\/attendance$/, route: () => ROUTES.attendance },
  { pattern: /^\/calendar$/, route: () => ROUTES.calendar },
];

/** Where an API link leads in this app, or null for one it doesn't know. */
export function appLinkRoute(link: string | null | undefined): Href | null {
  if (!link) return null;
  for (const { pattern, route } of LINKS) {
    const match = pattern.exec(link);
    if (match) return route(match[1] ?? '');
  }
  return null;
}
