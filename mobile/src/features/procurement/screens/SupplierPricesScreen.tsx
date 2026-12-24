import { useTranslation } from 'react-i18next';

import { FilterBar, ListItem, ListScreen } from '@/components';

import { SupplierFilter } from '../components/SupplierFilter';
import { useSupplierPricesScreen } from '../hooks/useSupplierPricesScreen';

/** The suppliers' price lists together, the newest first. */
export function SupplierPricesScreen() {
  const { t } = useTranslation();
  const screen = useSupplierPricesScreen();
  return (
    <ListScreen
      title={t('procurement.prices.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('procurement.prices.search')}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={
        <>
          <FilterBar {...screen.filter} />
          <SupplierFilter picker={screen.supplier} />
        </>
      }
      keyExtractor={(price) => price.id}
      renderItem={(price) => <ListItem {...screen.row(price)} />}
      empty={{ title: t('procurement.prices.none'), icon: 'tag-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
