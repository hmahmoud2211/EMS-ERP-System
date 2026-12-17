import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { z } from 'zod';

import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { usePermissions } from '@/permissions';
import { toWholeNumber, wholeNumber } from '@/validation/fields';
import { useApiForm } from '@/validation/useApiForm';

import { fiscalYearsApi } from '../api/structuresApi';
import { fiscalYears } from './useFinanceQueries';

const [FIRST, LAST] = [2000, 2100];

/** A new fiscal year, from the year it starts in: the API makes its twelve monthly periods. */
export function useFiscalYearFormScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const create = useStepUpMutation(
    (start_year: number, headers) => fiscalYearsApi.create({ start_year }, headers),
    [fiscalYears.keys.all],
  );
  const { form, formError, submitWith, unsaved } = useApiForm({
    schema: (translate) => z.object({ start_year: wholeNumber(translate, FIRST, LAST) }),
    defaultValues: { start_year: '' },
    apiFields: ['start_year'],
  });
  const submit = submitWith(async ({ start_year }) => {
    const year = await create.mutateAsync(toWholeNumber(start_year) ?? 0);
    toast(t('records.done.created'));
    router.replace({ pathname: ROUTES.fiscalYear, params: { fiscalYearId: year.id } });
  }, isStepUpCancelled);
  return {
    control: form.control,
    screen: {
      title: t('finance.years.new'),
      allowed: can('finance.fiscal_years.manage'),
      onSave: () => void submit(),
      saving: create.isPending,
      unsaved,
      formError,
    },
  };
}
