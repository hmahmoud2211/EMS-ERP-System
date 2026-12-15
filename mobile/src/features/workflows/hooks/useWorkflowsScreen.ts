import { ROUTES } from '@/config/routes';
import { useRecordKindTitle } from '@/hooks/useRecordKindTitle';
import { useRecordList } from '@/hooks/useRecordList';
import { joinDetails, useLocalizedName } from '@/localization';

import type { WorkflowRead } from '../api/workflowsApi';
import { workflows } from './useWorkflowQueries';

/** The workflows that route the organization's records to their approvers. */
export function useWorkflowsScreen() {
  const name = useLocalizedName();
  const kind = useRecordKindTitle();
  return useRecordList<WorkflowRead>({
    view: 'approvals.workflows.view',
    useList: workflows.useList,
    describe: (item) => ({
      title: name(item.name_en, item.name_ar),
      subtitle: joinDetails([item.code, kind(item.entity_type)]),
      inactive: !item.active,
    }),
    open: { permission: 'approvals.workflows.view', route: ROUTES.workflow, param: 'workflowId' },
    create: {
      permission: 'approvals.workflows.manage',
      route: ROUTES.newWorkflow,
      label: 'workflows.new',
    },
  });
}
