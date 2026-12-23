import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useToday } from '@/hooks/useToday';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { orNull } from '@/validation/fields';
import { useApiForm } from '@/validation/useApiForm';

import { variationsApi } from '../api/contractsApi';
import { ANSWER_LOOKS, VARIATION_ANSWERS } from '../constants/contractLooks';
import { type AnswerValues, createAnswerSchema } from '../schemas/contractSchemas';
import { AFTER_VARIATION_CHANGE, useVariationQuery } from './useContractQueries';

type Body = { version: number; answered_on: string | null; note: string | null };

/**
 * Writes down the customer's answer to a variation approved internally (Workflow G5): the day,
 * and what they said. Accepting amends the contract at once (G7). Both take an
 * `Idempotency-Key`, as every action here does.
 */
export function useVariationAnswerScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const today = useToday();
  const { moduleOn } = usePermissions();
  const params = useLocalSearchParams<{ variationId: string; answer?: string }>();
  const answer = VARIATION_ANSWERS.find((each) => each === params.answer) ?? 'accept';
  const query = useVariationQuery(params.variationId ?? '', moduleOn('contracts'));
  const variation = query.data;
  const mutation = useStepUpMutation(
    (body: Body, headers) =>
      variation ? variationsApi.act(variation, answer, body, headers) : Promise.reject(),
    AFTER_VARIATION_CHANGE,
  );
  const { form, formError, submitWith, unsaved } = useApiForm<AnswerValues>({
    schema: createAnswerSchema,
    defaultValues: { answered_on: today, note: '' },
    apiFields: ['answered_on', 'note'],
  });
  const save = submitWith(async (values) => {
    if (!variation) return;
    const { version } = variation;
    await mutation.mutateAsync({
      version,
      answered_on: values.answered_on,
      note: orNull(values.note),
    });
    toast(t(ANSWER_LOOKS[answer].done));
    goBack();
  }, isStepUpCancelled);
  return {
    screen: {
      title: t(ANSWER_LOOKS[answer].label),
      allowed: variation?.can_answer !== false,
      loading: variation ? null : query,
      // Only while it waits for the customer: the page offers it just then.
      readOnly: variation !== undefined && variation.status !== 'approved',
      onSave: () => void save(),
      saveLabel: t(ANSWER_LOOKS[answer].label),
      saving: mutation.isPending,
      unsaved,
      formError,
    },
    control: form.control,
    accepting: answer === 'accept',
    name: variation ? `${variation.number} · ${variation.title}` : '',
    // Not before its internal approval, nor after today.
    earliest: variation?.approved_at?.slice(0, 10),
    today,
  };
}
