import { router, useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { z } from 'zod';

import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { usePermissions } from '@/permissions';
import { requiredText } from '@/validation/fields';
import { useApiForm } from '@/validation/useApiForm';

import { entriesApi } from '../api/entriesApi';
import { entries } from './useFinanceQueries';

interface Values {
  reason: string;
  reversal_date: string | null;
}

/** Undoes a posted entry with another one, which the ledger keeps beside it. The API says so when
 * it can't, such as for an entry that was reversed meanwhile. */
export function useReverseEntryScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const { entryId = '' } = useLocalSearchParams<{ entryId: string }>();
  const allowed = can('finance.journal_entries.reverse');
  const query = entries.useOne(entryId, allowed);
  const reverse = useStepUpMutation(
    (body: Values & { version: number }, headers) =>
      entriesApi.act(entryId, 'reverse', { ...body }, headers),
    [entries.keys.all],
  );
  const { form, formError, submitWith, unsaved } = useApiForm<Values>({
    schema: (translate) =>
      z.object({ reason: requiredText(translate, 500), reversal_date: z.string().nullable() }),
    defaultValues: { reason: '', reversal_date: null },
    apiFields: ['reason', 'reversal_date'],
  });
  const submit = submitWith(async (values) => {
    const version = query.data?.version ?? 0;
    const reversal = await reverse.mutateAsync({ ...values, version });
    toast(t('finance.entries.reversed', { number: reversal.number }));
    router.replace({ pathname: ROUTES.journalEntry, params: { entryId: reversal.id } });
  }, isStepUpCancelled);
  return {
    control: form.control,
    number: query.data?.number ?? null,
    screen: {
      title: t('finance.entries.reverse'),
      allowed,
      loading: query.data ? null : query,
      onSave: () => void submit(),
      saving: reverse.isPending,
      unsaved,
      formError,
    },
  };
}
