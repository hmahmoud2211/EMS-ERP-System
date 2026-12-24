import type { AppIconName } from '@/components';
import type { StatusTone } from '@/theme';

import type { RfqStatus, SupplierResponse } from '../api/purchasingApi';
import type { SupplierApproval } from '../api/suppliersApi';

/** What the approval engine, the documents, and the search call the module's records. */
export const SUPPLIER = 'procurement.supplier';
export const PURCHASE_REQUEST = 'procurement.purchase_request';
export const RFQ = 'procurement.rfq';
export const SUPPLIER_QUOTATION = 'procurement.supplier_quotation';

/** The API's limits (`app.modules.procurement.schemas`). */
export const PRICE = { whole: 12, decimals: 4 };
export const QUANTITY = { whole: 9, decimals: 4 };
export const DAYS = { min: 0, max: 730 };
export const MAX_NOTE = 500;
export const MAX_SELECTION_REASON = 1000;
export const MAX_REQUEST_LINES = 100;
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
