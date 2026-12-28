import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { BoardColumn, SheetChoice } from '@/components';
import { lifecycleLook } from '@/constants/lifecycle';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { useFormatters } from '@/localization';

import type { TaskListItem } from '../api/planApi';
import { ON_BOARD, TASK_STEP_LOOKS, type TaskStep, taskStepsAfter } from '../constants/taskLooks';
import { tasks } from './usePlanQueries';
import { useTaskSteps } from './useTaskSteps';

/** The cards that a column starts with. */
const SHOWN = 10;

/** The first of a status: of what is left to do, those due the soonest; of the rest, the last to
 * change. */
function useColumn(projectId: string, status: (typeof ON_BOARD)[number]) {
  const sort = status === 'done' ? { sort: '-updated_at' } : {};
  const query = tasks.useList('', true, {
    project_id: projectId,
    status,
    limit: SHOWN,
    ...sort,
  });
  return { status, query };
}
export type TaskColumnData = ReturnType<typeof useColumn>;

/** A project's tasks by status, and moving one on from its card, for whoever plans the project.
 * Others move their own from the task's page, as the API says there which are theirs. */
export function useTaskBoard(projectId: string, plans: boolean) {
  const { t } = useTranslation();
  const format = useFormatters();
  const label = useLifecycleLabel();
  const take = useTaskSteps();
  const [moving, setMoving] = useState<TaskListItem | null>(null);
  const columns = [
    useColumn(projectId, 'todo'),
    useColumn(projectId, 'in_progress'),
    useColumn(projectId, 'blocked'),
    useColumn(projectId, 'done'),
  ];
  const steps = moving ? taskStepsAfter(moving.status, plans) : [];
  return {
    columns: columns.map((column) => ({
      ...column,
      heading: {
        key: column.status,
        title: label(column.status),
        // Nothing until it is known: never a false zero.
        count: column.query.isPending ? '' : format.number(column.query.total ?? 0),
        tone: lifecycleLook(column.status).tone,
      } satisfies Omit<BoardColumn, 'body'>,
    })),
    onMove: plans ? setMoving : null,
    sheet: {
      visible: moving !== null,
      onClose: () => setMoving(null),
      title: t('projects.tasks.move'),
      message: moving?.title,
      choices: steps.map((step): SheetChoice<TaskStep> => ({
        key: step,
        title: t(TASK_STEP_LOOKS[step].label),
        icon: TASK_STEP_LOOKS[step].icon,
      })),
      onChoose: (step: TaskStep) => {
        if (moving) take(moving, step);
        setMoving(null);
      },
    },
  };
}
