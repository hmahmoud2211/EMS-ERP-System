import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useToday } from '@/hooks/useToday';
import { useViewFilter } from '@/hooks/useViewFilter';
import { usePermissions } from '@/permissions';

import type { SupplierPriceRead } from '../api/suppliersApi';
import { usePriceRow } from './usePriceRow';
import { MANAGE_SUPPLIERS, SEE_PRICES, supplierPrices } from './useProcurementQueries';
import { useSupplierFilter } from './useSupplierFilter';

/** What suppliers ask for their products: all that was recorded, or what holds today. */
export function useSupplierPricesScreen() {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const allowed = can(SEE_PRICES);
  const today = useToday();
  const search = useListSearch();
  const row = usePriceRow();
  const supplier = useSupplierFilter(allowed);
  const view = useViewFilter(t('procurement.prices.show'), [
    { value: 'today', label: t('procurement.prices.today'), filters: { valid_on: today } },
  ]);
  return {
    allowed,
    search,
    filter: view.filter,
    supplier: supplier.picker,
    filtered: search.filtered || view.filtered || supplier.filtered,
    clear: () => {
      search.clear();
      view.clear();
      supplier.clear();
    },
    query: supplierPrices.useList(search.term, allowed, { ...view.filters, ...supplier.filters }),
    row: (price: SupplierPriceRead) => row(price, { withSupplier: true }),
    create: can(MANAGE_SUPPLIERS)
      ? {
          label: t('procurement.prices.new'),
          onPress: () => router.push(ROUTES.newSupplierPrice),
        }
      : null,
  };
}
