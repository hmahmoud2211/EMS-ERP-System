import { useLocalSearchParams } from 'expo-router';

import { useFormatters, useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { approvalTasks } from './useApprovalQueries';
import { useTaskActions } from './useTaskActions';

/** One decision the user may make: what is asked, by whom, and what was said so far. */
export function useTaskScreen() {
  const name = useLocalizedName();
  const format = useFormatters();
  const { can } = usePermissions();
  const { taskId = '' } = useLocalSearchParams<{ taskId: string }>();
  const allowed = can('approvals.tasks.act');
  const query = approvalTasks.useOne(taskId, allowed);
  const task = query.data;
  const instance = task?.instance;
  return {
    allowed,
    query,
    task,
    title: instance ? name(instance.workflow_name_en, instance.workflow_name_ar) : null,
    due: task?.status === 'pending' && task.due_at ? format.dateTime(task.due_at) : null,
    actions: useTaskActions(task),
  };
}
