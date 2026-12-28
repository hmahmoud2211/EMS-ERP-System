import { router } from 'expo-router';

import { LifecycleBadge, ListItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { joinDetails } from '@/localization';

import type { TaskListItem } from '../api/planApi';
import { useTaskText } from '../hooks/useTaskText';

export interface TaskRowProps {
  task: TaskListItem;
  /** Among tasks of several projects: names its project, and not whom it is given to. */
  ofProject?: boolean;
}

/** A task in a list: its number, project or people, and when it is due. */
export function TaskRow({ task, ofProject = false }: TaskRowProps) {
  const text = useTaskText();
  const label = useLifecycleLabel();
  const subtitle = joinDetails([
    text.number(task.task_no),
    ofProject ? task.project.name : text.people(task),
  ]);
  const meta = text.due(task) ?? undefined;
  return (
    <ListItem
      title={task.title}
      subtitle={subtitle}
      meta={meta}
      icon="clipboard-check-outline"
      trailing={<LifecycleBadge status={task.status} />}
      accessibilityLabel={[task.title, subtitle, meta, label(task.status)]
        .filter(Boolean)
        .join(', ')}
      onPress={() => router.push({ pathname: ROUTES.projectTask, params: { taskId: task.id } })}
    />
  );
}
