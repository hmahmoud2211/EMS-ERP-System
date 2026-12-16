import { useQuery } from '@tanstack/react-query';

import { useRecordForm } from '@/hooks/useRecordForm';
import { goBack } from '@/navigation/goBack';

import { profileApi } from '../api/profileApi';
import {
  createPersonalDetailsSchema,
  type PersonalDetailsValues,
} from '../schemas/personalSchemas';
import {
  EMPTY_PERSONAL_DETAILS,
  toPersonalDetailsBody,
  toPersonalDetailsValues,
} from '../utils/personalValues';
import { useEmployeeTab } from './useEmployeeTab';
import { afterProfileChange, personalQuery } from './useProfileQueries';

const MANAGE = 'employees.personal_details.manage';

/** An employee's restricted details (`employees.personal_details.manage`): every employee has
 * them, empty until somebody fills them in, so they are only ever edited. */
export function usePersonalDetailsFormScreen() {
  const { employeeId, back } = useEmployeeTab('personal');
  const update = profileApi.updatePersonalDetails;
  const { form, record, screen } = useRecordForm({
    param: 'employeeId',
    permissions: { create: MANAGE, update: MANAGE },
    useRecord: (id, enabled) =>
      useQuery({ ...personalQuery(id), enabled, select: ({ details }) => details }),
    send: { create: (body) => update(employeeId, { ...body, version: 0 }), update },
    refresh: afterProfileChange(employeeId),
    schema: createPersonalDetailsSchema,
    empty: EMPTY_PERSONAL_DETAILS,
    toValues: toPersonalDetailsValues,
    toBody: toPersonalDetailsBody,
    apiFields: Object.keys(EMPTY_PERSONAL_DETAILS) as (keyof PersonalDetailsValues)[],
    titles: {
      create: 'employees.personal.edit',
      update: 'employees.personal.edit',
      created: 'records.done.saved',
      saved: 'records.done.saved',
    },
    onSaved: () => goBack(back),
  });
  return { screen, control: form.control, recorded: record?.has_national_id ?? false };
}
