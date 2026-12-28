import { useTranslation } from 'react-i18next';

import type { DataListQuery } from '@/api';
import { AppButton, AppText, ErrorState, ListSkeleton, OfflineState } from '@/components';
import { useFormatters } from '@/localization';

import type { TaskListItem } from '../api/planApi';
import { TaskCard } from './TaskCard';

export interface TaskColumnProps {
  query: DataListQuery<TaskListItem>;
  /** Null for whoever may not move them. */
  onMove: ((task: TaskListItem) => void) | null;
  showAll: () => void;
}

/** The first tasks of a status, and the way to the rest. */
export function TaskColumn({ query, onMove, showAll }: TaskColumnProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const { items, total } = query;
  if (items.length === 0) {
    if (query.isPending && query.fetchStatus === 'paused') return <OfflineState />;
    if (query.isError) {
      return <ErrorState error={query.error} onRetry={() => void query.refetch()} />;
    }
    if (query.isPending) return <ListSkeleton rows={2} />;
    return <AppText tone="secondary">{t('projects.tasks.none')}</AppText>;
  }
  return (
    <>
      {items.map((task) => (
        <TaskCard key={task.id} task={task} onMove={onMove && (() => onMove(task))} />
      ))}
      {query.hasNextPage && (
        <AppButton
          label={t('projects.tasks.showAll', { count: format.number(total ?? items.length) })}
          onPress={showAll}
          variant="tertiary"
        />
      )}
    </>
  );
}
