import { useLocalSearchParams } from 'expo-router';

import { usePermissions } from '@/permissions';

import { useInvoiceActions } from './useInvoiceActions';
import { useInvoiceText } from './useInvoiceText';
import { DECIDE, SEE_INVOICES, supplierInvoices } from './useProcurementQueries';

/** One invoice of a supplier: what it bills, what of it doesn't match, and who decided. */
export function useSupplierInvoiceScreen() {
  const { can } = usePermissions();
  const { supplierInvoiceId = '' } = useLocalSearchParams<{ supplierInvoiceId: string }>();
  const allowed = can(SEE_INVOICES);
  const query = supplierInvoices.useOne(supplierInvoiceId, allowed);
  const invoice = query.data;
  const waits = invoice?.status === 'exception';
  return {
    allowed,
    query,
    invoice,
    text: useInvoiceText(invoice),
    /** Whoever had a part in the purchase doesn't decide (SoD-05), though they usually may. */
    involved: waits && can(DECIDE) && !invoice.can_decide,
    ...useInvoiceActions(invoice),
  };
}
