import { router, useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { type ActionItem, useToast } from '@/components';
import { leaveWithoutAsking } from '@/hooks/useDiscardGuard';
import { useRecordAction } from '@/hooks/useRecordAction';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useLocalizedName } from '@/localization';
import { usePermissions } from '@/permissions';
import { renameApiFields } from '@/validation/renameApiFields';
import { useApiForm } from '@/validation/useApiForm';

import { type StepWrite, workflowVersionsApi } from '../api/workflowsApi';
import {
  createStepSchema,
  EMPTY_STEP,
  STEP_API_NAMES,
  stepField,
  type StepValues,
  toStep,
  toStepValues,
} from '../schemas/stepSchema';
import { placeOf, toWrite, withoutStep, withStep } from '../utils/stages';
import { useStepChoices } from './useStepChoices';
import { useWorkflowFacts } from './useWorkflowFacts';
import { useWorkflowVersionQuery, versionKeys, workflows } from './useWorkflowQueries';

function goBack() {
  if (router.canGoBack()) router.back();
}

/** A draft's step, new or not: who decides, when it applies, and where it stands. The API takes
 * the whole list each time, so the others are sent back as they are. */
export function useStepFormScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const name = useLocalizedName();
  const { can } = usePermissions();
  const params = useLocalSearchParams<{ workflowId: string; versionId: string; stepId: string }>();
  const { workflowId = '', versionId = '', stepId = '' } = params;
  const allowed = can('approvals.workflows.manage');
  const query = useWorkflowVersionQuery(versionId, allowed);
  const workflow = workflows.useOne(workflowId, allowed);
  const facts = useWorkflowFacts(workflow.data?.entity_type);
  const steps = useMemo(() => query.data?.steps ?? [], [query.data]);
  const step = steps.find((each) => each.id === stepId);
  const others = useMemo(() => steps.filter((each) => each.id !== stepId), [steps, stepId]);
  const ready = query.data !== undefined && facts !== undefined;

  const replace = (list: StepWrite[]) => workflowVersionsApi.replaceSteps(versionId, list);
  const save = useStepUpMutation(replace, [versionKeys.all]);
  const removal = useRecordAction(replace, [versionKeys.all]);
  const { form, formError, submitWith, unsaved } = useApiForm<StepValues>({
    schema: useMemo(() => createStepSchema(facts ?? []), [facts]),
    defaultValues: EMPTY_STEP,
    values: useMemo(() => {
      if (!ready) return undefined;
      const place = placeOf(steps, stepId);
      return step ? toStepValues(step, place, facts) : { ...EMPTY_STEP, place };
    }, [ready, steps, step, stepId, facts]),
    apiFields: STEP_API_NAMES,
  });
  const submit = submitWith(async (values) => {
    const list = withStep(others.map(toWrite), toStep(values, facts ?? []), values.place);
    try {
      await save.mutateAsync(list.steps);
    } catch (error) {
      throw renameApiFields(error, stepField(list.index));
    }
    toast(t('records.done.saved'));
    goBack();
  }, isStepUpCancelled);

  const remove = async () => {
    const removed = await removal.run({
      send: withoutStep(steps, stepId),
      confirm: {
        title: t('workflows.steps.removeTitle', {
          name: step ? name(step.name_en, step.name_ar) : '',
        }),
        message: t('workflows.steps.removeMessage'),
        confirmLabel: t('workflows.steps.remove'),
        destructive: true,
      },
      done: t('workflows.steps.removed'),
    });
    if (!removed) return;
    leaveWithoutAsking();
    goBack();
  };
  const actions: ActionItem[] = [
    {
      key: 'remove',
      label: t('workflows.steps.remove'),
      icon: 'delete-outline',
      destructive: true,
      onPress: () => void remove(),
    },
  ];
  return {
    control: form.control,
    facts: facts ?? [],
    choices: useStepChoices(others),
    approver: step?.approver?.display_name ?? null,
    screen: {
      title: t(stepId ? 'workflows.steps.edit' : 'workflows.steps.new'),
      allowed,
      loading: ready ? null : workflow.error ? workflow : query,
      onSave: () => void submit(),
      saving: save.isPending,
      unsaved,
      formError,
      actions: step ? actions : [],
    },
  };
}
