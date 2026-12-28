import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';

import { tasksApi } from '../api/planApi';
import { OVER } from '../constants/projectLooks';
import { FINISHED, TASK_STEP_LOOKS, taskStepsAfter } from '../constants/taskLooks';
import { AFTER_TASK_CHANGE, tasks, usePartsQuery } from './usePlanQueries';
import { projects, VIEW } from './useProjectQueries';
import { useTaskSteps } from './useTaskSteps';

/** One task, and what may be done with it (D-136): whoever it is given to moves it on
 * (`can_work`), and whoever plans the project changes, cancels, or deletes it (`can_manage`). */
export function useTaskScreen() {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const { taskId = '' } = useLocalSearchParams<{ taskId: string }>();
  const allowed = can(VIEW);
  const take = useTaskSteps();
  const query = tasks.useOne(taskId, allowed);
  const task = query.data;
  const projectId = task?.project.id ?? '';
  const project = projects.useOne(projectId, task !== undefined).data;
  const parts = usePartsQuery(projectId, Boolean(task?.element_id)).data;
  const part = parts?.find(({ id }) => id === task?.element_id);
  const parent = tasks.useOne(task?.parent_id).data;
  // Nothing in a closed or a cancelled project changes.
  const goesOn = project !== undefined && !OVER.includes(project.status);
  const plans = goesOn && task?.can_manage === true;
  const deletable =
    plans && task.status === 'todo' && task.subtasks.length === 0 && task.needed_by.length === 0;
  const removing = useDeleteAction({
    send: tasksApi.remove,
    refresh: AFTER_TASK_CHANGE,
    record: deletable ? task : null,
    name: task?.title ?? '',
    message: t('projects.tasks.deleteMessage'),
    onDeleted: () => goBack(ROUTES.projects),
  });
  const openTask = (id: string) =>
    router.push({ pathname: ROUTES.projectTask, params: { taskId: id } });
  const actions: ActionItem[] = [];
  if (task) {
    const steps = goesOn && task.can_work ? taskStepsAfter(task.status, plans) : [];
    const items = steps.map((step): ActionItem => ({
      key: step,
      label: t(TASK_STEP_LOOKS[step].label),
      icon: TASK_STEP_LOOKS[step].icon,
      destructive: step === 'cancel',
      onPress: () => take(task, step),
    }));
    actions.push(...items.filter(({ destructive }) => !destructive));
    if (plans && !FINISHED.includes(task.status)) {
      actions.push({
        key: 'edit',
        label: t('projects.tasks.actions.edit'),
        icon: 'pencil-outline',
        onPress: () => router.push({ pathname: ROUTES.editProjectTask, params: { taskId } }),
      });
    }
    actions.push({
      key: 'project',
      label: t('projects.start.open'),
      icon: 'clipboard-flow-outline',
      onPress: () => router.push({ pathname: ROUTES.project, params: { projectId } }),
    });
    actions.push(...items.filter(({ destructive }) => destructive), ...removing);
  }
  return {
    allowed,
    query,
    task,
    actions,
    place: {
      part: part && `${part.code} ${part.name}`,
      parent: parent && { title: parent.title, onPress: () => openTask(parent.id) },
    },
    openTask,
    /** A subtask has none of its own. */
    addSubtask:
      plans && task.parent_id === null && !FINISHED.includes(task.status)
        ? () =>
            router.push({
              pathname: ROUTES.newProjectTask,
              params: { projectId, parentId: task.id },
            })
        : null,
  };
}
