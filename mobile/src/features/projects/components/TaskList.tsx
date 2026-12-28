import { useTranslation } from 'react-i18next';

import { DataList, FilterBar } from '@/components';
import { useListSearch } from '@/hooks/useListSearch';
import { useListSort } from '@/hooks/useListSort';

import { tasks } from '../hooks/usePlanQueries';
import { TaskRow } from './TaskRow';
import { useTaskStatuses } from '../hooks/useTaskStatuses';

export interface TaskListProps {
  projectId: string;
  /** Which status it shows; null for all of them. */
  status: { value: string | null; onChange: (status: string | null) => void };
}

/** A project's tasks one under the other, subtasks too, the first due first. */
export function TaskList({ projectId, status }: TaskListProps) {
  const { t } = useTranslation();
  const search = useListSearch();
  const statuses = useTaskStatuses();
  const { sort, filters } = useListSort([
    { key: 'due', label: 'sort.due' },
    { key: 'number', label: 'sort.number', sort: 'task_no' },
    { key: 'title', label: 'sort.recordTitle', sort: 'title' },
    { key: 'changed', label: 'sort.latestChange', sort: '-updated_at' },
  ]);
  const ofStatus = status.value ? { status: status.value } : {};
  return (
    <DataList
      query={tasks.useList(search.term, true, { project_id: projectId, ...ofStatus, ...filters })}
      search={search}
      searchLabel={t('projects.tasks.search')}
      sort={sort}
      header={<FilterBar label={t('projects.list.show')} options={statuses} {...status} />}
      filtered={search.filtered || status.value !== null}
      onClearFilters={() => {
        search.clear();
        status.onChange(null);
      }}
      keyExtractor={(task) => task.id}
      renderItem={(task) => <TaskRow task={task} />}
      empty={{ title: t('projects.tasks.empty'), icon: 'clipboard-check-outline' }}
      twoLine
    />
  );
}
