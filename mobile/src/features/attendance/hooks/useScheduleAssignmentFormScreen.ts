import { useLocalSearchParams } from 'expo-router';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useEmployeeSource } from '@/features/employees';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useLocalizedName } from '@/localization';
import { goBack } from '@/navigation/goBack';

import { assignSchedule, type ScheduleAssignment, scheduleAssignmentsApi } from '../api/setUpApi';
import {
  type AssignmentValues,
  createAssignmentSchema,
  createAssignmentUpdateSchema,
} from '../schemas/setUpSchemas';
import { toAssignmentBody, toAssignmentValues } from '../utils/assignmentValues';
import { isWeekly } from '../utils/scheduleValues';
import { useLocationChoice } from './useLocationChoice';
import {
  AFTER_PLAN_CHANGE,
  schedules,
  useScheduleAssignmentQuery,
  useScheduleSource,
} from './useSetUpQueries';
import { MANAGE_SCHEDULES } from './useShiftScreens';

const EMPTY: AssignmentValues = {
  employees: [],
  work_schedule_id: null,
  starts_on: null,
  ends_on: null,
  cycle_offset: '',
  business_location_id: null,
};
type Body = ReturnType<typeof toAssignmentBody>;

const send = {
  // One for each of them; the list shows them all.
  create: async (body: Body, headers?: Record<string, string>) =>
    (await assignSchedule(body, headers))[0] as ScheduleAssignment,
  // Another schedule is another assignment, and it stays with its employee.
  update: (
    id: string,
    {
      employee_ids: _employees,
      work_schedule_id: _schedule,
      ...changes
    }: Body & { version: number },
  ) => scheduleAssignmentsApi.update(id, changes),
};
/** The one being changed: the route names its employee too, whose few the API lists. */
function useEditedAssignment(id: string, enabled: boolean) {
  const { employeeId = '' } = useLocalSearchParams<{ employeeId?: string }>();
  return useScheduleAssignmentQuery(id, employeeId, enabled);
}
const done = () => goBack(ROUTES.scheduleAssignments);

/** Giving employees a work schedule, or changing the days, the crew, or the place of one. */
export function useScheduleAssignmentFormScreen() {
  const name = useLocalizedName();
  const { t } = useTranslation();
  const { assignmentId } = useLocalSearchParams<{ assignmentId?: string }>();
  const { form, record, editing, screen } = useRecordForm({
    param: 'assignmentId',
    permissions: { create: MANAGE_SCHEDULES, update: MANAGE_SCHEDULES },
    useRecord: useEditedAssignment,
    send,
    refresh: AFTER_PLAN_CHANGE,
    schema: assignmentId ? createAssignmentUpdateSchema : createAssignmentSchema,
    empty: EMPTY,
    toValues: toAssignmentValues,
    toBody: toAssignmentBody,
    apiFields: ['work_schedule_id', 'starts_on', 'ends_on', 'cycle_offset', 'business_location_id'],
    titles: {
      create: 'attendance.assignments.new',
      update: 'attendance.assignments.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: done,
  });
  const { control, setValue } = form;
  const schedule = schedules.useOne(
    useWatch({ control, name: 'work_schedule_id' }),
    screen.allowed,
  ).data;
  const employee = record ? name(record.employee.full_name_en, record.employee.full_name_ar) : null;
  const scheduleName = record && name(record.work_schedule.name_en, record.work_schedule.name_ar);
  const place = record?.business_location;
  return {
    screen: {
      ...screen,
      actions: useDeleteAction({
        send: scheduleAssignmentsApi.remove,
        refresh: AFTER_PLAN_CHANGE,
        record,
        name: scheduleName ?? '',
        message: t('attendance.assignments.removeMessage', { name: employee ?? '' }),
        onDeleted: done,
      }),
    },
    control,
    editing,
    employee,
    employees: useEmployeeSource(),
    schedules: useScheduleSource(),
    scheduleName,
    /** A crew's place in the rota means nothing for a week, so another schedule clears it. */
    onScheduleChosen: () => setValue('cycle_offset', ''),
    cyclic: schedule !== undefined && !isWeekly(schedule),
    places: useLocationChoice(),
    placeName: place ? name(place.name_en, place.name_ar) : null,
  };
}
