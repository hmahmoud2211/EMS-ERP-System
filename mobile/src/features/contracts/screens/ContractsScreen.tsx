import { useTranslation } from 'react-i18next';

import { FilterBar, LifecycleBadge, ListItem, ListScreen } from '@/components';

import { useContractsScreen } from '../hooks/useContractsScreen';

/** Contracts, found by number or title: being prepared, in approval, under way, or closed. */
export function ContractsScreen() {
  const { t } = useTranslation();
  const screen = useContractsScreen();
  return (
    <ListScreen
      title={t('contracts.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('contracts.list.search')}
      sort={screen.sort}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={<FilterBar {...screen.filter} />}
      keyExtractor={(contract) => contract.id}
      renderItem={(contract) => {
        const { status, ...row } = screen.row(contract);
        return (
          <ListItem
            {...row}
            icon="file-certificate-outline"
            trailing={<LifecycleBadge status={status} />}
          />
        );
      }}
      empty={{ title: t('contracts.list.empty'), icon: 'file-certificate-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
