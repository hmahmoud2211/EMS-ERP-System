import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useStatusActions } from '@/hooks/useStatusActions';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { orNull } from '@/validation/fields';

import { type ActivityCode, activityCodesApi } from '../api/setUpApi';
import { type ActivityValues, createActivitySchema } from '../schemas/timesheetSchemas';
import { activityCodes, MANAGE_ACTIVITIES } from './useTimesheetQueries';
import { useTimesheetText } from './useTimesheetText';

const EMPTY: ActivityValues = { code: '', name_en: '', name_ar: '' };

const toValues = (activity: ActivityCode): ActivityValues => ({
  code: activity.code,
  name_en: activity.name_en ?? '',
  name_ar: activity.name_ar ?? '',
});
const toBody = (values: ActivityValues) => ({
  code: values.code,
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
});

/** A new activity, or one's code and names, and whether it can still be chosen (D-109). */
export function useActivityFormScreen() {
  const text = useTimesheetText();
  const { can } = usePermissions();
  const done = () => goBack(ROUTES.activityCodes);
  const { form, record, screen } = useRecordForm({
    param: 'activityCodeId',
    permissions: { create: MANAGE_ACTIVITIES, update: MANAGE_ACTIVITIES },
    useRecord: activityCodes.useOne,
    send: { create: activityCodesApi.create, update: activityCodesApi.update },
    refresh: [activityCodes.keys.all],
    schema: createActivitySchema,
    empty: EMPTY,
    toValues,
    toBody,
    apiFields: ['code', 'name_en', 'name_ar'],
    titles: {
      create: 'timesheets.activities.new',
      update: 'timesheets.activities.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: done,
  });
  const actions = useStatusActions({
    api: activityCodesApi,
    refresh: activityCodes.keys.all,
    record,
    name: record ? text.named(record) : '',
    allowed: can(MANAGE_ACTIVITIES),
    deletable: true,
    onDeleted: done,
  });
  return { screen: { ...screen, actions }, control: form.control };
}
