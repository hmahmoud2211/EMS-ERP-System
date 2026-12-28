import { router } from 'expo-router';
import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordAction } from '@/hooks/useRecordAction';

import { type TaskListItem, tasksApi } from '../api/planApi';
import { asksFirst, TASK_STEP_LOOKS, type TaskStep } from '../constants/taskLooks';
import { AFTER_TASK_CHANGE } from './usePlanQueries';

interface Send {
  id: string;
  version: number;
  step: TaskStep;
}

/** Moves a task on: at once, or through the form that asks for the day or the reason. */
export function useTaskSteps() {
  const { t } = useTranslation();
  const { run } = useRecordAction(
    ({ id, step, version }: Send, headers) => tasksApi.act(id, step, { version }, headers),
    AFTER_TASK_CHANGE,
  );
  return useCallback(
    ({ id, version }: Pick<TaskListItem, 'id' | 'version'>, step: TaskStep) => {
      if (asksFirst(step)) {
        router.push({ pathname: ROUTES.projectTaskStep, params: { taskId: id, step } });
        return;
      }
      void run({ send: { id, version, step }, done: t(TASK_STEP_LOOKS[step].done) });
    },
    [run, t],
  );
}
