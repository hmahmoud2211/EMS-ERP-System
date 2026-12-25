import type { AppIconName } from '@/components';

interface RecordKind {
  /** The module it belongs to: without it, there is nothing of this kind to find. */
  module: string;
  icon: AppIconName;
}

/** The kinds of records search finds (D-094), each named under `search.kinds.<key>`. */
export const RECORD_KINDS = {
  'employees.employee': { module: 'employees', icon: 'account-outline' },
  'documents.document': { module: 'documents', icon: 'file-document-outline' },
  'approvals.generic_request': { module: 'approvals', icon: 'clipboard-text-outline' },
  'calendar.event': { module: 'calendar', icon: 'calendar' },
  'crm.customer': { module: 'crm', icon: 'handshake-outline' },
  'crm.lead': { module: 'crm', icon: 'star-outline' },
  'crm.opportunity': { module: 'crm', icon: 'bullseye-arrow' },
  'sales.quotation': { module: 'sales', icon: 'file-document-multiple-outline' },
  'inventory.product': { module: 'inventory', icon: 'package-variant-closed' },
  'procurement.supplier': { module: 'procurement', icon: 'truck-outline' },
  'procurement.purchase_request': { module: 'procurement', icon: 'cart-outline' },
  'procurement.rfq': { module: 'procurement', icon: 'email-outline' },
  'procurement.purchase_order': { module: 'procurement', icon: 'clipboard-list-outline' },
  'procurement.goods_receipt': { module: 'procurement', icon: 'package-variant-closed' },
  'procurement.supplier_invoice': { module: 'procurement', icon: 'file-document-outline' },
} as const satisfies Record<string, RecordKind>;

export type RecordKindId = keyof typeof RECORD_KINDS;

export const RECORD_KIND_IDS = Object.keys(RECORD_KINDS) as RecordKindId[];

/** A kind from a newer API, which this app doesn't know, has no entry. */
export function isRecordKind(entityType: string): entityType is RecordKindId {
  return Object.prototype.hasOwnProperty.call(RECORD_KINDS, entityType);
}
