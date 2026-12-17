import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useMonthNames } from '@/localization';
import { usePermissions } from '@/permissions';
import { useApiForm } from '@/validation/useApiForm';

import { leaveSettingsApi } from '../api/setUpApi';
import { createLeaveSettingsSchema, type LeaveSettingsValues } from '../schemas/setUpSchemas';
import { useBalanceText } from './useBalanceText';
import { AFTER_RULES_CHANGE, MANAGE_POLICIES, useLeaveSettingsQuery } from './useSetUpQueries';

/** Which month begins the leave year (D-107), for as long as nothing was given or taken. */
export function useLeaveSettingsScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const text = useBalanceText();
  const months = useMonthNames();
  const { can } = usePermissions();
  const allowed = can('leave.view');
  const query = useLeaveSettingsQuery(allowed);
  const { data } = query;
  const editable = can(MANAGE_POLICIES) && data?.is_locked === false;
  const replace = useStepUpMutation(leaveSettingsApi.replace, AFTER_RULES_CHANGE);
  const { form, formError, submitWith, unsaved } = useApiForm<LeaveSettingsValues>({
    schema: createLeaveSettingsSchema,
    defaultValues: { year_start_month: '1' },
    values: useMemo(() => data && { year_start_month: String(data.year_start_month) }, [data]),
    apiFields: ['year_start_month'],
  });
  const save = submitWith(async ({ year_start_month: month }) => {
    await replace.mutateAsync({ year_start_month: Number(month) });
    toast(t('records.done.saved'));
  }, isStepUpCancelled);
  return {
    control: form.control,
    editable,
    locked: data?.is_locked === true,
    year: data ? text.year({ year: data.current_year }) : '',
    months: months.map((label, index) => ({ value: String(index + 1), label })),
    screen: {
      title: t('leave.settings.title'),
      allowed,
      loading: data ? null : query,
      readOnly: !editable,
      onSave: () => void save(),
      saving: replace.isPending,
      unsaved,
      formError,
    },
  };
}
