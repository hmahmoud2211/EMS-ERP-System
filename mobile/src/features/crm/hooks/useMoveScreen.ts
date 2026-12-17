import { useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { useApiForm } from '@/validation/useApiForm';
import { orNull } from '@/validation/fields';

import { opportunitiesApi, type OpportunityMove } from '../api/crmApi';
import { createMoveSchema, type MoveValues } from '../schemas/moveSchema';
import { opportunities, PIPELINE_KEYS, UPDATE } from './useCrmQueries';
import { useEntrySource } from './useSetUpQueries';
import { useStageChoices } from './useStageChoices';

const FIELDS = ['stage_id', 'lost_reason_id', 'note'] as const;

/** Moves an opportunity to another stage. Losing it takes a reason. */
export function useMoveScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const { opportunityId = '', stageId } = useLocalSearchParams<{
    opportunityId: string;
    stageId?: string;
  }>();
  const allowed = can(UPDATE);
  const query = opportunities.useOne(opportunityId, allowed);
  const opportunity = query.data;
  const stages = useStageChoices(allowed);
  const lost = useMemo(
    () => stages.filter(({ outcome }) => outcome === 'lost').map(({ value }) => value),
    [stages],
  );
  const mutation = useStepUpMutation(
    (body: OpportunityMove, headers) => opportunitiesApi.move(opportunityId, body, headers),
    PIPELINE_KEYS,
  );
  const { form, formError, submitWith, unsaved } = useApiForm<MoveValues>({
    schema: useMemo(() => createMoveSchema(lost), [lost]),
    defaultValues: { stage_id: stageId ?? null, lost_reason_id: null, note: '' },
    apiFields: FIELDS,
  });
  const { control } = form;
  const chosen = useWatch({ control, name: 'stage_id' });
  const losing = chosen !== null && lost.includes(chosen);
  const save = submitWith(async ({ stage_id: stage, lost_reason_id: reason, note }) => {
    if (!opportunity || stage === null) return;
    await mutation.mutateAsync({
      version: opportunity.version,
      stage_id: stage,
      lost_reason_id: losing ? reason : null,
      note: orNull(note),
    });
    const name = stages.find(({ value }) => value === stage)?.label ?? '';
    toast(t('crm.opportunities.done.move', { stage: name }));
    goBack();
  }, isStepUpCancelled);
  return {
    screen: {
      title: t('crm.opportunities.actions.move'),
      allowed: allowed && opportunity?.can_update !== false,
      loading: opportunity ? null : query,
      onSave: () => void save(),
      saveLabel: t('crm.opportunities.move'),
      saving: mutation.isPending,
      unsaved,
      formError,
    },
    control,
    name: opportunity?.title ?? '',
    stages: stages.filter(({ value }) => value !== opportunity?.stage.id),
    losing,
    reasons: useEntrySource('reasons'),
  };
}
