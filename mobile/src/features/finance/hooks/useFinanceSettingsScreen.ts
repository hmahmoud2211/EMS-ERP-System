import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { z } from 'zod';

import { type MoneyInput, normalDecimal, useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { usePermissions } from '@/permissions';
import { plainDecimal } from '@/utils/decimals';
import { isDecimal } from '@/validation/decimals';
import { withRenamedFields } from '@/validation/renameApiFields';
import { useApiForm } from '@/validation/useApiForm';

import { financeSettingsApi } from '../api/structuresApi';
import { AMOUNT } from '../schemas/decimalText';
import { financeSettingsKeys, useFinanceSettingsQuery } from './useFinanceQueries';

interface Values {
  threshold: MoneyInput;
}
const toAmount = (name: string) => (name === 'dual_control_threshold' ? 'threshold.amount' : name);

/** The amount above which whoever prepared an entry can't post it (SoD-02); while there is none,
 * they never can. */
export function useFinanceSettingsScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const allowed = can('finance.view');
  const editable = can('finance.settings.manage');
  const query = useFinanceSettingsQuery(allowed);
  const { data } = query;
  const base = data?.base_currency_code ?? '';
  const replace = useStepUpMutation(financeSettingsApi.replace, [financeSettingsKeys]);
  const { form, formError, submitWith, unsaved } = useApiForm<Values>({
    schema: (translate) =>
      z.object({
        threshold: z.object({
          amount: z
            .string()
            .refine(
              (text) => text.trim() === '' || isDecimal(text, AMOUNT),
              translate('finance.validation.threshold'),
            ),
          currency: z.string(),
        }),
      }),
    defaultValues: { threshold: { amount: '', currency: '' } },
    values: useMemo(
      () =>
        data && {
          threshold: {
            amount: plainDecimal(data.dual_control_threshold ?? ''),
            currency: data.base_currency_code,
          },
        },
      [data],
    ),
    apiFields: ['threshold.amount'],
  });
  const submit = submitWith(async ({ threshold: { amount } }) => {
    const typed = normalDecimal(amount);
    const sent = replace.mutateAsync({ dual_control_threshold: typed === '' ? null : typed });
    await withRenamedFields(sent, toAmount);
    toast(t('records.done.saved'));
  }, isStepUpCancelled);
  return {
    control: form.control,
    base,
    editable,
    screen: {
      title: t('finance.settings.title'),
      allowed,
      loading: data ? null : query,
      readOnly: !editable,
      onSave: () => void submit(),
      saving: replace.isPending,
      unsaved,
      formError,
    },
  };
}
