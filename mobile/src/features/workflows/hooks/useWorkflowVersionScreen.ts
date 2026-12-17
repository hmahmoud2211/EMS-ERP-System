import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { type ActionItem, type Condition, useConditionText } from '@/components';
import { ROUTES } from '@/config/routes';
import { useRecordAction } from '@/hooks/useRecordAction';
import { joinDetails, useFormatters, useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';

import { type StepRead, workflowVersionsApi } from '../api/workflowsApi';
import { GENERIC_REQUEST } from '../utils/requestTypeValues';
import { stagesOf } from '../utils/stages';
import { useApproverText } from './useApproverText';
import { useWorkflowFacts } from './useWorkflowFacts';
import {
  useApprovalCatalogQuery,
  useWorkflowVersionQuery,
  versionKeys,
  workflows,
} from './useWorkflowQueries';

/** One version's steps by stage; a draft's may be changed, then published for good. */
export function useWorkflowVersionScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const params = useLocalSearchParams<{ workflowId: string; versionId: string }>();
  const { workflowId = '', versionId = '' } = params;
  const allowed = can('approvals.workflows.view');
  const query = useWorkflowVersionQuery(versionId, allowed);
  const workflow = workflows.useOne(workflowId, allowed).data;
  const approverText = useApproverText(useApprovalCatalogQuery(allowed).data);
  const conditionText = useConditionText();
  const facts = useWorkflowFacts(workflow?.entity_type);
  const { run } = useRecordAction(
    ({ id, withoutApproval }: { id: string; withoutApproval: boolean }, headers) =>
      workflowVersionsApi.publish(id, withoutApproval, headers),
    [versionKeys.all],
  );
  const version = query.data;
  const editable = can('approvals.workflows.manage') && version?.status === 'draft';
  const place = { workflowId, versionId };
  // Only what is asked for with a form may be approved without anybody deciding (D-111).
  const withoutApproval = version?.steps.length === 0;
  const publishable = !withoutApproval || workflow?.entity_type === GENERIC_REQUEST;

  const details = (step: StepRead) =>
    [
      step.condition && facts && conditionText(step.condition as Condition, facts),
      step.sla_hours && t('workflows.within', { hours: format.number(step.sla_hours) }),
    ].filter(Boolean);
  const row = (step: StepRead) => ({
    key: step.id,
    title: name(step.name_en, step.name_ar),
    subtitle: approverText(step),
    meta: joinDetails(details(step)) || undefined,
    onPress: editable
      ? () => router.push({ pathname: ROUTES.workflowStep, params: { ...place, stepId: step.id } })
      : undefined,
  });
  const publish: ActionItem = {
    key: 'publish',
    label: t(withoutApproval ? 'workflows.publishWithoutApproval' : 'versions.publish'),
    icon: 'check-all',
    onPress: () =>
      void run({
        send: { id: versionId, withoutApproval },
        confirm: {
          title: t('versions.publishTitle'),
          message: t(
            withoutApproval
              ? 'workflows.publishWithoutApprovalMessage'
              : 'workflows.publishMessage',
          ),
          confirmLabel: t('versions.publish'),
        },
        done: t('versions.publishedNow'),
      }),
  };
  return {
    allowed,
    query,
    title: version
      ? t('versions.number', { number: format.number(version.version_no) })
      : t('workflows.one'),
    version: version && {
      workflow: workflow ? name(workflow.name_en, workflow.name_ar) : null,
      status: version.status,
      stages: stagesOf(version.steps).map((steps, index) => ({
        key: String(index),
        title: t('workflows.stage', { number: format.number(index + 1) }),
        mode: steps.length > 1 ? t(`workflows.modes.${steps[0]?.parallel_mode ?? 'all'}`) : null,
        steps: steps.map(row),
      })),
    },
    add: editable
      ? {
          label: t('workflows.steps.new'),
          onPress: () => router.push({ pathname: ROUTES.newWorkflowStep, params: place }),
        }
      : null,
    actions: editable && publishable ? [publish] : [],
  };
}
