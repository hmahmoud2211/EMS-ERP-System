import { useQuery } from '@tanstack/react-query';

import { resourceQueries, useInfiniteListQuery } from '@/api';
import { AFTER_APPROVAL_ACTION } from '@/features/approvals';

import { purchaseRequestsApi, rfqsApi, supplierQuotationsApi } from '../api/purchasingApi';
import {
  evaluationsApi,
  supplierBankAccountsApi,
  supplierCategoriesApi,
  type SupplierContactRead,
  supplierContactsApi,
  supplierPricesApi,
  suppliersApi,
} from '../api/suppliersApi';

/** The grants of the module (PERMISSIONS §4.4). */
export const VIEW = 'procurement.view';
export const MANAGE_SUPPLIERS = 'procurement.suppliers.manage';
export const SEE_PRICES = 'procurement.prices.view';
export const MANAGE_BANK_DETAILS = 'procurement.bank_details.manage';
export const ASK = 'procurement.requests.create';
export const MANAGE_RFQS = 'procurement.rfqs.manage';
export const COMPARE = 'procurement.quotations.compare';

export const suppliers = resourceQueries('suppliers', suppliersApi, { counted: true });
export const supplierCategories = resourceQueries('supplier-categories', supplierCategoriesApi);
export const supplierPrices = resourceQueries('supplier-prices', supplierPricesApi);
export const bankAccounts = resourceQueries('supplier-bank-accounts', supplierBankAccountsApi);
export const purchaseRequests = resourceQueries('purchase-requests', purchaseRequestsApi, {
  counted: true,
});
export const rfqs = resourceQueries('rfqs', rfqsApi, { counted: true });
export const supplierQuotations = resourceQueries('supplier-quotations', supplierQuotationsApi);

/** What a supplier's change shows in: whatever names it. */
export const AFTER_SUPPLIER_CHANGE = [
  suppliers.keys.all,
  supplierPrices.keys.all,
  bankAccounts.keys.all,
  rfqs.keys.all,
];
/** A request's change shows in its approval too, and its lines in what is asked for them. */
export const AFTER_REQUEST_CHANGE = [
  purchaseRequests.keys.all,
  rfqs.keys.all,
  ...AFTER_APPROVAL_ACTION,
];
/** The comparison is under its request for quotation's keys. */
export const AFTER_RFQ_CHANGE = [rfqs.keys.all, supplierQuotations.keys.all];

const contactsQuery = (supplierId: string) => ({
  queryKey: [...suppliers.keys.detail(supplierId), 'contacts'],
  queryFn: ({ signal }: { signal: AbortSignal }) => supplierContactsApi(supplierId).all(signal),
});

/** The people to talk to at a supplier. */
export function useSupplierContactsQuery(supplierId: string | null, enabled = true) {
  const id = supplierId ?? '';
  return useQuery({ ...contactsQuery(id), enabled: enabled && id !== '' });
}

/** One of them, from the supplier's list. */
export function useSupplierContactQuery(supplierId: string, contactId: string, enabled: boolean) {
  return useQuery({
    ...contactsQuery(supplierId),
    enabled,
    select: (contacts): SupplierContactRead => {
      const contact = contacts.find(({ id }) => id === contactId);
      if (!contact) throw new Error('The contact is gone.');
      return contact;
    },
  });
}

/** How a supplier did, the latest first. */
export function useEvaluationsQuery(supplierId: string) {
  return useInfiniteListQuery({
    queryKey: [...suppliers.keys.detail(supplierId), 'evaluations'],
    fetchPage: (request) => evaluationsApi(supplierId).list('', request),
    enabled: supplierId !== '',
  });
}

/** The quotations for a request side by side. */
export function useComparisonQuery(rfqId: string, enabled: boolean) {
  return useQuery({
    queryKey: [...rfqs.keys.detail(rfqId), 'comparison'],
    queryFn: ({ signal }) => rfqsApi.comparison(rfqId, signal),
    enabled: enabled && rfqId !== '',
  });
}
