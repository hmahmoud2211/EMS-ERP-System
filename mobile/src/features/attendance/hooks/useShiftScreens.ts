import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useRecordList } from '@/hooks/useRecordList';
import { useStatusActions } from '@/hooks/useStatusActions';
import { joinDetails, useFormatters, useLocalizedName } from '@/localization';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { orNull, toWholeNumber } from '@/validation/fields';

import { type ShiftRead, shiftsApi } from '../api/setUpApi';
import { createShiftSchema, type ShiftValues } from '../schemas/setUpSchemas';
import { AFTER_PLAN_CHANGE, shifts } from './useSetUpQueries';

export const MANAGE_SCHEDULES = 'attendance.schedules.manage';

/** The shifts, with their hours; each opens in its form, for whoever may change them. */
export function useShiftsScreen() {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  return useRecordList<ShiftRead>({
    view: 'attendance.view',
    useList: shifts.useList,
    describe: (shift) => ({
      title: name(shift.name_en, shift.name_ar),
      subtitle: joinDetails([
        shift.code,
        t('attendance.hours', {
          start: format.clockTime(shift.start_time),
          end: format.clockTime(shift.end_time),
        }),
        shift.break_minutes > 0 &&
          t('attendance.shifts.withBreak', { duration: format.duration(shift.break_minutes) }),
      ]),
      inactive: shift.status === 'inactive',
    }),
    open: { permission: MANAGE_SCHEDULES, route: ROUTES.shift, param: 'shiftId' },
    create: {
      permission: MANAGE_SCHEDULES,
      route: ROUTES.newShift,
      label: 'attendance.shifts.new',
    },
  });
}

const EMPTY: ShiftValues = {
  code: '',
  name_en: '',
  name_ar: '',
  start_time: null,
  end_time: null,
  break_minutes: '',
};

const toValues = (shift: ShiftRead): ShiftValues => ({
  code: shift.code,
  name_en: shift.name_en ?? '',
  name_ar: shift.name_ar ?? '',
  start_time: shift.start_time,
  end_time: shift.end_time,
  break_minutes: shift.break_minutes === 0 ? '' : String(shift.break_minutes),
});

const toBody = (values: ShiftValues) => ({
  code: values.code,
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
  // The schema has checked that both are there.
  start_time: values.start_time ?? '',
  end_time: values.end_time ?? '',
  break_minutes: toWholeNumber(values.break_minutes) ?? 0,
});

/** A new shift, or a shift's hours, names, and status. */
export function useShiftFormScreen() {
  const name = useLocalizedName();
  const { can } = usePermissions();
  const done = () => goBack(ROUTES.shifts);
  const { form, record, screen } = useRecordForm({
    param: 'shiftId',
    permissions: { create: MANAGE_SCHEDULES, update: MANAGE_SCHEDULES },
    useRecord: shifts.useOne,
    send: { create: shiftsApi.create, update: shiftsApi.update },
    refresh: AFTER_PLAN_CHANGE,
    schema: createShiftSchema,
    empty: EMPTY,
    toValues,
    toBody,
    apiFields: Object.keys(EMPTY) as (keyof ShiftValues)[],
    titles: {
      create: 'attendance.shifts.new',
      update: 'attendance.shifts.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: done,
  });
  const actions = useStatusActions({
    api: shiftsApi,
    refresh: shifts.keys.all,
    record,
    name: record ? name(record.name_en, record.name_ar) : '',
    allowed: can(MANAGE_SCHEDULES),
    deletable: true,
    onDeleted: done,
  });
  return { screen: { ...screen, actions }, control: form.control };
}
