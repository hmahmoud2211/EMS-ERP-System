import { useTranslation } from 'react-i18next';

import { FilterBar, ListItem, ListScreen } from '@/components';

import { EntryOutcome } from '../components/EntryOutcome';
import { useJournalEntriesScreen } from '../hooks/useJournalEntriesScreen';

/** The ledger: every entry, drafts included. */
export function JournalEntriesScreen() {
  const { t } = useTranslation();
  const { row, filter, ...list } = useJournalEntriesScreen();
  return (
    <ListScreen
      {...list}
      title={t('finance.entries.title')}
      searchLabel={t('finance.entries.search')}
      header={<FilterBar {...filter} />}
      keyExtractor={(entry) => entry.id}
      renderItem={(entry) => {
        const { status, total, ...item } = row(entry);
        return <ListItem {...item} trailing={<EntryOutcome status={status} total={total} />} />;
      }}
      empty={{ title: t('finance.entries.empty'), icon: 'book-check-outline' }}
      twoLine
    />
  );
}
