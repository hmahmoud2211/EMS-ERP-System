import { apiClient, resourceApi, type Schema } from '@/api';

export type PurchaseOrderListItem = Schema<'PurchaseOrderListItem'>;
export type PurchaseOrderRead = Schema<'PurchaseOrderRead'>;
export type PurchaseOrderLineRead = Schema<'PurchaseOrderLineRead'>;
export type PurchaseOrderStatus = Schema<'PurchaseOrderStatus'>;
export type GoodsReceiptListItem = Schema<'GoodsReceiptListItem'>;
export type GoodsReceiptRead = Schema<'GoodsReceiptRead'>;
export type GoodsReceiptLineRead = Schema<'GoodsReceiptLineRead'>;
export type QualityInspectionRead = Schema<'QualityInspectionRead'>;
export type PurchaseReturnListItem = Schema<'PurchaseReturnListItem'>;
export type PurchaseReturnRead = Schema<'PurchaseReturnRead'>;
export type ReturnReason = Schema<'ReturnReason'>;

/** What suppliers are asked to deliver, and at which prices (D-169). */
export const purchaseOrdersApi = resourceApi<
  PurchaseOrderListItem,
  PurchaseOrderRead,
  Schema<'PurchaseOrderCreate'>,
  Schema<'PurchaseOrderUpdate'>
>('/purchase-orders');

/** What approved orders commit to and isn't received yet (D-169). */
export async function fetchCommitments(signal?: AbortSignal): Promise<Schema<'CommitmentRead'>> {
  const url = '/purchase-orders/commitments';
  const { data } = await apiClient.get<Schema<'CommitmentRead'>>(url, { signal });
  return data;
}

/** What came (D-170). What was written down stays: goods that weren't there go back. */
export const goodsReceiptsApi = {
  ...resourceApi<GoodsReceiptListItem, GoodsReceiptRead, Schema<'GoodsReceiptCreate'>, never>(
    '/goods-receipts',
  ),
  async inspect(
    receiptId: string,
    body: Schema<'QualityInspectionCreate'>,
    headers?: Record<string, string>,
  ): Promise<GoodsReceiptRead> {
    const url = `/goods-receipts/${encodeURIComponent(receiptId)}/inspections`;
    const { data } = await apiClient.post<GoodsReceiptRead>(url, body, { headers });
    return data;
  },
};

/** What went back to its supplier. */
export const purchaseReturnsApi = resourceApi<
  PurchaseReturnListItem,
  PurchaseReturnRead,
  Schema<'PurchaseReturnCreate'>,
  never
>('/purchase-returns');
