import { useTranslation } from 'react-i18next';

import { FilterBar, LifecycleBadge, ListItem, ListScreen } from '@/components';

import { useCountsScreen } from '../hooks/useCountsScreen';

/** The counts of the warehouses. */
export function CountsScreen() {
  const { t } = useTranslation();
  const screen = useCountsScreen();
  return (
    <ListScreen
      title={t('inventory.counts.title')}
      allowed={screen.allowed}
      query={screen.query}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={<FilterBar {...screen.statuses} />}
      keyExtractor={(count) => count.id}
      renderItem={(count) => {
        const { status, ...row } = screen.row(count);
        return <ListItem {...row} trailing={<LifecycleBadge status={status} />} />;
      }}
      empty={{
        title: t('inventory.counts.empty'),
        message: t('inventory.counts.emptyMessage'),
        icon: 'clipboard-check-outline',
      }}
      create={screen.create}
      twoLine
    />
  );
}
