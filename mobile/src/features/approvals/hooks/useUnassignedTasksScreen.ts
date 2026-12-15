import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { usePermissions } from '@/permissions';

import { approvalTasksApi } from '../api/approvalsApi';
import { AFTER_APPROVAL_ACTION, unassignedTasks } from './useApprovalQueries';

/** Tasks whose step found nobody to decide: an administrator gives each to someone. */
export function useUnassignedTasksScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const allowed = can('approvals.workflows.manage');
  const [taskId, setTaskId] = useState<string | null>(null);
  const assign = useStepUpMutation(
    (body: { id: string; user_id: string; comment: string | null }, headers) =>
      approvalTasksApi.decide(
        body.id,
        { name: 'reassign', user_id: body.user_id, comment: body.comment },
        headers,
      ),
    AFTER_APPROVAL_ACTION,
  );
  return {
    allowed,
    query: unassignedTasks.useList('', allowed, { status: 'pending' }),
    choose: setTaskId,
    sheet: {
      visible: taskId !== null,
      onClose: () => setTaskId(null),
      onSubmit: async (userId: string, comment: string | null) => {
        if (taskId === null) return;
        await assign.mutateAsync({ id: taskId, user_id: userId, comment });
        setTaskId(null);
        toast(t('approvals.done.reassign'));
      },
    },
  };
}
