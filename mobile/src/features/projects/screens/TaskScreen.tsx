import { useTranslation } from 'react-i18next';

import { AccessDeniedScreen, ActionList, QueryState, ScreenContainer } from '@/components';

import { TaskDetails } from '../components/TaskDetails';
import { TaskLinks } from '../components/TaskLinks';
import { useTaskScreen } from '../hooks/useTaskScreen';
import { useTaskText } from '../hooks/useTaskText';

/** A task: where it stands, whom it is given to, what may be done next, and the tasks around
 * it. */
export function TaskScreen() {
  const { t } = useTranslation();
  const text = useTaskText();
  const { allowed, query, task, actions, place, openTask, addSubtask } = useTaskScreen();
  const title = task ? text.number(task.task_no) : t('projects.tasks.one');
  if (!allowed) return <AccessDeniedScreen title={title} />;
  if (!task) {
    return (
      <ScreenContainer title={title}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={title} named>
      <TaskDetails task={task} part={place.part} />
      <ActionList title={t('actions.title')} items={actions} />
      <TaskLinks task={task} parent={place.parent} openTask={openTask} addSubtask={addSubtask} />
    </ScreenContainer>
  );
}
