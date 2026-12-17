import { useMemo } from 'react';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { ROUTES } from '@/config/routes';
import { useEmployeeSource } from '@/features/employees';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { useApiForm } from '@/validation/useApiForm';

import { assignShift } from '../api/setUpApi';
import { createShiftAssignmentSchema, type ShiftAssignmentValues } from '../schemas/setUpSchemas';
import { toShiftAssignmentBody } from '../utils/assignmentValues';
import { useLocationChoice } from './useLocationChoice';
import { AFTER_PLAN_CHANGE, useShiftSource } from './useSetUpQueries';
import { MANAGE_SCHEDULES } from './useShiftScreens';
import { useWorkModeOptions } from './useWorkModeOptions';

const EMPTY: ShiftAssignmentValues = {
  employees: [],
  kind: 'shift',
  shift_id: null,
  work_mode: 'office',
  starts_on: null,
  ends_on: null,
  business_location_id: null,
};

/** Another shift for some days, or days off, for one employee or several: to cover for somebody,
 * to swap days, or to work on a holiday. */
export function useShiftAssignmentFormScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const { can } = usePermissions();
  const assign = useStepUpMutation(assignShift, AFTER_PLAN_CHANGE);
  const { form, formError, submitWith, unsaved } = useApiForm<ShiftAssignmentValues>({
    schema: createShiftAssignmentSchema,
    defaultValues: EMPTY,
    apiFields: ['shift_id', 'work_mode', 'starts_on', 'ends_on', 'business_location_id'],
  });
  const { control } = form;
  const [kind, mode] = useWatch({ control, name: ['kind', 'work_mode'] });
  const places = useLocationChoice();
  const submit = submitWith(async (values) => {
    await assign.mutateAsync(toShiftAssignmentBody(values));
    toast(t('records.done.created'));
    goBack(ROUTES.scheduleAssignments);
  }, isStepUpCancelled);
  return {
    control,
    employees: useEmployeeSource(),
    shifts: useShiftSource(),
    modes: useWorkModeOptions(),
    kinds: useMemo(
      () =>
        (['shift', 'off'] as const).map((value) => ({
          value,
          label: t(`attendance.assignments.kinds.${value}`),
        })),
      [t],
    ),
    works: kind === 'shift',
    places: mode === 'remote' ? null : places,
    screen: {
      title: t('attendance.assignments.newShift'),
      allowed: can(MANAGE_SCHEDULES),
      onSave: () => void submit(),
      saving: assign.isPending,
      unsaved,
      formError,
    },
  };
}
