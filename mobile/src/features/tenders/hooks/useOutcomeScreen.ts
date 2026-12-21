import type { TFunction } from 'i18next';
import { useLocalSearchParams } from 'expo-router';
import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import { normalDecimal, useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useToday } from '@/hooks/useToday';
import type { TranslationKey } from '@/localization';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { orNull } from '@/validation/fields';
import { useApiForm } from '@/validation/useApiForm';

import { tendersApi } from '../api/tendersApi';
import { type Outcome, OUTCOME_LOOKS, OUTCOMES, outcomesAfter } from '../constants/tenderLooks';
import { createOutcomeSchema, type OutcomeValues } from '../schemas/tenderSchemas';
import { AFTER_TENDER_CHANGE, SUBMIT, tenders, UPDATE } from './useTenderQueries';

type OutcomeBody = { version: number; outcome_on: string | null; note: string | null } & {
  awarded_value?: string;
};

const DONE: Record<Outcome, TranslationKey> = {
  award: 'tenders.done.awarded',
  lose: 'tenders.done.lost',
  decline: 'tenders.done.declined',
  cancel: 'tenders.done.cancelled',
};

/**
 * Writes down what became of a tender (D-129): won for a value, lost, not bid for and why, or
 * called off by its issuer. The day defaults to today, can't be after it, nor before the tender
 * was handed in. Every action here takes an `Idempotency-Key`, as the award must.
 */
export function useOutcomeScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const today = useToday();
  const { can } = usePermissions();
  const params = useLocalSearchParams<{ tenderId: string; outcome?: string }>();
  const tenderId = params.tenderId ?? '';
  const outcome = OUTCOMES.find((each) => each === params.outcome) ?? 'cancel';
  const permission = outcome === 'award' || outcome === 'lose' ? SUBMIT : UPDATE;
  const query = tenders.useOne(tenderId, can(permission));
  const tender = query.data;
  const mutation = useStepUpMutation(
    (body: OutcomeBody, headers) => tendersApi.act(tenderId, outcome, body, headers),
    AFTER_TENDER_CHANGE,
  );
  const { form, formError, submitWith, unsaved } = useApiForm<OutcomeValues>({
    schema: useCallback(
      (translate: TFunction) => createOutcomeSchema(translate, outcome),
      [outcome],
    ),
    defaultValues: { outcome_on: today, awarded_value: '', note: '' },
    apiFields: ['outcome_on', 'awarded_value', 'note'],
  });
  const save = submitWith(async (values) => {
    if (!tender) return;
    const body: OutcomeBody = {
      version: tender.version,
      outcome_on: values.outcome_on,
      note: orNull(values.note),
      ...(outcome === 'award' ? { awarded_value: normalDecimal(values.awarded_value) } : {}),
    };
    await mutation.mutateAsync(body);
    toast(t(DONE[outcome]));
    goBack();
  }, isStepUpCancelled);
  return {
    screen: {
      title: t(OUTCOME_LOOKS[outcome].label),
      allowed: can(permission),
      loading: tender ? null : query,
      // Only while the tender may still come to it: its page offers it just then.
      readOnly: tender !== undefined && !outcomesAfter(tender.status).includes(outcome),
      onSave: () => void save(),
      saveLabel: t(OUTCOME_LOOKS[outcome].label),
      saving: mutation.isPending,
      unsaved,
      formError,
    },
    control: form.control,
    outcome,
    name: tender ? `${tender.number} · ${tender.title}` : '',
    currency: tender?.currency_code ?? '',
    // Not before it was handed in, nor after today.
    earliest: tender?.submitted_at?.slice(0, 10) ?? undefined,
    today,
  };
}
