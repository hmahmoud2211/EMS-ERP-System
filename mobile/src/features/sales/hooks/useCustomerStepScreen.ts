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

import { quotationsApi } from '../api/salesApi';
import { CUSTOMER_STEPS, STEP_LOOKS, stepsAfter } from '../constants/statuses';
import { createStepSchema, type StepValues } from '../schemas/salesSchemas';
import { AFTER_QUOTATION_CHANGE, quotations, UPDATE } from './useSalesQueries';

type StepBody = { version: number } & Partial<Record<'sent_on' | 'answered_on' | 'note', unknown>>;

const DONE = {
  send: 'sales.done.sent',
  accept: 'sales.done.accepted',
  decline: 'sales.done.declined',
} as const;

/**
 * Writes down what happened with the customer (D-126): the day an approved quotation was sent,
 * then the day it was accepted or declined, with what the customer said. Days default to today
 * and can't be after it; accepting takes an `Idempotency-Key`, as every action here does.
 */
export function useCustomerStepScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const today = useToday();
  const { can } = usePermissions();
  const params = useLocalSearchParams<{ quotationId: string; step?: string }>();
  const quotationId = params.quotationId ?? '';
  const step = CUSTOMER_STEPS.find((each) => each === params.step) ?? 'send';
  const query = quotations.useOne(quotationId, can(UPDATE));
  const quotation = query.data;
  const mutation = useStepUpMutation(
    (body: StepBody, headers) => quotationsApi.act(quotationId, step, body, headers),
    AFTER_QUOTATION_CHANGE,
  );
  const { form, formError, submitWith, unsaved } = useApiForm<StepValues>({
    schema: createStepSchema,
    defaultValues: { sent_on: today, answered_on: today, note: '' },
    apiFields: ['sent_on', 'answered_on', 'note'],
  });
  const save = submitWith(async (values) => {
    if (!quotation) return;
    const { version } = quotation;
    await mutation.mutateAsync(
      step === 'send'
        ? { version, sent_on: values.sent_on }
        : { version, answered_on: values.answered_on, note: orNull(values.note) },
    );
    toast(t(DONE[step]));
    goBack();
  }, isStepUpCancelled);
  const revision = quotation?.revision;
  return {
    screen: {
      title: t(STEP_LOOKS[step].label),
      // Only while the step is still open: the page offers it just then.
      allowed: can(UPDATE) && quotation?.can_update !== false,
      loading: quotation ? null : query,
      readOnly: quotation !== undefined && !stepsAfter(quotation.status).includes(step),
      onSave: () => void save(),
      saveLabel: t(STEP_LOOKS[step].label),
      saving: mutation.isPending,
      unsaved,
      formError,
    },
    control: form.control,
    step,
    name: quotation ? `${quotation.number} · ${quotation.title}` : '',
    // Not before it was approved or sent, nor after today.
    earliest:
      (step === 'send' ? revision?.approved_at?.slice(0, 10) : revision?.sent_on) ?? undefined,
    today,
  };
}
