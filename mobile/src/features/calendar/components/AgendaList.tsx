import { useTranslation } from 'react-i18next';

import { DataList } from '@/components';

import { useAgenda } from '../hooks/useAgenda';
import { EventRow } from './EventRow';

/** What is coming up, the nearest first, with a search through it. */
export function AgendaList() {
  const { t } = useTranslation();
  const { query, search } = useAgenda();
  return (
    <DataList
      query={query}
      search={search}
      searchLabel={t('calendar.search')}
      keyExtractor={(event) => event.id}
      renderItem={(event) => <EventRow event={event} />}
      empty={{ title: t('calendar.nothingAhead'), icon: 'calendar' }}
      twoLine
    />
  );
}
