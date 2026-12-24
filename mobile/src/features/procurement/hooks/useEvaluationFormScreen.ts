import { useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useToday } from '@/hooks/useToday';
import { useFormatters } from '@/localization';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { useApiForm } from '@/validation/useApiForm';

import { evaluationsApi } from '../api/suppliersApi';
import { SCORE_PARTS } from '../constants/procurement';
import { createEvaluationSchema, type EvaluationValues } from '../schemas/supplierSchemas';
import { toEvaluationBody } from '../utils/supplierValues';
import { MANAGE_SUPPLIERS, suppliers } from './useProcurementQueries';

const FIELDS = ['evaluated_on', ...SCORE_PARTS, 'comment'] as const;
const SCORES = ['5', '4', '3', '2', '1'] as const;

/** Writes down how a supplier did: what it delivered, when, for how much, and how it helped. */
export function useEvaluationFormScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const toast = useToast();
  const { can } = usePermissions();
  const today = useToday();
  const { supplierId = '' } = useLocalSearchParams<{ supplierId: string }>();
  const mutation = useStepUpMutation(
    (body: ReturnType<typeof toEvaluationBody>, headers) =>
      evaluationsApi(supplierId).create(body, headers),
    [suppliers.keys.all],
  );
  const { form, formError, submitWith, unsaved } = useApiForm<EvaluationValues>({
    schema: createEvaluationSchema,
    defaultValues: useMemo(
      () => ({
        evaluated_on: today,
        quality: null,
        delivery: null,
        price: null,
        service: null,
        comment: '',
      }),
      [today],
    ),
    apiFields: FIELDS,
  });
  const save = submitWith(async (values) => {
    await mutation.mutateAsync(toEvaluationBody(values));
    toast(t('records.done.created'));
    goBack();
  }, isStepUpCancelled);
  return {
    screen: {
      title: t('procurement.evaluations.new'),
      allowed: can(MANAGE_SUPPLIERS),
      onSave: () => void save(),
      saving: mutation.isPending,
      unsaved,
      formError,
    },
    control: form.control,
    today,
    scores: SCORES.map((value) => ({ value, label: format.number(Number(value)) })),
  };
}
