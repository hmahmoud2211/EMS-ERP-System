import { apiClient, resourceApi, type Schema } from '@/api';

export type PurchaseRequestListItem = Schema<'PurchaseRequestListItem'>;
export type PurchaseRequestRead = Schema<'PurchaseRequestRead'>;
export type PurchaseRequestLineRead = Schema<'PurchaseRequestLineRead'>;
export type PurchaseRequestStatus = Schema<'PurchaseRequestStatus'>;
export type RfqListItem = Schema<'RfqListItem'>;
export type RfqRead = Schema<'RfqRead'>;
export type RfqLineRead = Schema<'RfqLineRead'>;
export type RfqStatus = Schema<'RfqStatus'>;
export type RfqSupplierRead = Schema<'RfqSupplierRead'>;
export type SupplierResponse = Schema<'SupplierResponse'>;
export type SupplierQuotationRead = Schema<'SupplierQuotationRead'>;
export type QuotationComparison = Schema<'QuotationComparison'>;
export type ComparedQuotation = Schema<'ComparedQuotation'>;
export type NamedProduct = Schema<'NamedProduct'>;
export type UnitSummary = Schema<'UnitSummary'>;

/** What somebody asks to be purchased (D-167). */
export const purchaseRequestsApi = resourceApi<
  PurchaseRequestListItem,
  PurchaseRequestRead,
  Schema<'PurchaseRequestCreate'>,
  Schema<'PurchaseRequestUpdate'>
>('/purchase-requests');

type Headers = Record<string, string>;
const ofRfq = (rfqId: string, part: string) => `/rfqs/${encodeURIComponent(rfqId)}/${part}`;

/** What suppliers are asked to quote for, and who is asked (D-168). */
export const rfqsApi = {
  ...resourceApi<RfqListItem, RfqRead, Schema<'RfqCreate'>, Schema<'RfqUpdate'>>('/rfqs'),
  async ask(rfqId: string, body: Schema<'RfqSupplierWrite'>, headers?: Headers): Promise<RfqRead> {
    const url = ofRfq(rfqId, 'suppliers');
    const { data } = await apiClient.post<RfqRead>(url, body, { headers });
    return data;
  },
  async dontAsk(rfqId: string, askedId: string): Promise<void> {
    await apiClient.delete(ofRfq(rfqId, `suppliers/${encodeURIComponent(askedId)}`));
  },
  async decline(
    rfqId: string,
    askedId: string,
    note: string | null,
    headers?: Headers,
  ): Promise<RfqRead> {
    const url = ofRfq(rfqId, `suppliers/${encodeURIComponent(askedId)}/actions/decline`);
    const { data } = await apiClient.post<RfqRead>(url, { note }, { headers });
    return data;
  },
  /** The quotations side by side, in one currency (`procurement.prices.view`). */
  async comparison(rfqId: string, signal?: AbortSignal): Promise<QuotationComparison> {
    const { data } = await apiClient.get<QuotationComparison>(ofRfq(rfqId, 'comparison'), {
      signal,
    });
    return data;
  },
};

/** What the suppliers answered (`procurement.prices.view`). */
export const supplierQuotationsApi = resourceApi<
  Schema<'SupplierQuotationListItem'>,
  SupplierQuotationRead,
  Schema<'SupplierQuotationCreate'>,
  Schema<'SupplierQuotationUpdate'>
>('/supplier-quotations');
