import { useTranslation } from 'react-i18next';

import { LifecycleBadge, ListItem, ListScreen } from '@/components';

import { useDeadlinesScreen } from '../hooks/useDeadlinesScreen';

/** Every pending tender's deadlines to come, the soonest first. */
export function TenderDeadlinesScreen() {
  const { t } = useTranslation();
  const { allowed, query, row, empty } = useDeadlinesScreen();
  return (
    <ListScreen
      title={t('tenders.deadlines.upcoming')}
      allowed={allowed}
      query={query}
      keyExtractor={(deadline) => deadline.id}
      renderItem={(deadline) => {
        const { status, ...item } = row(deadline);
        return (
          <ListItem
            {...item}
            icon="calendar-clock-outline"
            trailing={<LifecycleBadge status={status} />}
          />
        );
      }}
      empty={{ title: empty, icon: 'calendar-clock-outline' }}
      twoLine
    />
  );
}
