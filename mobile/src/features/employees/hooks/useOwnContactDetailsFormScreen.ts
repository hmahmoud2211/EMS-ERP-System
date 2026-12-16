import { useQuery } from '@tanstack/react-query';

import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';
import { goBack } from '@/navigation/goBack';

import { profileApi } from '../api/profileApi';
import { type ContactDetailsValues, createContactDetailsSchema } from '../schemas/personalSchemas';
import {
  EMPTY_CONTACT_DETAILS,
  toContactDetailsBody,
  toContactDetailsValues,
} from '../utils/personalValues';
import { AFTER_OWN_CHANGE, ownProfileQuery } from './useProfileQueries';

type Body = ReturnType<typeof toContactDetailsBody>;
const save = (body: Body & { version: number }) => profileApi.updateOwnContactDetails(body);

/** How to reach the user outside work: the part of their own record they change themselves. */
export function useOwnContactDetailsFormScreen() {
  const { form, screen } = useRecordForm({
    param: 'employeeId',
    id: 'own',
    permissions: null,
    useRecord: (_id, enabled) =>
      useQuery({ ...ownProfileQuery, enabled, select: (profile) => profile.personal_details }),
    send: {
      create: (body: Body) => save({ ...body, version: 0 }),
      update: (_id, body) => save(body),
    },
    refresh: AFTER_OWN_CHANGE,
    schema: createContactDetailsSchema,
    empty: EMPTY_CONTACT_DETAILS,
    toValues: toContactDetailsValues,
    toBody: toContactDetailsBody,
    apiFields: Object.keys(EMPTY_CONTACT_DETAILS) as (keyof ContactDetailsValues)[],
    titles: {
      create: 'employees.own.contact',
      update: 'employees.own.contact',
      created: 'records.done.saved',
      saved: 'records.done.saved',
    },
    onSaved: () => goBack({ pathname: ROUTES.ownEmployment, params: { tab: 'personal' } }),
  });
  return { screen, control: form.control };
}
