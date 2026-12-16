import { router } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import type { RecordOption } from '@/api';
import { ROUTES } from '@/config/routes';
import { useEmployeeSource } from '@/features/employees';
import { useTimeZone } from '@/localization';
import { usePermissions } from '@/permissions';
import { wallTimeOf } from '@/utils/zonedTime';

import { MANAGE_SCHEDULES } from './useShiftScreens';

export type AssignmentView = 'schedules' | 'shifts';

/** Who works which schedule, and who has another shift for some days: those that go on or are to
 * come, or every one there was; of everybody, or of one employee. */
export function useAssignmentsScreen() {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const { date: today } = wallTimeOf(new Date(), useTimeZone());
  const [view, setView] = useState<AssignmentView>('schedules');
  const [employee, setEmployee] = useState<RecordOption | null>(null);
  const [period, setPeriod] = useState<'current' | null>('current');
  const source = useEmployeeSource();
  const manages = can(MANAGE_SCHEDULES);
  const onSchedules = view === 'schedules';
  return {
    allowed: can('attendance.view'),
    manages,
    view,
    tabs: {
      tabs: (['schedules', 'shifts'] as const).map((value) => ({
        value,
        label: t(`attendance.assignments.${value}`),
      })),
      value: view,
      onChange: setView,
    },
    /** Null for whoever can't look up employees. */
    picker: can('employees.directory.view')
      ? {
          source,
          value: employee?.id ?? null,
          valueLabel: employee?.label ?? null,
          onChange: setEmployee,
        }
      : null,
    period: {
      label: t('attendance.assignments.period'),
      options: [{ value: 'current' as const, label: t('attendance.assignments.current') }],
      value: period,
      onChange: setPeriod,
    },
    filters: {
      ...(employee ? { employee_id: employee.id } : {}),
      ...(period ? { last_day__gte: today } : {}),
    },
    filtered: employee !== null,
    clear: () => setEmployee(null),
    create: manages
      ? {
          label: t(onSchedules ? 'attendance.assignments.new' : 'attendance.assignments.newShift'),
          onPress: () =>
            router.push(onSchedules ? ROUTES.newScheduleAssignment : ROUTES.newShiftAssignment),
        }
      : null,
  };
}
