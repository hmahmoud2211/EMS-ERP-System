import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, LifecycleBadge } from '@/components';

import type { TaskRead } from '../api/planApi';
import { useProjectText } from '../hooks/useProjectText';
import { useTaskText } from '../hooks/useTaskText';

export interface TaskDetailsProps {
  task: TaskRead;
  /** The part of the work it belongs to: its code and name. */
  part?: string;
}

/** What a task is, where it stands, whom it is given to, and when it is planned for. */
export function TaskDetails({ task, part }: TaskDetailsProps) {
  const { t } = useTranslation();
  const text = useProjectText();
  const words = useTaskText();
  const started = text.day(task.started_on);
  const completed = text.day(task.completed_on);
  return (
    <AppCard>
      <AppText variant="title" accessibilityRole="header">
        {task.title}
      </AppText>
      <LifecycleBadge status={task.status} />
      {task.overdue && <AppText tone="danger">{words.due(task)}</AppText>}
      {task.status_reason ? (
        <AppText>{t('projects.reason', { reason: task.status_reason })}</AppText>
      ) : null}
      {task.description ? <AppText>{task.description}</AppText> : null}
      <DetailRow label={t('projects.one')} value={task.project.name} />
      {part && <DetailRow label={t('projects.tasks.fields.part')} value={part} />}
      <DetailRow label={t('projects.tasks.fields.assignees')} value={words.people(task)} />
      <DetailRow label={t('projects.fields.priority')} value={text.priority(task.priority)} />
      <DetailRow label={t('projects.fields.startsOn')} value={text.day(task.starts_on)} />
      <DetailRow label={t('projects.fields.dueOn')} value={text.day(task.due_on)} />
      <DetailRow
        label={t('projects.tasks.fields.plannedHours')}
        value={words.hours(task.planned_hours)}
      />
      {started && <DetailRow label={t('projects.fields.startedOn')} value={started} />}
      {completed && <DetailRow label={t('projects.fields.completedOn')} value={completed} />}
    </AppCard>
  );
}
