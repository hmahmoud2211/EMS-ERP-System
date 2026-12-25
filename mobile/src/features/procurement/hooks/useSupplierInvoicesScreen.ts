import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useListSort } from '@/hooks/useListSort';
import { useStatusFilter } from '@/hooks/useStatusFilter';
import { usePermissions } from '@/permissions';

import { useInvoiceRow } from './useInvoiceRow';
import { MANAGE_INVOICES, SEE_INVOICES, supplierInvoices, VIEW } from './useProcurementQueries';
import { useSupplierFilter } from './useSupplierFilter';

const STATUSES = ['exception', 'matched', 'approved', 'rejected', 'cancelled'] as const;

/** What suppliers billed (D-171); a link may open it on those that don't match. */
export function useSupplierInvoicesScreen() {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const allowed = can(SEE_INVOICES);
  const { status: asked } = useLocalSearchParams<{ status?: string }>();
  const search = useListSearch();
  const status = useStatusFilter(STATUSES, STATUSES.find((each) => each === asked) ?? null);
  // Suppliers are read with another grant.
  const supplier = useSupplierFilter(can(VIEW));
  const { sort, filters } = useListSort([
    { key: 'newest', label: 'sort.newest' },
    { key: 'due', label: 'procurement.invoices.sortDue', sort: 'due_date' },
    { key: 'dated', label: 'procurement.invoices.sortDated', sort: '-invoice_date' },
    { key: 'number', label: 'sort.number', sort: 'number' },
  ]);
  return {
    allowed,
    search,
    filter: status.filter,
    supplier: can(VIEW) ? supplier.picker : null,
    filtered: search.filtered || status.filtered || supplier.filtered,
    clear: () => {
      search.clear();
      status.clear();
      supplier.clear();
    },
    sort,
    query: supplierInvoices.useList(search.term, allowed, {
      ...status.filters,
      ...supplier.filters,
      ...filters,
    }),
    row: useInvoiceRow(),
    create: can(MANAGE_INVOICES)
      ? {
          label: t('procurement.invoices.new'),
          onPress: () => router.push(ROUTES.newSupplierInvoice),
        }
      : null,
  };
}
