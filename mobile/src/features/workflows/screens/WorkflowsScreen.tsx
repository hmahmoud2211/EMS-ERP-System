import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useWorkflowsScreen } from '../hooks/useWorkflowsScreen';

/** Who approves what: the organization's approval workflows (D-089). */
export function WorkflowsScreen() {
  const { t } = useTranslation();
  const screen = useWorkflowsScreen();
  return (
    <ListScreen
      title={t('workflows.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('workflows.search')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <RecordRow {...screen.row(item)} />}
      empty={{ title: t('workflows.empty'), icon: 'sitemap-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
