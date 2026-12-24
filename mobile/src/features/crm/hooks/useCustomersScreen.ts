import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useListSort } from '@/hooks/useListSort';
import { joinDetails, useLanguage } from '@/localization';
import { usePermissions } from '@/permissions';

import type { CustomerListItem } from '../api/crmApi';
import { CREATE, customers, VIEW } from './useCrmQueries';
import { useCrmText } from './useCrmText';
import { useMine } from './useMine';
import { type ListView, useViewFilter } from '@/hooks/useViewFilter';

/** The customers that the user sees (D-121): everybody's, or those of the people they cover. */
export function useCustomersScreen() {
  const { t } = useTranslation();
  const language = useLanguage();
  const text = useCrmText();
  const { can } = usePermissions();
  const allowed = can(VIEW);
  const search = useListSearch();
  const mine = useMine();
  const views: ListView[] = [
    ...(mine ? [mine] : []),
    { value: 'company', label: t('crm.customers.companies'), filters: { kind: 'company' } },
    { value: 'person', label: t('crm.customers.people'), filters: { kind: 'individual' } },
    { value: 'inactive', label: t('records.status.inactive'), filters: { status: 'inactive' } },
  ];
  const view = useViewFilter(t('crm.customers.show'), views);
  const { sort, filters } = useListSort([
    { key: 'newest', label: 'sort.newest' },
    { key: 'name', label: 'sort.name', sort: language === 'ar' ? 'name_ar' : 'name_en' },
    { key: 'changed', label: 'sort.latestChange', sort: '-updated_at' },
    { key: 'number', label: 'sort.number', sort: 'number' },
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
    query: customers.useList(search.term, allowed, { ...view.filters, ...filters }),
    row: (customer: CustomerListItem) => ({
      title: text.named(customer) ?? customer.number,
      subtitle: joinDetails([customer.number, text.named(customer.segment)]),
      meta: joinDetails([customer.city, customer.owner?.display_name]) || undefined,
      kind: customer.kind,
      inactive: customer.status === 'inactive',
      onPress: () =>
        router.push({ pathname: ROUTES.customer, params: { customerId: customer.id } }),
    }),
    create: can(CREATE)
      ? { label: t('crm.customers.new'), onPress: () => router.push(ROUTES.newCustomer) }
      : null,
  };
}
export type CustomerRowText = ReturnType<ReturnType<typeof useCustomersScreen>['row']>;
