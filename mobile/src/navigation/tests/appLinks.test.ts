import { appLinkRoute } from '../appLinks';
import { recordRoute } from '../recordRoutes';

const ID = '0199f0a0-0000-7000-8000-000000000001';

describe('links from the API', () => {
  it('opens the routes it may, with the record’s id', () => {
    expect(appLinkRoute(`/requests/${ID}`)).toEqual({
      pathname: '/requests/[requestId]',
      params: { requestId: ID },
    });
    expect(appLinkRoute(`/requests/tasks/${ID}`)).toEqual({
      pathname: '/requests/tasks/[taskId]',
      params: { taskId: ID },
    });
    expect(appLinkRoute(`/documents/${ID}`)).toEqual({
      pathname: '/documents/[documentId]',
      params: { documentId: ID },
    });
    expect(appLinkRoute('/requests/unassigned')).toBe('/requests/unassigned');
  });

  it('opens the part of an employee’s profile a reminder is about', () => {
    expect(appLinkRoute(`/directory/${ID}`)).toEqual({
      pathname: '/employees/[employeeId]',
      params: { employeeId: ID },
    });
    for (const tab of ['contracts', 'career']) {
      expect(appLinkRoute(`/directory/${ID}/${tab}`)).toEqual({
        pathname: '/employees/[employeeId]',
        params: { employeeId: ID, tab },
      });
    }
    expect(appLinkRoute('/profile/employment/career')).toEqual({
      pathname: '/profile/employment',
      params: { tab: 'career' },
    });
  });

  it('opens one’s own attendance, and what one asked for about it', () => {
    expect(appLinkRoute('/attendance')).toBe('/attendance');
    expect(appLinkRoute(`/attendance/corrections/${ID}`)).toEqual({
      pathname: '/attendance/corrections/[correctionId]',
      params: { correctionId: ID },
    });
    expect(appLinkRoute(`/attendance/overtime/${ID}`)).toEqual({
      pathname: '/attendance/overtime/[overtimeId]',
      params: { overtimeId: ID },
    });
  });

  it("opens one's own leave, from what became of it", () => {
    expect(appLinkRoute(`/leave/requests/${ID}`)).toEqual({
      pathname: '/leave/requests/[leaveRequestId]',
      params: { leaveRequestId: ID },
    });
  });

  it('opens a task that was given to somebody', () => {
    expect(appLinkRoute(`/projects/tasks/${ID}`)).toEqual({
      pathname: '/projects/tasks/[taskId]',
      params: { taskId: ID },
    });
  });

  it("opens one's own timesheet, from what became of it", () => {
    expect(appLinkRoute(`/timesheets/${ID}`)).toEqual({
      pathname: '/timesheets/[timesheetId]',
      params: { timesheetId: ID },
    });
  });

  it('opens the customer, lead, opportunity, or activity that somebody is told about', () => {
    const opens = [
      ['customers', '/crm/customers/[customerId]', { customerId: ID }],
      ['leads', '/crm/leads/[leadId]', { leadId: ID }],
      ['opportunities', '/crm/opportunities/[opportunityId]', { opportunityId: ID }],
      ['activities', '/crm/activities/[activityId]', { activityId: ID }],
    ] as const;
    for (const [records, pathname, params] of opens) {
      expect(appLinkRoute(`/crm/${records}/${ID}`)).toEqual({ pathname, params });
    }
  });

  it('opens the quotation or the tender that somebody is told about or found', () => {
    expect(appLinkRoute(`/sales/quotations/${ID}`)).toEqual({
      pathname: '/sales/[quotationId]',
      params: { quotationId: ID },
    });
    expect(appLinkRoute(`/tenders/${ID}`)).toEqual({
      pathname: '/tenders/[tenderId]',
      params: { tenderId: ID },
    });
    expect(appLinkRoute(`/contracts/${ID}`)).toEqual({
      pathname: '/contracts/[contractId]',
      params: { contractId: ID },
    });
    expect(appLinkRoute(`/contract-variations/${ID}`)).toEqual({
      pathname: '/contracts/variations/[variationId]',
      params: { variationId: ID },
    });
  });

  it('opens the product that a search found', () => {
    expect(appLinkRoute(`/inventory/products/${ID}`)).toEqual({
      pathname: '/inventory/products/[productId]',
      params: { productId: ID },
    });
    expect(recordRoute('inventory.product', ID)).toEqual({
      pathname: '/inventory/products/[productId]',
      params: { productId: ID },
    });
  });

  it('opens what is purchased, and the suppliers, from a search or an approval', () => {
    const routes = [
      ['suppliers', 'procurement.supplier', '/procurement/suppliers/[supplierId]', 'supplierId'],
      [
        'requests',
        'procurement.purchase_request',
        '/procurement/requests/[purchaseRequestId]',
        'purchaseRequestId',
      ],
      ['rfqs', 'procurement.rfq', '/procurement/rfqs/[rfqId]', 'rfqId'],
      [
        'orders',
        'procurement.purchase_order',
        '/procurement/orders/[purchaseOrderId]',
        'purchaseOrderId',
      ],
      [
        'receipts',
        'procurement.goods_receipt',
        '/procurement/receipts/[goodsReceiptId]',
        'goodsReceiptId',
      ],
      [
        'invoices',
        'procurement.supplier_invoice',
        '/procurement/invoices/[supplierInvoiceId]',
        'supplierInvoiceId',
      ],
    ] as const;
    for (const [path, record, pathname, param] of routes) {
      const route = { pathname, params: { [param]: ID } };
      expect(appLinkRoute(`/procurement/${path}/${ID}`)).toEqual(route);
      expect(recordRoute(record, ID)).toEqual(route);
    }
  });

  it.each([
    null,
    undefined,
    '',
    '/admin/users',
    `/requests/${ID}/edit`,
    `/requests/${ID}?then=/admin/users`,
    `https://example.test/requests/${ID}`,
    '/requests/../admin/users',
    `/directory/${ID}/bank-accounts`,
    `/directory/${ID}/contracts/${ID}`,
    '/profile/employment/contact-details',
    '/attendance/board',
    `/attendance/corrections/${ID}/edit`,
    `/leave/requests/${ID}/documents`,
    '/timesheets/board',
    `/timesheets/activities/${ID}`,
    '/crm/pipeline',
    `/crm/opportunities/${ID}/move`,
    `/sales/${ID}`,
    `/sales/quotations/${ID}/revisions`,
    '/tenders/deadlines',
    `/tenders/${ID}/offers`,
    `/contracts/${ID}/variations`,
    `/contract-variations/${ID}/edit`,
    `/projects/${ID}/edit`,
    '/projects/new',
    '/inventory/scan',
    `/inventory/products/${ID}/edit`,
    '/procurement/bank-accounts',
    `/procurement/rfqs/${ID}/compare`,
    `/procurement/orders/${ID}/edit`,
    '/procurement/tolerances',
  ])('opens nothing for %s', (link) => {
    expect(appLinkRoute(link)).toBeNull();
  });
});

