import type { Href } from 'expo-router';

import { ROUTES } from '@/config/routes';

import { emergencyContactsApi, type EmergencyContactRead } from '../api/profileApi';
import { createEmergencyContactSchema } from '../schemas/personalSchemas';
import {
  EMPTY_EMERGENCY_CONTACT,
  toEmergencyContactBody,
  toEmergencyContactValues,
} from '../utils/personalValues';
import { useEmployeeTab } from './useEmployeeTab';
import { usePartForm } from './usePartForm';
import {
  AFTER_OWN_CHANGE,
  afterProfileChange,
  ownProfileQuery,
  personalQuery,
} from './useProfileQueries';

// The same form for HR and for the employee: only whose contacts they are differs.
const FORM = {
  param: 'contactId',
  schema: createEmergencyContactSchema,
  empty: EMPTY_EMERGENCY_CONTACT,
  toValues: toEmergencyContactValues,
  toBody: toEmergencyContactBody,
  titles: { create: 'employees.contacts.new', update: 'employees.contacts.edit' },
  nameOf: ({ name }: EmergencyContactRead) => name,
  deleteMessage: 'employees.contacts.deleteMessage',
} as const;

const OWN_PERSONAL_TAB: Href = { pathname: ROUTES.ownEmployment, params: { tab: 'personal' } };

/** An employee's emergency contact (`employees.personal_details.manage`). */
export function useEmergencyContactFormScreen() {
  const { employeeId, back } = useEmployeeTab('personal');
  const api = emergencyContactsApi(employeeId);
  return usePartForm({
    ...FORM,
    permission: 'employees.personal_details.manage',
    query: personalQuery(employeeId),
    parts: ({ contacts }) => contacts,
    send: api,
    remove: api.remove,
    refresh: afterProfileChange(employeeId),
    back,
  });
}

/** One of the user's own, which they keep themselves. */
export function useOwnEmergencyContactFormScreen() {
  const api = emergencyContactsApi(null);
  return usePartForm({
    ...FORM,
    permission: null,
    query: ownProfileQuery,
    parts: (profile) => profile.emergency_contacts,
    send: api,
    remove: api.remove,
    refresh: AFTER_OWN_CHANGE,
    back: OWN_PERSONAL_TAB,
  });
}
