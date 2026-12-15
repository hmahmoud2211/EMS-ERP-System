import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useRequestTypesScreen } from '../hooks/useRequestTypesScreen';

/** The kinds of requests people may raise (D-090). */
export function RequestTypesScreen() {
  const { t } = useTranslation();
  const screen = useRequestTypesScreen();
  return (
    <ListScreen
      title={t('workflows.requestTypes.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('workflows.requestTypes.search')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <RecordRow {...screen.row(item)} />}
      empty={{ title: t('workflows.requestTypes.empty'), icon: 'clipboard-text-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
