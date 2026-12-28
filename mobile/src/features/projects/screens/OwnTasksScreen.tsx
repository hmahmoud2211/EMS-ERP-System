import { useTranslation } from 'react-i18next';

import { FilterBar, ListScreen } from '@/components';

import { TaskRow } from '../components/TaskRow';
import { useOwnTasksScreen } from '../hooks/useOwnTasksScreen';

/** One's own tasks in every project, the first due first. */
export function OwnTasksScreen() {
  const { t } = useTranslation();
  const screen = useOwnTasksScreen();
  return (
    <ListScreen
      title={t('projects.tasks.mine')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('projects.tasks.search')}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={<FilterBar {...screen.filter} />}
      keyExtractor={(task) => task.id}
      renderItem={(task) => <TaskRow task={task} ofProject />}
      empty={{ title: t('projects.tasks.noneOfMine'), icon: 'clipboard-check-outline' }}
      twoLine
    />
  );
}
