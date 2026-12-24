import { useTranslation } from 'react-i18next';

import { FilterBar, ListScreen } from '@/components';

import { SupplierRow } from '../components/SupplierRow';
import { useSuppliersScreen } from '../hooks/useSuppliersScreen';

/** The suppliers, found by name, number, phone, email, or tax number. */
export function SuppliersScreen() {
  const { t } = useTranslation();
  const screen = useSuppliersScreen();
  return (
    <ListScreen
      title={t('procurement.suppliers.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('procurement.suppliers.search')}
      sort={screen.sort}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={<FilterBar {...screen.filter} />}
      keyExtractor={(supplier) => supplier.id}
      renderItem={(supplier) => <SupplierRow {...screen.row(supplier)} />}
      empty={{ title: t('procurement.suppliers.empty'), icon: 'truck-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
