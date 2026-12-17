import { useMemo } from 'react';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { useBootstrapQuery } from '@/hooks/useBootstrapQuery';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { usePermissions } from '@/permissions';
import { useApiForm } from '@/validation/useApiForm';

import { attendanceSettingsApi } from '../api/attendanceApi';
import { createSettingsSchema, type SettingsValues } from '../schemas/setUpSchemas';
import { toSettingsBody, toSettingsValues } from '../utils/settingsValues';
import {
  AFTER_ATTENDANCE_CHANGE,
  attendanceSettingsKey,
  useAttendanceSettingsQuery,
} from './useAttendanceQueries';

const EMPTY: SettingsValues = {
  late_grace_minutes: '',
  early_leave_grace_minutes: '',
  records_absences: false,
  absences_from: null,
  correction_days: '',
  offline_hours: '',
  location_required: false,
};

/** How the organization counts attendance (D-104): whoever sees attendance reads it, and
 * `attendance.policies.manage` changes it. */
export function useAttendanceSettingsScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const flags = useBootstrapQuery().data?.feature_flags;
  const allowed = can('attendance.view');
  const editable = can('attendance.policies.manage');
  const query = useAttendanceSettingsQuery(allowed);
  const { data } = query;
  const replace = useStepUpMutation(attendanceSettingsApi.replace, [
    attendanceSettingsKey,
    ...AFTER_ATTENDANCE_CHANGE,
  ]);
  const { form, formError, submitWith, unsaved } = useApiForm<SettingsValues>({
    schema: createSettingsSchema,
    defaultValues: EMPTY,
    values: useMemo(() => data && toSettingsValues(data), [data]),
    apiFields: Object.keys(EMPTY) as (keyof SettingsValues)[],
  });
  const submit = submitWith(async (values) => {
    await replace.mutateAsync(toSettingsBody(values));
    toast(t('records.done.saved'));
  }, isStepUpCancelled);
  const { control } = form;
  return {
    control,
    editable,
    recordsAbsences: useWatch({ control, name: 'records_absences' }),
    /** The location counts for nothing while the organization doesn't ask for it. */
    asksLocation: flags?.['attendance.location_check'] === true,
    screen: {
      title: t('attendance.settings.title'),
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
