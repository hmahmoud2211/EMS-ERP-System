import type { AppIconName } from '@/components';
import type { StatusTone } from '@/theme';

import type { PurchaseOrderStatus, ReturnReason } from '../api/orderingApi';
import type { RfqStatus, SupplierResponse } from '../api/purchasingApi';
import type { SupplierApproval } from '../api/suppliersApi';

/** What the approval engine, the documents, and the search call the module's records. */
export const SUPPLIER = 'procurement.supplier';
export const PURCHASE_REQUEST = 'procurement.purchase_request';
export const RFQ = 'procurement.rfq';
export const SUPPLIER_QUOTATION = 'procurement.supplier_quotation';
export const PURCHASE_ORDER = 'procurement.purchase_order';
export const GOODS_RECEIPT = 'procurement.goods_receipt';
export const SUPPLIER_INVOICE = 'procurement.supplier_invoice';

/** The API's limits (`app.modules.procurement.schemas`). */
export const PRICE = { whole: 12, decimals: 4 };
export const QUANTITY = { whole: 9, decimals: 4 };
export const DAYS = { min: 0, max: 730 };
export const MAX_NOTE = 500;
export const MAX_SELECTION_REASON = 1000;
export const MAX_REQUEST_LINES = 100;
/** Of a goods receipt or an invoice, and the serial numbers on one line. */
export const MAX_LINES = 100;
export const MAX_SERIALS = 200;
export const SCORE_PARTS = ['quality', 'delivery', 'price', 'service'] as const;

interface Look {
  tone: StatusTone;
  icon: AppIconName;
}
export const APPROVAL_LOOKS: Record<SupplierApproval, Look> = {
  unreviewed: { tone: 'warning', icon: 'help-circle-outline' },
  approved: { tone: 'success', icon: 'check-decagram-outline' },
  refused: { tone: 'danger', icon: 'close-circle-outline' },
};
export const RESPONSE_LOOKS: Record<SupplierResponse, Look> = {
  waiting: { tone: 'warning', icon: 'clock-outline' },
  quoted: { tone: 'success', icon: 'check-circle-outline' },
  declined: { tone: 'neutral', icon: 'cancel' },
};

/** Suppliers may be asked, and the last day to answer moved, in these. */
export const RFQ_OPEN: readonly RfqStatus[] = ['draft', 'sent'];

/** What was approved of an order isn't changed in these, only how it comes; the rest is another
 * revision. */
export const ORDER_APPROVED: readonly PurchaseOrderStatus[] = [
  'approved',
  'sent',
  'partially_received',
];
/** The supplier has it, and more may come. */
export const ORDER_OPEN: readonly PurchaseOrderStatus[] = ['sent', 'partially_received'];
/** The supplier has it, or had it, so it may bill it. */
export const ORDER_WITH_SUPPLIER: readonly PurchaseOrderStatus[] = [
  ...ORDER_OPEN,
  'received',
  'billed',
  'closed',
];

/** Why somebody sends goods back; `rejected` is an inspection's alone. */
export const RETURN_REASONS = [
  'damaged',
  'wrong_item',
  'not_needed',
  'correction',
] as const satisfies readonly ReturnReason[];
export const CHARGE_KINDS = ['delivery', 'customs', 'insurance', 'handling', 'other'] as const;
export const SPREAD_BASES = ['value', 'quantity'] as const;
