import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useJournalsScreen } from '../hooks/useJournalsScreen';

/** The journals that entries are numbered and grouped in. */
export function JournalsScreen() {
  const { t } = useTranslation();
  const { row, ...list } = useJournalsScreen();
  return (
    <ListScreen
      {...list}
      title={t('finance.journals.title')}
      searchLabel={t('finance.journals.search')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <RecordRow {...row(item)} />}
      empty={{ title: t('finance.journals.empty'), icon: 'book-open-variant-outline' }}
      twoLine
    />
  );
}
