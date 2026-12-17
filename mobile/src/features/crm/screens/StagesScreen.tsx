import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useStagesScreen } from '../hooks/useStagesScreen';

/** The pipeline's stages. An organization has a handful, so there is nothing to search with. */
export function StagesScreen() {
  const { t } = useTranslation();
  const { row, ...list } = useStagesScreen();
  return (
    <ListScreen
      {...list}
      title={t('crm.stages.title')}
      keyExtractor={(stage) => stage.id}
      renderItem={(stage) => <RecordRow {...row(stage)} />}
      empty={{ title: t('crm.stages.empty'), icon: 'view-column-outline' }}
      twoLine
    />
  );
}
