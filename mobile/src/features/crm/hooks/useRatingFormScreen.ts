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

import { ratingsApi } from '../api/crmApi';
import { createRatingSchema, type RatingValues } from '../schemas/customerSchemas';
import { toRatingBody } from '../utils/customerValues';
import { useContactOptions } from './useContactOptions';
import { customers, UPDATE } from './useCrmQueries';

const FIELDS = ['score', 'rated_on', 'contact_id', 'comment'] as const;
const SCORES = ['5', '4', '3', '2', '1'] as const;

/** Writes down what a customer answered when it was asked how satisfied it is. */
export function useRatingFormScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const toast = useToast();
  const { can } = usePermissions();
  const today = useToday();
  const { customerId = '' } = useLocalSearchParams<{ customerId: string }>();
  const mutation = useStepUpMutation(
    (body: ReturnType<typeof toRatingBody>, headers) =>
      ratingsApi(customerId).create(body, headers),
    [customers.keys.all],
  );
  const { form, formError, submitWith, unsaved } = useApiForm<RatingValues>({
    schema: createRatingSchema,
    defaultValues: useMemo(
      () => ({ score: null, rated_on: today, contact_id: '', comment: '' }),
      [today],
    ),
    apiFields: FIELDS,
  });
  const save = submitWith(async (values) => {
    await mutation.mutateAsync(toRatingBody(values));
    toast(t('records.done.created'));
    goBack();
  }, isStepUpCancelled);
  return {
    screen: {
      title: t('crm.ratings.new'),
      allowed: can(UPDATE),
      onSave: () => void save(),
      saving: mutation.isPending,
      unsaved,
      formError,
    },
    control: form.control,
    today,
    scores: SCORES.map((value) => ({
      value,
      label: `${format.number(Number(value))} · ${t(`crm.ratings.scores.${value}`)}`,
    })),
    contacts: useContactOptions(customerId, ''),
  };
}
