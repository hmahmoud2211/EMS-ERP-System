import { useLocalSearchParams } from 'expo-router';

import { usePermissions } from '@/permissions';

import { tasksApi } from '../api/planApi';
import { TASK_STEP_LOOKS, TASK_STEPS, taskStepsAfter } from '../constants/taskLooks';
import { AFTER_TASK_CHANGE, tasks } from './usePlanQueries';
import { VIEW } from './useProjectQueries';
import { useStepForm } from './useStepForm';
import { useTaskText } from './useTaskText';

/** Moves a task on (D-136): the day it was started or done, what is in its way, or why it is
 * cancelled. */
export function useTaskStepScreen() {
  const text = useTaskText();
  const { can } = usePermissions();
  const params = useLocalSearchParams<{ taskId: string; step?: string }>();
  const taskId = params.taskId ?? '';
  const step = TASK_STEPS.find((each) => each === params.step) ?? 'start';
  const query = tasks.useOne(taskId, can(VIEW));
  const task = query.data;
  return useStepForm({
    look: TASK_STEP_LOOKS[step],
    allowed: can(VIEW) && task?.can_work !== false,
    loading: task ? null : query,
    version: task?.version,
    open: task !== undefined && taskStepsAfter(task.status, task.can_manage).includes(step),
    send: (body, headers) => tasksApi.act(taskId, step, body, headers),
    refresh: AFTER_TASK_CHANGE,
    name: task ? `${text.number(task.task_no)} · ${task.title}` : '',
    earliest: task?.started_on,
  });
}
