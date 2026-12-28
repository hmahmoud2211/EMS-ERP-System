import { useTranslation } from 'react-i18next';

import { LifecycleBadge, ListGroup, ListItem } from '@/components';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';

import type { TaskRead, TaskSummary } from '../api/planApi';
import { useTaskText } from '../hooks/useTaskText';

export interface TaskLinksProps {
  task: TaskRead;
  /** The task it is a subtask of. */
  parent?: { title: string; onPress: () => void };
  openTask: (id: string) => void;
  /** Null when it takes no subtasks, or not from this user. */
  addSubtask: (() => void) | null;
}

/** The tasks around one: its own task or subtasks, what it waits for, and what waits for it. */
export function TaskLinks({ task, parent, openTask, addSubtask }: TaskLinksProps) {
  const { t } = useTranslation();
  const text = useTaskText();
  const label = useLifecycleLabel();
  const row = ({ id, title, task_no: no, status }: TaskSummary) => (
    <ListItem
      key={id}
      title={title}
      subtitle={text.number(no)}
      icon="clipboard-check-outline"
      trailing={<LifecycleBadge status={status} />}
      accessibilityLabel={[title, text.number(no), label(status)].join(t('app.listSeparator'))}
      onPress={() => openTask(id)}
    />
  );
  return (
    <>
      {parent && (
        <ListGroup title={t('projects.tasks.subtaskOf')}>
          <ListItem title={parent.title} icon="clipboard-check-outline" onPress={parent.onPress} />
        </ListGroup>
      )}
      <ListGroup title={t('projects.tasks.subtasks')}>
        {task.subtasks.map(row)}
        {addSubtask && (
          <ListItem title={t('projects.tasks.newSubtask')} icon="plus" onPress={addSubtask} />
        )}
      </ListGroup>
      <ListGroup title={t('projects.tasks.dependsOn')}>{task.depends_on.map(row)}</ListGroup>
      <ListGroup title={t('projects.tasks.neededBy')}>{task.needed_by.map(row)}</ListGroup>
    </>
  );
}
