import { router, useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { usePermissions } from '@/permissions';
import { useApiForm } from '@/validation/useApiForm';

import { type NextNumber, sequencesApi } from '../api/sequencesApi';
import { createNextNumberSchema, toNextNumberBody } from '../schemas/sequenceSchemas';
import { settingsKeys, useSequenceQuery } from './useSettingsQueries';

/** Moves a kind's numbers forward, such as to carry on from an earlier system's. */
export function useNextNumberScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const { documentType = '' } = useLocalSearchParams<{ documentType: string }>();
  const allowed = can('settings.sequences.manage');
  const query = useSequenceQuery(documentType, allowed);
  const sequence = query.data;
  const bySeries = sequence?.by_series ?? false;
  const change = useStepUpMutation(
    (body: NextNumber) => sequencesApi.setNextNumber(documentType, body),
    [settingsKeys.sequences],
  );
  const { form, formError, submitWith, unsaved } = useApiForm({
    schema: useMemo(() => createNextNumberSchema(bySeries), [bySeries]),
    defaultValues: { series: '', next_number: '' },
    apiFields: ['series', 'next_number'],
  });
  const save = submitWith(async (values) => {
    await change.mutateAsync(toNextNumberBody(values));
    toast(t('records.done.saved'));
    if (router.canGoBack()) router.back();
  }, isStepUpCancelled);
  return {
    control: form.control,
    bySeries,
    current: bySeries ? null : (sequence?.preview ?? null),
    screen: {
      title: t('settings.sequences.setNext'),
      allowed,
      loading: sequence ? null : query,
      onSave: () => void save(),
      saving: change.isPending,
      unsaved,
      formError,
    },
  };
}
