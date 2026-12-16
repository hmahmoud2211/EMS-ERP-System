import { useQuery } from '@tanstack/react-query';

import {
  bankAccountsApi,
  certificationsApi,
  contractsApi,
  emergencyContactsApi,
  employeeSkillsApi,
  experiencesApi,
  profileApi,
  qualificationsApi,
} from '../api/profileApi';

/** Everything loaded of anybody's profile; ending an employment, for one, touches it. */
export const ALL_PROFILES = ['employee-profile'] as const;
export const OWN_PROFILE = ['own-employee-profile'] as const;
const partKey = (employeeId: string, part: string) => [...ALL_PROFILES, employeeId, part] as const;

/** What a change to an employee's profile touches: theirs, which may be the user's own. */
export const afterProfileChange = (employeeId: string) => [
  [...ALL_PROFILES, employeeId],
  OWN_PROFILE,
];

/** What a change to the user's own profile touches: HR's view of it too, whoever they are. */
export const AFTER_OWN_CHANGE = [OWN_PROFILE, ALL_PROFILES];

type Signal = { signal: AbortSignal };

/** The contracts, the latest first (`employees.contracts.view`). */
export const contractsQuery = (employeeId: string) => ({
  queryKey: partKey(employeeId, 'contracts'),
  queryFn: ({ signal }: Signal) => contractsApi(employeeId).all(signal),
});

/** The restricted details and the emergency contacts (`employees.personal_details.view`). */
export const personalQuery = (employeeId: string) => ({
  queryKey: partKey(employeeId, 'personal'),
  queryFn: async ({ signal }: Signal) => {
    const [details, contacts] = await Promise.all([
      profileApi.personalDetails(employeeId, signal),
      emergencyContactsApi(employeeId).all(signal),
    ]);
    return { details, contacts };
  },
});

/** The bank accounts, the primary one first (`employees.bank_accounts.view`). */
export const bankAccountsQuery = (employeeId: string) => ({
  queryKey: partKey(employeeId, 'bank-accounts'),
  queryFn: ({ signal }: Signal) => bankAccountsApi(employeeId).all(signal),
});

/** Qualifications, certificates, experience, and skills (`employees.view`). */
export const careerQuery = (employeeId: string) => ({
  queryKey: partKey(employeeId, 'career'),
  queryFn: async ({ signal }: Signal) => {
    const [qualifications, certifications, experiences, skills] = await Promise.all([
      qualificationsApi(employeeId).all(signal),
      certificationsApi(employeeId).all(signal),
      experiencesApi(employeeId).all(signal),
      employeeSkillsApi(employeeId).all(signal),
    ]);
    return { qualifications, certifications, experiences, skills };
  },
});

/** The user's own HR record, whole. */
export const ownProfileQuery = {
  queryKey: OWN_PROFILE,
  queryFn: ({ signal }: Signal) => profileApi.own(signal),
};

export function useOwnProfileQuery(enabled: boolean) {
  return useQuery({ ...ownProfileQuery, enabled });
}

/** One part, such as a contract, from the list it comes in: the API has no page for a single
 * one. */
export function findPart<Part extends { id: string }>(parts: readonly Part[], id: string): Part {
  const part = parts.find((each) => each.id === id);
  if (!part) throw new Error('This part of the profile is gone.');
  return part;
}
