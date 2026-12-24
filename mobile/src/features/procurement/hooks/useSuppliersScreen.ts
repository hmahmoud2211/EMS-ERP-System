import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useListSort } from '@/hooks/useListSort';
import { type ListView, useViewFilter } from '@/hooks/useViewFilter';
import { joinDetails, useLanguage } from '@/localization';
import { usePermissions } from '@/permissions';

import type { SupplierListItem } from '../api/suppliersApi';
import { MANAGE_SUPPLIERS, suppliers, VIEW } from './useProcurementQueries';
import { useProcurementText } from './useProcurementText';

/** The organization's suppliers (D-166): those approved, those that wait for a review, and those
 * out of use. */
export function useSuppliersScreen() {
  const { t } = useTranslation();
  const language = useLanguage();
  const text = useProcurementText();
  const { can } = usePermissions();
  const allowed = can(VIEW);
  const search = useListSearch();
  const views: ListView[] = [
    ...(['approved', 'unreviewed', 'refused'] as const).map((status) => ({
      value: status,
      label: t(`procurement.suppliers.approval.${status}`),
      filters: { approval_status: status, status: 'active' },
    })),
    { value: 'inactive', label: t('records.status.inactive'), filters: { status: 'inactive' } },
  ];
  const view = useViewFilter(t('procurement.suppliers.show'), views);
  const { sort, filters } = useListSort([
    { key: 'number', label: 'sort.number' },
    { key: 'name', label: 'sort.name', sort: language === 'ar' ? 'name_ar' : 'name_en' },
    { key: 'newest', label: 'sort.newest', sort: '-created_at' },
    { key: 'changed', label: 'sort.latestChange', sort: '-updated_at' },
  ]);
  return {
    allowed,
    search,
    filter: view.filter,
    filtered: search.filtered || view.filtered,
    clear: () => {
      search.clear();
      view.clear();
    },
    sort,
    query: suppliers.useList(search.term, allowed, { ...view.filters, ...filters }),
    row: (supplier: SupplierListItem) => ({
      title: text.named(supplier),
      subtitle: joinDetails([supplier.number, ...supplier.categories.map(text.named)]),
      meta: joinDetails([supplier.city, supplier.country_code]) || undefined,
      approval: supplier.approval_status,
      inactive: supplier.status === 'inactive',
      onPress: () =>
        router.push({ pathname: ROUTES.supplier, params: { supplierId: supplier.id } }),
    }),
    create: can(MANAGE_SUPPLIERS)
      ? {
          label: t('procurement.suppliers.new'),
          onPress: () => router.push(ROUTES.newSupplier),
        }
      : null,
  };
}
export type SupplierRowText = ReturnType<ReturnType<typeof useSuppliersScreen>['row']>;
