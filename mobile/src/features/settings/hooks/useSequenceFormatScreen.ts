import { router, useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useRecordKindTitle } from '@/hooks/useRecordKindTitle';
import { usePermissions } from '@/permissions';
import { useApiForm } from '@/validation/useApiForm';

import { type ResetPolicy, sequencesApi, type SequenceUpdate } from '../api/sequencesApi';
import {
  createSequenceFormatSchema,
  EMPTY_FORMAT,
  toFormatBody,
  toFormatValues,
} from '../schemas/sequenceSchemas';
import { settingsKeys, useSequenceQuery } from './useSettingsQueries';

const RESETS: readonly ResetPolicy[] = ['never', 'yearly', 'fiscal_year'];

/** Changes how one kind of document is numbered from now on; numbers already issued stay. */
export function useSequenceFormatScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const typeTitle = useRecordKindTitle();
  const { can } = usePermissions();
  const { documentType = '' } = useLocalSearchParams<{ documentType: string }>();
  const allowed = can('settings.sequences.manage');
  const query = useSequenceQuery(documentType, allowed);
  const sequence = query.data;
  const replace = useStepUpMutation(
    (body: SequenceUpdate) => sequencesApi.replace(documentType, body),
    [settingsKeys.sequences],
  );
  const { form, formError, submitWith, unsaved } = useApiForm({
    schema: createSequenceFormatSchema,
    defaultValues: EMPTY_FORMAT,
    values: useMemo(() => sequence && toFormatValues(sequence), [sequence]),
    apiFields: ['prefix', 'padding', 'reset_policy'],
  });
  const save = submitWith(async (values) => {
    const saved = await replace.mutateAsync(toFormatBody(values));
    toast(t('settings.sequences.saved', { number: saved.preview }));
    if (router.canGoBack()) router.back();
  }, isStepUpCancelled);
  return {
    control: form.control,
    bySeries: sequence?.by_series ?? false,
    resets: RESETS.map((value) => ({ value, label: t(`settings.sequences.reset.${value}`) })),
    screen: {
      title: typeTitle(documentType),
      allowed,
      loading: sequence ? null : query,
      onSave: () => void save(),
      saving: replace.isPending,
      unsaved,
      formError,
    },
  };
}
