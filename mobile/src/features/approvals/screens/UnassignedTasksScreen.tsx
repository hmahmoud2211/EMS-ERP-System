import { useTranslation } from 'react-i18next';

import { ListScreen } from '@/components';

import { HandOverSheet } from '../components/HandOverSheet';
import { TaskRow } from '../components/TaskRow';
import { useUnassignedTasksScreen } from '../hooks/useUnassignedTasksScreen';

/** Approvals nobody can decide yet; choosing one assigns it to someone. */
export function UnassignedTasksScreen() {
  const { t } = useTranslation();
  const screen = useUnassignedTasksScreen();
  return (
    <>
      <ListScreen
        title={t('approvals.unassigned.title')}
        allowed={screen.allowed}
        query={screen.query}
        keyExtractor={(task) => task.id}
        renderItem={(task) => <TaskRow task={task} onPress={() => screen.choose(task.id)} />}
        empty={{
          title: t('approvals.unassigned.empty'),
          message: t('approvals.unassigned.emptyMessage'),
          icon: 'check-all',
        }}
        twoLine
      />
      {screen.allowed && (
        <HandOverSheet
          {...screen.sheet}
          title={t('approvals.unassigned.assignTitle')}
          message={t('approvals.unassigned.assignMessage')}
          confirmLabel={t('approvals.actions.assign')}
        />
      )}
    </>
  );
}
