import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useRecordKindTitle } from '@/hooks/useRecordKindTitle';
import { useRecordVersions } from '@/hooks/useRecordVersions';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { workflowVersionsApi } from '../api/workflowsApi';
import { useWorkflowVersionsQuery, versionKeys, workflows } from './useWorkflowQueries';

/** A workflow: what it routes, its rules, and its versions. */
export function useWorkflowScreen() {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const kind = useRecordKindTitle();
  const { can } = usePermissions();
  const { workflowId = '' } = useLocalSearchParams<{ workflowId: string }>();
  const allowed = can('approvals.workflows.view');
  const manages = can('approvals.workflows.manage');
  const query = workflows.useOne(workflowId, allowed);
  const versions = useRecordVersions({
    query: useWorkflowVersionsQuery(workflowId, allowed),
    manages,
    createDraft: (headers) => workflowVersionsApi.createDraft(workflowId, headers),
    refresh: [versionKeys.all],
    open: (versionId) =>
      router.push({ pathname: ROUTES.workflowVersion, params: { workflowId, versionId } }),
  });
  const edit: ActionItem = {
    key: 'edit',
    label: t('workflows.edit'),
    icon: 'tune-variant',
    onPress: () => router.push({ pathname: ROUTES.editWorkflow, params: { workflowId } }),
  };
  const workflow = query.data;
  return {
    allowed,
    query,
    title: workflow ? name(workflow.name_en, workflow.name_ar) : t('workflows.one'),
    workflow: workflow && {
      code: workflow.code,
      kind: kind(workflow.entity_type),
      cancellable: t(workflow.cancellable_in_review ? 'values.yes' : 'values.no'),
      inactive: !workflow.active,
    },
    versions: versions.rows,
    actions: manages ? [...versions.actions, edit] : [],
  };
}
