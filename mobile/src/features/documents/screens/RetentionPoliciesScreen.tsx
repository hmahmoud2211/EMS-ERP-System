import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useRetentionPoliciesScreen } from '../hooks/useRetentionPolicyScreens';

/** How long documents are kept (Q-007: the periods are the organization's to decide). */
export function RetentionPoliciesScreen() {
  const { t } = useTranslation();
  const screen = useRetentionPoliciesScreen();
  return (
    <ListScreen
      title={t('documents.retention.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('documents.retention.search')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <RecordRow {...screen.row(item)} />}
      empty={{ title: t('documents.retention.empty'), icon: 'clock-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