describe('the record a request is about', () => {
  it('opens in its own screen where the app has one', () => {
    expect(recordRoute('attendance.correction', ID)).toEqual({
      pathname: '/attendance/corrections/[correctionId]',
      params: { correctionId: ID },
    });
    expect(recordRoute('attendance.overtime_request', ID)).toEqual({
      pathname: '/attendance/overtime/[overtimeId]',
      params: { overtimeId: ID },
    });
    expect(recordRoute('leave.request', ID)).toEqual({
      pathname: '/leave/requests/[leaveRequestId]',
      params: { leaveRequestId: ID },
    });
    expect(recordRoute('timesheets.timesheet', ID)).toEqual({
      pathname: '/timesheets/[timesheetId]',
      params: { timesheetId: ID },
    });
    expect(recordRoute('crm.opportunity', ID)).toEqual({
      pathname: '/crm/opportunities/[opportunityId]',
      params: { opportunityId: ID },
    });
    expect(recordRoute('contracts.contract', ID)).toEqual({
      pathname: '/contracts/[contractId]',
      params: { contractId: ID },
    });
    expect(recordRoute('contracts.variation', ID)).toEqual({
      pathname: '/contracts/variations/[variationId]',
      params: { variationId: ID },
    });
    expect(recordRoute('projects.project', ID)).toEqual({
      pathname: '/projects/[projectId]',
      params: { projectId: ID },
    });
    expect(recordRoute('synthetic.thing', ID)).toBeNull();
  });
});
