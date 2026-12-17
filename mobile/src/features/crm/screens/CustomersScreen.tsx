import { useTranslation } from 'react-i18next';

import { FilterBar, ListScreen } from '@/components';

import { CustomerRow } from '../components/CustomerRow';
import { useCustomersScreen } from '../hooks/useCustomersScreen';

/** The customers, companies and people, found by name, number, phone, or tax number. */
export function CustomersScreen() {
  const { t } = useTranslation();
  const screen = useCustomersScreen();
  return (
    <ListScreen
      title={t('crm.customers.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('crm.customers.search')}
      sort={screen.sort}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={<FilterBar {...screen.filter} />}
      keyExtractor={(customer) => customer.id}
      renderItem={(customer) => <CustomerRow {...screen.row(customer)} />}
      empty={{ title: t('crm.customers.empty'), icon: 'handshake-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
