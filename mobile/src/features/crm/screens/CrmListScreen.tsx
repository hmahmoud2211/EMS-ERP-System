import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useCrmListScreen } from '../hooks/useCrmListScreen';

/** One of the short lists that an organization sets up: the route says which. */
export function CrmListScreen() {
  const { t } = useTranslation();
  const { texts, row, ...list } = useCrmListScreen();
  return (
    <ListScreen
      {...list}
      title={t(texts.title)}
      searchLabel={t('crm.lists.search')}
      keyExtractor={(entry) => entry.id}
      renderItem={(entry) => <RecordRow {...row(entry)} />}
      empty={{ title: t(texts.empty), icon: texts.icon }}
    />
  );
}
