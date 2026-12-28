import type { Href } from 'expo-router';

import { ROUTES } from '@/config/routes';

/**
 * Where a record that another module names by its type opens, such as the document an approval
 * is about. A type with no page of its own gives null.
 */
export function recordRoute(entityType: string, id: string): Href | null {
  switch (entityType) {
    case 'documents.document':
      return { pathname: ROUTES.document, params: { documentId: id } };
    case 'attendance.correction':
      return { pathname: ROUTES.attendanceCorrection, params: { correctionId: id } };
    case 'attendance.overtime_request':
      return { pathname: ROUTES.overtimeRequest, params: { overtimeId: id } };
    case 'leave.request':
      return { pathname: ROUTES.leaveRequest, params: { leaveRequestId: id } };
    case 'timesheets.timesheet':
      return { pathname: ROUTES.timesheet, params: { timesheetId: id } };
    case 'crm.customer':
      return { pathname: ROUTES.customer, params: { customerId: id } };
    case 'crm.lead':
      return { pathname: ROUTES.lead, params: { leadId: id } };
    case 'crm.opportunity':
      return { pathname: ROUTES.opportunity, params: { opportunityId: id } };
    case 'sales.quotation':
      return { pathname: ROUTES.quotation, params: { quotationId: id } };
    case 'contracts.contract':
      return { pathname: ROUTES.customerContract, params: { contractId: id } };
    case 'contracts.variation':
      return { pathname: ROUTES.variation, params: { variationId: id } };
    case 'projects.project':
      return { pathname: ROUTES.project, params: { projectId: id } };
    case 'inventory.product':
      return { pathname: ROUTES.product, params: { productId: id } };
    case 'procurement.supplier':
      return { pathname: ROUTES.supplier, params: { supplierId: id } };
    case 'procurement.purchase_request':
      return { pathname: ROUTES.purchaseRequest, params: { purchaseRequestId: id } };
    case 'procurement.rfq':
      return { pathname: ROUTES.rfq, params: { rfqId: id } };
    case 'procurement.purchase_order':
      return { pathname: ROUTES.purchaseOrder, params: { purchaseOrderId: id } };
    case 'procurement.goods_receipt':
      return { pathname: ROUTES.goodsReceipt, params: { goodsReceiptId: id } };
    case 'procurement.supplier_invoice':
      return { pathname: ROUTES.supplierInvoice, params: { supplierInvoiceId: id } };
    default:
      return null;
  }
}
