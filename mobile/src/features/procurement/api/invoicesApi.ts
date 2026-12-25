import { apiClient, resourceApi, type Schema } from '@/api';

export type SupplierInvoiceListItem = Schema<'SupplierInvoiceListItem'>;
export type SupplierInvoiceRead = Schema<'SupplierInvoiceRead'>;
export type SupplierInvoiceStatus = Schema<'SupplierInvoiceStatus'>;
export type InvoiceProblem = Schema<'InvoiceProblem'>;
export type LandedCostRead = Schema<'LandedCostRead'>;
export type ChargeKind = Schema<'ChargeKind'>;
export type SpreadBasis = Schema<'SpreadBasis'>;
export type ProcurementSettings = Schema<'ProcurementSettingsRead'>;

/** What suppliers bill (`procurement.supplier_invoices.view`), compared with what was ordered and
 * came (D-171). */
export const supplierInvoicesApi = resourceApi<
  SupplierInvoiceListItem,
  SupplierInvoiceRead,
  Schema<'SupplierInvoiceCreate'>,
  never
>('/supplier-invoices');

/** How far an invoice may differ and still match. */
export const procurementSettingsApi = {
  async read(signal?: AbortSignal): Promise<ProcurementSettings> {
    const { data } = await apiClient.get<ProcurementSettings>('/procurement-settings', { signal });
    return data;
  },
  async replace(body: Schema<'ProcurementSettingsUpdate'>): Promise<ProcurementSettings> {
    const { data } = await apiClient.put<ProcurementSettings>('/procurement-settings', body);
    return data;
  },
};
