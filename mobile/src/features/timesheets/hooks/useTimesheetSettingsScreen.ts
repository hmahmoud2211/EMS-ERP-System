import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useFormatters } from '@/localization';
import { usePermissions } from '@/permissions';
import { WEEKDAYS } from '@/utils/month';
import { useApiForm } from '@/validation/useApiForm';

import { timesheetSettingsApi } from '../api/setUpApi';
import {
  createTimesheetSettingsSchema,
  type TimesheetSettingsValues,
} from '../schemas/timesheetSchemas';
import {
  MANAGE_ACTIVITIES,
  timesheetSettingsKey,
  useTimesheetSettingsQuery,
  VIEW,
  weekKeys,
} from './useTimesheetQueries';
import { useTimesheetText } from './useTimesheetText';

/** Which day begins the organization's weeks (D-109), for as long as there is no sheet. */
export function useTimesheetSettingsScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const format = useFormatters();
  const text = useTimesheetText();
  const { can } = usePermissions();
  const allowed = can(VIEW);
  const query = useTimesheetSettingsQuery(allowed);
  const { data } = query;
  const editable = can(MANAGE_ACTIVITIES) && data?.is_locked === false;
  const replace = useStepUpMutation(timesheetSettingsApi.replace, [
    timesheetSettingsKey,
    weekKeys.all,
  ]);
  const { form, formError, submitWith, unsaved } = useApiForm<TimesheetSettingsValues>({
    schema: createTimesheetSettingsSchema,
    defaultValues: { week_start: '' },
    values: useMemo(() => data && { week_start: String(data.week_start) }, [data]),
    apiFields: ['week_start'],
  });
  const save = submitWith(async ({ week_start: weekday }) => {
    await replace.mutateAsync({ week_start: Number(weekday) });
    toast(t('records.done.saved'));
  }, isStepUpCancelled);
  const week = data?.current_week;
  return {
    control: form.control,
    editable,
    locked: data?.is_locked === true,
    week: week ? text.week(week.starts_on, week.ends_on) : '',
    weekdays: WEEKDAYS.map((weekday) => ({
      value: String(weekday),
      label: format.weekday(weekday),
    })),
    screen: {
      title: t('timesheets.settings.title'),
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
