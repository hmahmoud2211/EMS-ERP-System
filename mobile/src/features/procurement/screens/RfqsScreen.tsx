import { useTranslation } from 'react-i18next';

import { FilterBar, LifecycleBadge, ListItem, ListScreen } from '@/components';

import { useRfqsScreen } from '../hooks/useRfqsScreen';

/** The requests for quotation, and how many suppliers answered each. */
export function RfqsScreen() {
  const { t } = useTranslation();
  const screen = useRfqsScreen();
  return (
    <ListScreen
      title={t('procurement.rfqs.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('procurement.rfqs.search')}
      sort={screen.sort}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={<FilterBar {...screen.filter} />}
      keyExtractor={(rfq) => rfq.id}
      renderItem={(rfq) => {
        const { status, ...row } = screen.row(rfq);
        return <ListItem {...row} trailing={<LifecycleBadge status={status} />} />;
      }}
      empty={{ title: t('procurement.rfqs.empty'), icon: 'email-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
